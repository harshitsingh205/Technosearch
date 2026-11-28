"""Semantic search (paper Sec. V-B) and natural-language filter parsing.

Backends
--------
* ``tfidf``  - default; offline, no model download (scikit-learn).
* ``sbert``  - sentence-transformers (e.g. all-MiniLM-L6-v2), as in the paper.
  Install with ``pip install .[sbert]``.
Similarity is cosine, Eq. (1): sim(q, c) = (q . c) / (||q|| ||c||).
"""
from __future__ import annotations
import re
import numpy as np


def cosine(q: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Eq. (1): cosine similarity between query vector q and each row of C."""
    qn = np.linalg.norm(q)
    cn = np.linalg.norm(C, axis=1)
    denom = qn * cn
    denom[denom == 0] = 1.0
    return (C @ q) / denom


class SemanticIndex:
    def __init__(self, backend: str = "tfidf", model: str = "all-MiniLM-L6-v2"):
        self.backend = backend
        self.model_name = model
        self.min_score = 0.05 if backend == "tfidf" else 0.25
        self._matrix = None
        self._vec = None
        self._model = None

    def fit(self, texts: list[str]) -> None:
        if not texts:
            self._matrix = np.zeros((0, 1))
            return
        if self.backend == "tfidf":
            from sklearn.feature_extraction.text import TfidfVectorizer
            self._vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english", sublinear_tf=True)
            self._matrix = self._vec.fit_transform(texts).toarray()
        elif self.backend == "sbert":
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
            self._matrix = np.asarray(self._model.encode(texts))
        else:
            raise ValueError(f"unknown backend: {self.backend}")

    def similarities(self, query: str) -> np.ndarray:
        if self._matrix is None or len(self._matrix) == 0:
            return np.zeros(0)
        if self.backend == "tfidf":
            q = self._vec.transform([query]).toarray()[0]
        else:
            q = np.asarray(self._model.encode([query]))[0]
        return cosine(q, self._matrix)


# --- natural-language readiness conditions -> structured TRL/MRL filters ------
_OPS = [
    (r"between|from", "between"),
    (r"at least|minimum|>=|no less than", "ge"),
    (r"at most|maximum|<=|no more than", "le"),
    (r"above|over|greater than|more than|>", "gt"),
    (r"below|under|less than|<", "lt"),
    (r"equal to|equals|=|of|level", "eq"),
]


def parse_level(query: str, kind: str):
    """Extract a TRL/MRL condition. Returns (min, max, remaining_query)."""
    for op_pat, op in _OPS:
        if op == "between":
            m = re.search(rf"\b{kind}\s*(?:{op_pat})\s*(\d+)\s*(?:and|to|-)\s*(\d+)", query, re.I)
            if m:
                a, b = sorted((int(m.group(1)), int(m.group(2))))
                return a, b, (query[:m.start()] + " " + query[m.end():]).strip()
            continue
        m = re.search(rf"\b{kind}\s*(?:{op_pat})\s*(\d+)", query, re.I)
        if m:
            n = int(m.group(1))
            lo, hi = {"ge": (n, None), "gt": (n + 1, None), "le": (None, n),
                      "lt": (None, n - 1), "eq": (n, n)}[op]
            return lo, hi, (query[:m.start()] + " " + query[m.end():]).strip()
    return None, None, query


def parse_query(query: str) -> tuple[str, dict]:
    trl_min, trl_max, query = parse_level(query, "TRL")
    mrl_min, mrl_max, query = parse_level(query, "MRL")
    filt = {"trl_min": trl_min, "trl_max": trl_max, "mrl_min": mrl_min, "mrl_max": mrl_max}
    text = re.sub(r"\b(with|and|having|that have|which have)\s*$", "", query.strip(), flags=re.I).strip()
    return text, {k: v for k, v in filt.items() if v is not None}


class Engine:
    """Ties the database, scorer and semantic index together."""

    def __init__(self, conn, backend: str = "tfidf"):
        from . import db
        self.db = db
        self.conn = conn
        self.index = SemanticIndex(backend)
        self.refresh()

    def refresh(self) -> None:
        self.companies = self.db.fetch_companies(self.conn)
        self.index.fit([self._doc(c) for c in self.companies])

    @staticmethod
    def _doc(c: dict) -> str:
        return f"{c['name']}. {c['domain']}. {c['description']} Frameworks: {', '.join(c['frameworks'])}"

    def search(self, query: str = "", domain: str | None = None, framework: str | None = None,
               trl_min=None, trl_max=None, mrl_min=None, mrl_max=None, limit: int = 10) -> list[dict]:
        text, parsed = parse_query(query or "")
        f = {"trl_min": trl_min, "trl_max": trl_max, "mrl_min": mrl_min, "mrl_max": mrl_max}
        f = {**parsed, **{k: v for k, v in f.items() if v is not None}}  # explicit args win
        sims = self.index.similarities(text) if text else None
        results = []
        for i, c in enumerate(self.companies):
            if domain and domain.lower() not in c["domain"].lower():
                continue
            if framework and framework.lower() not in [x.lower() for x in c["frameworks"]]:
                continue
            if "trl_min" in f and c["trl"] < f["trl_min"]: continue
            if "trl_max" in f and c["trl"] > f["trl_max"]: continue
            if "mrl_min" in f and c["mrl"] < f["mrl_min"]: continue
            if "mrl_max" in f and c["mrl"] > f["mrl_max"]: continue
            score = None
            if sims is not None:
                score = float(sims[i])
                if score < self.index.min_score:
                    continue
            results.append({**c, "score": score})
        results.sort(key=lambda r: (-(r["score"] or 0), -r["trl"], r["name"]))
        return results[:limit]

    def compare(self, ids: list[int]) -> list[dict]:
        by_id = {c["id"]: c for c in self.companies}
        return [by_id[i] for i in ids if i in by_id]

    def add(self, rec: dict) -> int:
        cid = self.db.add_company(self.conn, rec)
        self.refresh()
        return cid

    def remove(self, cid: int) -> bool:
        ok = self.db.delete_company(self.conn, cid)
        self.refresh()
        return ok
