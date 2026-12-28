"""Hybrid search: keyword matching (BM25) plus meaning (vectors)."""
import json

import joblib
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer

from . import config
from .dataset import load_complaints
from .embed import embed


class BM25:
    """The standard keyword ranking formula, stored as a sparse matrix."""

    def __init__(self, texts, k1: float = 1.5, b: float = 0.75):
        self.vectorizer = CountVectorizer(stop_words="english", min_df=1)
        counts = self.vectorizer.fit_transform(texts).tocsr().astype(np.float32)
        lengths = np.asarray(counts.sum(axis=1)).ravel()
        doc_freq = np.bincount(counts.indices, minlength=counts.shape[1])
        idf = np.log(1 + (counts.shape[0] - doc_freq + 0.5) / (doc_freq + 0.5))
        rows = np.repeat(np.arange(counts.shape[0]), np.diff(counts.indptr))
        norm = k1 * (1 - b + b * lengths[rows] / lengths.mean())
        weights = idf[counts.indices] * counts.data * (k1 + 1) / (counts.data + norm)
        self.matrix = sparse.csr_matrix((weights, counts.indices, counts.indptr),
                                        shape=counts.shape, dtype=np.float32).T.tocsr()

    def scores(self, query: str) -> np.ndarray:
        terms = self.vectorizer.transform([query]).indices
        return np.asarray(self.matrix[terms].sum(axis=0)).ravel()


class SearchIndex:
    def __init__(self, docs: pd.DataFrame):
        self.docs = docs.reset_index(drop=True)
        self.bm25 = BM25(self.docs["narrative"])
        self.vectors = embed(self.docs["narrative"])

    def rank(self, query: str, k: int = 5, method: str = "hybrid", pool: int = 50) -> pd.DataFrame:
        similarity = self.vectors @ embed([query])[0]
        if method == "vector":
            fused = similarity
        else:
            keyword = self.bm25.scores(query)
            if method == "keyword":
                fused = keyword
            elif method == "hybrid":
                # Reciprocal rank fusion: reward complaints that rank well on either list.
                fused = np.zeros(len(self.docs))
                for scores in (similarity, keyword):
                    top = np.argsort(-scores, kind="stable")[:pool]
                    top = top[scores[top] > 0]
                    fused[top] += 1 / (60 + np.arange(1, len(top) + 1))
            else:
                raise ValueError(f"Unknown method: {method}")
        order = np.argsort(-fused, kind="stable")[:k]
        order = order[fused[order] > 0]
        return self.docs.iloc[order].assign(score=fused[order], similarity=similarity[order])


def load_index() -> SearchIndex:
    return joblib.load(config.ARTIFACTS / "search_index.joblib")


def run() -> None:
    docs = load_complaints()
    index = SearchIndex(docs)
    config.ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(index, config.ARTIFACTS / "search_index.joblib")
    (config.ARTIFACTS / "index.json").write_text(json.dumps(
        {"complaints_indexed": len(docs), "vector_size": int(index.vectors.shape[1])}))
    print(f"Indexed {len(docs)} complaints")
