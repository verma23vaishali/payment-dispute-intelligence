"""Predict a complaint's issue from its text.

Two models compete on a validation period. The winner is retrained and scored once on
the most recent complaints, which it has never seen.
"""
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer

from . import config
from .dataset import load_complaints
from .embed import embed


def time_split(df: pd.DataFrame, train: float = 0.7, valid: float = 0.1):
    """Split by date order, so the model is always tested on later complaints."""
    a, b = int(len(df) * train), int(len(df) * (train + valid))
    return df.iloc[:a], df.iloc[a:b], df.iloc[b:]


def candidates(seed: int) -> dict:
    def logistic():
        return LogisticRegression(max_iter=2000, class_weight="balanced", random_state=seed)

    return {
        "tfidf_logistic": make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=100_000,
                            sublinear_tf=True, stop_words="english"), logistic()),
        "embedding_logistic": make_pipeline(FunctionTransformer(embed), logistic()),
    }


def score(model, df: pd.DataFrame) -> dict:
    predicted = model.predict(df["narrative"].tolist())
    return {"accuracy": round(float(accuracy_score(df["issue"], predicted)), 4),
            "macro_f1": round(float(f1_score(df["issue"], predicted, average="macro",
                                             zero_division=0)), 4)}


def run() -> dict:
    settings = config.load_config()["model"]
    df = load_complaints()
    df = df[df["narrative"].str.split().str.len() >= settings["min_words"]]
    train, valid, test = time_split(df)
    # Pick the issues from the training period only; the test period must not influence it.
    counts = train["issue"].value_counts()
    issues = counts[counts >= settings["min_examples_per_issue"]].index
    if len(issues) < 2:
        raise ValueError("Not enough labelled complaints to train a classifier")
    covered = float(test["issue"].isin(issues).mean())
    train, valid, test = (part[part["issue"].isin(issues)] for part in (train, valid, test))

    models = candidates(settings["seed"])
    validation = {name: score(m.fit(train["narrative"].tolist(), train["issue"]), valid)
                  for name, m in models.items()}
    best = max(validation, key=lambda name: validation[name]["macro_f1"])

    fit_on = pd.concat([train, valid])
    model = models[best].fit(fit_on["narrative"].tolist(), fit_on["issue"])
    baseline = DummyClassifier(strategy="most_frequent").fit(
        np.zeros((len(fit_on), 1)), fit_on["issue"])
    predicted_base = baseline.predict(np.zeros((len(test), 1)))
    report = classification_report(test["issue"], model.predict(test["narrative"].tolist()),
                                   output_dict=True, zero_division=0)
    result = {
        "chosen_model": best,
        "validation": validation,
        "test": score(model, test),
        "baseline_most_common_issue": {
            "accuracy": round(float(accuracy_score(test["issue"], predicted_base)), 4),
            "macro_f1": round(float(f1_score(test["issue"], predicted_base, average="macro",
                                             zero_division=0)), 4)},
        "issues_predicted": len(issues),
        "share_of_test_complaints_covered": round(covered, 4),
        "train_rows": len(fit_on), "test_rows": len(test),
        "test_period": [str(test["date_received"].min().date()),
                        str(test["date_received"].max().date())],
        "f1_by_issue": {k: {"f1": round(v["f1-score"], 3), "complaints": int(v["support"])}
                        for k, v in report.items() if k in set(issues)},
    }
    config.ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, config.ARTIFACTS / "issue_classifier.joblib")
    (config.ARTIFACTS / "classifier.json").write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k != "f1_by_issue"}, indent=2))
    return result
