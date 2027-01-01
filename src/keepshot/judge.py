# Import libraries
import json
from datetime import datetime
from pathlib import Path
from typing import Literal

import pandas as pd
from dotenv import load_dotenv
from pydantic import BaseModel

from keepshot.analyze import call_model, read_screenshot
from keepshot.eval import LABELS_PATH, RESULTS_DIR, SCREENSHOTS_DIR, load_labels

# Model that scores the cards (LiteLLM format: provider/model)
JUDGE_MODEL = "anthropic/claude-sonnet-5-6"

# Cards scored by hand, to check that the judge scores like me
JUDGE_LABELS_PATH = Path("eval/judge_labels.csv")

# Eval results to score with the judge (prompt v3, one file per model)
EVAL_RESULTS = {
    #"haiku": "20261222_1507_anthropic_claude-haiku-5-5.csv",
    #"gemini": "20261222_1524_gemini_gemini-3.8-flash.csv",
    "reserve": "20270101_1057_anthropic_claude-haiku-5-5.csv"
}

# Shape of the judge's answer: for each field, first the reason and then the score
class JudgeScores(BaseModel):
    title_reason: str
    title_score: Literal[0, 1]
    key_content_reason: str
    key_content_score: Literal[0, 1]
    tags_reason: str
    tags_score: Literal[0, 1]

JUDGE_PROMPT = """You are a strict evaluator. You receive a screenshot, a short description of what the user wanted to save from it, and a card that another system extracted. Score three fields of the card with 1 (good) or 0 (bad).

Use the description only to know which part of the screenshot the user wanted. Never require information that is in the description but not visible in the screenshot. If the card is about a different post or item, all three fields are 0.

The card also includes "source" (app or website) and "author". They are only context: do not score them, and never score key_content or tags with 0 because the source, the author or the brand is missing there if it is already in those two fields.

General rule: something extra or improvable is still a 1. Something important missing, false or useless is a 0.

title
- 1 if, reading only the title, the user would know what this screenshot in particular contains. An extra author or format name is fine.
- 0 if it is too general, even when it is the headline copied from the image: a headline is a 1 only if it says by itself what the content is. Also 0 if it is about a secondary part instead of what the user wanted, if it says something that is not in the image, or if it is a product and its brand is visible but missing from the title.

key_content
- 1 if it is copied literally and nothing the user would want back after deleting the screenshot is missing. A small piece of interface, like a button, is fine.
- 0 if something important is missing, if it summarizes or changes the text, if it invents something, if it copies something other than the main content, or if what matters is in the photos and the text does not capture it.

tags
- 1 if the user would find the card by searching with them: the main topic is there and all of them are true. Generic tags are fine.
- 0 if the main topic is missing or any tag is false.

Return only a JSON object with these keys, in this order: "title_reason", "title_score", "key_content_reason", "key_content_score", "tags_reason", "tags_score". Each reason is one short sentence. Each score is the number 0 or 1."""

def judge_card(path, description, card):
    """Scores one card against its screenshot and returns the scores (a JudgeScores) and the usage as a dict."""
    image_data, media_type = read_screenshot(path)

    # The judge sees the fields it has to score, plus source and author as context, never which model made the card
    fields = {name: card[name] for name in ["title", "source", "author", "key_content", "tags"]}
    card_text = json.dumps(fields, indent=2, ensure_ascii=False)

    messages = [
        {"role": "system", "content": JUDGE_PROMPT},
        {
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:{media_type};base64,{image_data}"},
                },
                {"type": "text", "text": f"What the user wanted to save: {description}\n\nCard to score:\n{card_text}"},
            ],
        },
    ]

    json_text, usage = call_model(JUDGE_MODEL, messages)
    return JudgeScores.model_validate_json(json_text), usage

def run_judge(cards):
    """Scores every card with the judge and returns the scores as a DataFrame."""
    results = []
    # itertuples() (pandas) gives one row at a time. Each column is an attribute of the row, named as in the CSV header: row.filename, row.type...
    for row in cards.itertuples():
        card = {"title": row.title, "source": row.source, "author": row.author, "key_content": row.key_content, "tags": row.tags}
        try:
            scores, usage = judge_card(SCREENSHOTS_DIR / row.filename, row.description, card)
            scores = scores.model_dump()
            error = ""
        except Exception as e:
            scores = {}
            usage = {}
            error = str(e)
        print(f"{row.filename}: {scores.get('title_score', 'ERROR')} {scores.get('key_content_score', '')} {scores.get('tags_score', '')}")
        results.append({"filename": row.filename, **scores, **usage, "error": error})
    return pd.DataFrame(results)

def save_scores(cards, results, name):
    """Joins the cards with the judge's scores, saves them in a CSV and prints the total cost."""
    scored = cards.merge(results, on="filename")
    scored.to_csv(RESULTS_DIR / f"judge_{name}_{datetime.now():%Y%m%d_%H%M}.csv", index=False)
    print(f"Total cost: ${scored['cost_usd'].sum():.4f}")
    return scored

def main():
    # Loads environment
    load_dotenv()

    # Adds my description of each screenshot to the cards I scored
    descriptions = load_labels(LABELS_PATH)[["filename", "description"]]
    cards = load_labels(JUDGE_LABELS_PATH).merge(descriptions, on="filename")
    print(f"In total, there are {len(cards)} cards to score")

    # Saves my scores and the judge's scores side by side
    save_scores(cards, run_judge(cards), "check")

def main_results():
    # Loads environment
    load_dotenv()

    for name, filename in EVAL_RESULTS.items():
        # Keeps only what the judge needs. The pred_ columns are keepshot's answers; source and author without pred_ are my labels
        cards = load_labels(RESULTS_DIR / filename)[["filename", "description", "pred_title", "pred_source", "pred_author", "pred_key_content", "pred_tags"]]
        # Removes pred_ from the names, so they match judge_labels.csv
        cards.columns = cards.columns.str.removeprefix("pred_")

        print(f"\n{name}: {len(cards)} cards to score")
        scored = save_scores(cards, run_judge(cards), name)
        print(scored[["title_score", "key_content_score", "tags_score"]].mean().round(2))