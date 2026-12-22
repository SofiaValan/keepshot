
# Import libraries
import csv
from pathlib import Path
import pandas as pd

from keepshot.analyze import read_screenshot, extract_card, screenshot_to_card

# Labels and screenshots with dynamic path
LABELS_PATH = Path("eval/labels.csv")
SCREENSHOTS_DIR = Path("eval/screenshots")

# Model to evaluate (LiteLLM format: provider/model)
MODEL = "anthropic/claude-haiku-5-5"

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
            card = screenshot_to_card(SCREENSHOTS_DIR / row.filename, model)
            #Empty text so every row has the error column
            error = ""
        except Exception as e:
            card = {}
            error = str(e)
        print(f"{row.filename}: {card.get('type', 'ERROR')}")
        results.append({"filename": row.filename,
                        **{f"pred_{k}": v for k, v in card.items()},
                        "error": error})
    return pd.DataFrame(results)

def main():
    labels = load_labels(LABELS_PATH)
    print(f"In total, there are {len(labels)} screenshots")
    results = run_eval(labels.head(3), MODEL)
    print(results.head())