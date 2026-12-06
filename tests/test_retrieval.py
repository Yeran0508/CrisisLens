"""Checks for the B retrieval module."""

import csv
from pathlib import Path
import tempfile
import unittest

from scripts.retrieval import Retriever, tokenize, write_runs


ROWS = [
    {"message_id": "tw_1", "event_id": "flood", "text": "Evacuation shelters open downtown"},
    {"message_id": "tw_2", "event_id": "flood", "text": "Power outage across the city"},
    {"message_id": "tw_3", "event_id": "flood", "text": "Shelter needs volunteers https://t.co/x"},
    {"message_id": "tw_4", "event_id": "fire", "text": "Evacuation shelters for wildfire residents"},
]


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.retriever = Retriever(ROWS)

    def test_tokenize_drops_urls_and_stopwords(self):
        self.assertEqual(tokenize("The shelters at https://t.co/x"), ["shelter"])

    def test_search_is_restricted_to_event(self):
        for method in ("bm25", "tfidf"):
            hits = self.retriever.search("flood", "evacuation shelters", method, 10)
            self.assertEqual([h["message_id"] for h in hits], ["tw_1", "tw_3"])
            self.assertEqual([h["rank"] for h in hits], [1, 2])
            self.assertTrue(all(h["event_id"] == "flood" for h in hits))

    def test_empty_or_unmatched_query_returns_nothing(self):
        self.assertEqual(self.retriever.search("flood", "the of", "bm25"), [])
        self.assertEqual(self.retriever.search("flood", "earthquake", "tfidf"), [])

    def test_unknown_event_or_method_raises(self):
        with self.assertRaises(ValueError):
            self.retriever.search("quake", "shelter")
        with self.assertRaises(ValueError):
            self.retriever.search("flood", "shelter", "dense")

    def test_write_runs_matches_pool_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            corpus, queries = root / "corpus.csv", root / "queries.csv"
            with corpus.open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["message_id", "event_id", "text"])
                writer.writeheader()
                writer.writerows(ROWS)
            queries.write_text("query_id,event_id,query\nQ1,flood,shelter\nQ2,fire,the\n")
            counts = write_runs(corpus, queries, root / "runs", 5, 1.2, 0.75)
            self.assertEqual(counts, {"bm25": 2, "tfidf": 2})
            with (root / "runs" / "bm25.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertTrue({"query_id", "message_id", "rank", "score"} <= set(rows[0]))


if __name__ == "__main__":
    unittest.main()
