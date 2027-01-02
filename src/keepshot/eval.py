
# Import libraries
import csv
from pathlib import Path
import pandas as pd
from datetime import datetime

from keepshot.analyze import read_screenshot, extract_card, screenshot_to_card

# Labels and screenshots with dynamic path
LABELS_PATH = Path("eval/labels.csv")
# New screenshots, never used to adjust the prompt
RESERVE_LABELS_PATH = Path("eval/labels_reserve.csv")
SCREENSHOTS_DIR = Path("eval/screenshots")

# Model to evaluate (LiteLLM format: provider/model)
MODEL = "anthropic/claude-haiku-5-5"

# Path to store the results from the eval
RESULTS_DIR = Path("eval/results")

def load_labels(path):
    """Reads labels.csv into a DataFrame, one row per screenshot."""
    return pd.read_csv(path, keep_default_na=False)

def run_eval(labels, model):
    """Runs keepshot on every screenshot and returns the predictions as a DataFrame."""
    results = []
    # itertuples() (pandas) gives one row at a time. Each column is an attribute of the row, named as in the CSV header: row.filename, row.type...
    for row in labels.itertuples():
        try:
            # Path / name joins the folder and the file into one path (eval/screenshots/captura_01.jpg)
            card, usage = screenshot_to_card(SCREENSHOTS_DIR / row.filename, model)
            #Empty text so every row has the error column
            error = ""
        except Exception as e:
            card = {}
            usage = {}
            error = str(e)
        print(f"{row.filename}: {card.get('type', 'ERROR')}")
        results.append({"filename": row.filename,
                        **{f"pred_{k}": v for k, v in card.items()}, **usage,
                        "error": error})
    return pd.DataFrame(results)

def normalize(text):
    """Makes two answers comparable: lowercase, no @, no [?], no spaces at the ends."""
    return str(text).lower().replace("@", "").replace("[?]", "").strip()

def matches(label, prediction):
    """True if the prediction matches the label or any of its alternatives (separated by |)."""
    options = [normalize(option) for option in str(label).split("|")]
    return normalize(prediction) in options

def score(labels, results):
    """Joins my labels with the predictions and marks each field as correct (1) or not (0)."""
    df = labels.merge(results, on="filename")
    df["ok_type"] = (df["type"] == df["pred_type"]).astype(int)
    for field in ["source", "author"]:
        df[f"ok_{field}"] = df.apply(lambda row: matches(row[field], row[f"pred_{field}"]), axis=1).astype(int)
    return df

def summarize(scored):
    """Prints the accuracy of each field, overall and by type."""
    ok_columns = ["ok_type", "ok_source", "ok_author"]
    print("\nOverall accuracy:")
    print(scored[ok_columns].mean().round(2))
    print("\nAccuracy by type:")
    by_type = scored.groupby("type")[ok_columns].mean().round(2)
    by_type["n"] = scored.groupby("type").size()
    print(by_type)
    print(f"Total cost: ${scored['cost_usd'].sum():.4f}")
    print(f"Cost per screenshot: ${scored['cost_usd'].mean():.5f}")
    print(f"Median latency: {scored['latency_s'].median():.1f} s")
    print(f"90% of screenshots take less than: {scored['latency_s'].quantile(0.9):.1f} s")

def main():
    labels = load_labels(LABELS_PATH)
    print(f"In total, there are {len(labels)} screenshots")
    results = run_eval(labels, MODEL)
    scored = score(labels, results)
    print(scored[["filename", "type", "pred_type", "ok_type", "ok_source", "ok_author"]])

    # Creates the path if it doesn't exist
    RESULTS_DIR.mkdir(exist_ok=True)
    # Store the results dataframe in a CSV
    scored.to_csv(RESULTS_DIR / f"{datetime.now():%Y%m%d_%H%M}_{MODEL.replace('/', '_')}.csv", index=False)

    summarize(scored)