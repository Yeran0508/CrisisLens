"""Event-restricted BM25 and TF-IDF cosine retrieval over the cleaned HumAID corpus."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re


METHODS = ("bm25", "tfidf")
STOPWORDS = frozenset(
    "a about after all also am an and any are as at be been but by can could did do does for from had has have he her "
    "his how i if in into is it its just me my no not of on or our out rt so some than that the their them there these "
    "they this those to too up us via was we were what when where which who will with would you your".split()
)
URL = re.compile(r"https?://\S+|www\.\S+")
TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    words = TOKEN.findall(URL.sub(" ", text.lower()))
    return [stem(word) for word in words if word not in STOPWORDS and (len(word) > 1 or word.isdigit())]


def stem(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


class EventIndex:
    """Inverted index for one event; both methods share its tokenization and postings."""

    def __init__(self, rows: list[dict[str, str]], k1: float = 1.2, b: float = 0.75):
        self.rows = rows
        self.k1, self.b = k1, b
        self.postings: dict[str, list[tuple[int, int]]] = defaultdict(list)
        self.lengths = []
        for doc, row in enumerate(rows):
            counts = Counter(tokenize(row["text"]))
            self.lengths.append(sum(counts.values()))
            for term, tf in counts.items():
                self.postings[term].append((doc, tf))
        self.n = len(rows)
        self.avgdl = sum(self.lengths) / self.n if self.n else 0.0
        self.tfidf_idf = {t: math.log((1 + self.n) / (1 + len(p))) + 1 for t, p in self.postings.items()}
        norms = [0.0] * self.n
        for term, plist in self.postings.items():
            idf = self.tfidf_idf[term]
            for doc, tf in plist:
                norms[doc] += ((1 + math.log(tf)) * idf) ** 2
        self.norms = [math.sqrt(value) for value in norms]

    def bm25(self, query_terms: list[str]) -> dict[int, float]:
        scores: dict[int, float] = defaultdict(float)
        for term, qtf in Counter(query_terms).items():
            plist = self.postings.get(term)
            if not plist:
                continue
            idf = math.log(1 + (self.n - len(plist) + 0.5) / (len(plist) + 0.5))
            for doc, tf in plist:
                norm = self.k1 * (1 - self.b + self.b * self.lengths[doc] / self.avgdl)
                scores[doc] += qtf * idf * tf * (self.k1 + 1) / (tf + norm)
        return scores

    def tfidf(self, query_terms: list[str]) -> dict[int, float]:
        qweights = {
            term: (1 + math.log(qtf)) * self.tfidf_idf[term]
            for term, qtf in Counter(query_terms).items()
            if term in self.postings
        }
        qnorm = math.sqrt(sum(w * w for w in qweights.values()))
        scores: dict[int, float] = defaultdict(float)
        for term, qweight in qweights.items():
            idf = self.tfidf_idf[term]
            for doc, tf in self.postings[term]:
                scores[doc] += qweight * (1 + math.log(tf)) * idf
        return {doc: score / (qnorm * self.norms[doc]) for doc, score in scores.items()}


class Retriever:
    def __init__(self, rows: list[dict[str, str]], k1: float = 1.2, b: float = 0.75):
        by_event: dict[str, list[dict[str, str]]] = defaultdict(list)
        for row in rows:
            by_event[row["event_id"]].append(row)
        self.indexes = {event: EventIndex(event_rows, k1, b) for event, event_rows in by_event.items()}

    @classmethod
    def from_csv(cls, path: Path, **params: float) -> "Retriever":
        with path.open(encoding="utf-8-sig", newline="") as handle:
            rows = [{k: row[k] for k in ("message_id", "event_id", "text")} for row in csv.DictReader(handle)]
        return cls(rows, **params)

    @property
    def events(self) -> list[str]:
        return sorted(self.indexes)

    def search(self, event: str, query: str, method: str = "bm25", top_k: int = 10) -> list[dict[str, object]]:
        if method not in METHODS:
            raise ValueError(f"Unknown method {method!r}; use one of {METHODS}")
        if event not in self.indexes:
            raise ValueError(f"Unknown event {event!r}")
        index = self.indexes[event]
        query_terms = tokenize(query)
        if not query_terms or top_k <= 0:
            return []
        scores = getattr(index, method)(query_terms)
        ranked = sorted(
            ((score, index.rows[doc]["message_id"], doc) for doc, score in scores.items() if score > 0),
            key=lambda item: (-item[0], item[1]),
        )[:top_k]
        return [
            {
                "rank": rank,
                "message_id": message_id,
                "event_id": event,
                "text": index.rows[doc]["text"],
                "score": score,
                "method": method,
            }
            for rank, (score, message_id, doc) in enumerate(ranked, 1)
        ]


RUN_FIELDS = ("query_id", "event_id", "method", "rank", "message_id", "score")


def write_runs(corpus: Path, queries: Path, output: Path, top_k: int, k1: float, b: float) -> dict[str, int]:
    retriever = Retriever.from_csv(corpus, k1=k1, b=b)
    with queries.open(encoding="utf-8-sig", newline="") as handle:
        query_rows = list(csv.DictReader(handle))
    output.mkdir(parents=True, exist_ok=True)
    counts = {}
    for method in METHODS:
        rows = [
            {"query_id": q["query_id"], **{f: hit[f] for f in RUN_FIELDS[1:] if f != "score"}, "score": f"{hit['score']:.6f}"}
            for q in query_rows
            for hit in retriever.search(q["event_id"], q["query"], method, top_k)
        ]
        with (output / f"{method}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=RUN_FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        counts[method] = len(rows)
    params = {"top_k": top_k, "bm25_k1": k1, "bm25_b": b, "tfidf": "sublinear tf, smooth idf, L2 cosine"}
    (output / "run_params.json").write_text(json.dumps(params, indent=2) + "\n", encoding="utf-8")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("data/processed/corpus.csv"))
    parser.add_argument("--queries", type=Path, default=Path("evaluation/queries.csv"))
    parser.add_argument("--output", type=Path, default=Path("evaluation/runs"))
    parser.add_argument("--top-k", type=int, default=100)
    parser.add_argument("--k1", type=float, default=1.2)
    parser.add_argument("--b", type=float, default=0.75)
    args = parser.parse_args()
    print(write_runs(args.corpus, args.queries, args.output, args.top_k, args.k1, args.b))
