# Import libraries
import pandas as pd
from scipy.stats import binomtest

from keepshot.eval import RESULTS_DIR, load_labels

# Fields scored by the judge
FIELDS = ["title", "key_content", "tags"]

def load_latest(name):
    """Reads the most recent judge results of a model."""
    # The date is in the file name, so the last one in alphabetical order is the newest
    path = sorted(RESULTS_DIR.glob(f"judge_{name}_*.csv"))[-1]
    print(f"{name}: {path.name}")
    return load_labels(path)

def mcnemar(ok_a, ok_b):
    """Counts the screenshots where only one model is right and returns both counts and the exact p-value."""
    only_a = int(((ok_a == 1) & (ok_b == 0)).sum())
    only_b = int(((ok_a == 0) & (ok_b == 1)).sum())
    n = only_a + only_b
    p_value = binomtest(only_a, n, 0.5).pvalue if n > 0 else 1.0
    return only_a, only_b, p_value

def main():
    paired = load_latest("haiku").merge(load_latest("gemini"), on="filename", suffixes=("_haiku", "_gemini"))

    rows = []
    for field in FIELDS:
        # Errors have no score: to_numeric turns them into NaN and dropna removes the pair
        scores = paired[[f"{field}_score_haiku", f"{field}_score_gemini"]].apply(pd.to_numeric, errors="coerce").dropna()
        haiku, gemini = scores.iloc[:, 0], scores.iloc[:, 1]
        only_haiku, only_gemini, p_value = mcnemar(haiku, gemini)
        rows.append({"field": field, "n": len(scores), "haiku": haiku.mean(), "gemini": gemini.mean(),
                     "diff": gemini.mean() - haiku.mean(), "only_haiku": only_haiku, "only_gemini": only_gemini, "p_value": p_value})
    print(pd.DataFrame(rows).round(3).to_string(index=False))