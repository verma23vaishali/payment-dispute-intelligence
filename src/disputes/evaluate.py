"""Measure search quality for keyword, vector and hybrid search.

Test 1 (similar complaints): use a complaint as the query and check whether the results
share its issue. The consumer chose that issue, so it is an independent label.
Test 2 (questions): plain-English questions with the issue a good result should have.
"""
import json

import numpy as np
import pandas as pd

from . import config
from .search import SearchIndex, load_index

METHODS = ("keyword", "vector", "hybrid")


def similar_complaints(index: SearchIndex, n: int, seed: int, k: int = 5) -> dict:
    docs = index.docs
    queries = docs[docs["narrative"].str.split().str.len() >= 10]
    queries = queries.sample(min(n, len(queries)), random_state=seed)
    share = docs["issue"].value_counts(normalize=True)
    out = {"queries": len(queries),
           "random_guess_precision_at_5": round(float(queries["issue"].map(share).mean()), 4)}
    for method in METHODS:
        precision = []
        for q in queries.itertuples():
            hits = index.rank(q.narrative, k=k + 1, method=method)
            hits = hits[hits["complaint_id"] != q.complaint_id].head(k)  # never count itself
            precision.append((hits["issue"] == q.issue).sum() / k)
        out[f"{method}_precision_at_5"] = round(float(np.mean(precision)), 4)
    return out


def questions(index: SearchIndex, table: pd.DataFrame, k: int = 5) -> dict:
    known = table[table["expected_issue"].isin(set(index.docs["issue"]))]
    out = {"questions": len(known), "skipped_issue_not_in_data": len(table) - len(known)}
    if known.empty:
        return out
    share = known["expected_issue"].map(index.docs["issue"].value_counts(normalize=True))
    out["random_guess_precision_at_5"] = round(float(share.mean()), 4)
    for method in METHODS:
        matches = [(index.rank(q.question, k=k, method=method)["issue"] == q.expected_issue)
                   for q in known.itertuples()]
        out[f"{method}_precision_at_5"] = round(float(np.mean([m.sum() / k for m in matches])), 4)
        out[f"{method}_hit_at_5"] = round(float(np.mean([m.any() for m in matches])), 4)
    return out


def run() -> dict:
    settings = config.load_config()
    index = load_index()
    result = {
        "similar_complaints": similar_complaints(
            index, settings["search"]["eval_queries"], settings["model"]["seed"]),
        "questions": questions(index, pd.read_csv(config.ROOT / "eval" / "questions.csv")),
    }
    (config.ARTIFACTS / "search.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return result
