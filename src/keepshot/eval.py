
# Import libraries
import csv
from pathlib import Path
import pandas as pd

# Labels and screenshots with dynamic path
LABELS_PATH = Path("eval/labels.csv")
SCREENSHOTS_DIR = Path("eval/screenshots")

def load_labels(path):
    """Reads labels.csv into a DataFrame, one row per screenshot."""
    return pd.read_csv(path, keep_default_na=False)

def main():
    labels = load_labels(LABELS_PATH)
    print(f"In total, there are {len(labels)} screenshots")
    print(labels.head())