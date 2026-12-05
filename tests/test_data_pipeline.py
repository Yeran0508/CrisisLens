"""Small contract checks for the A data and annotation pipeline."""

import csv
import json
from pathlib import Path
import tempfile
import unittest

from scripts.build_annotation_pool import ANNOTATORS, build, read_csv, write_csv
from scripts.finalize_review import finalize
from scripts.merge_annotations import merge
from scripts.prepare_data import prepare


class DataPipelineTests(unittest.TestCase):
    def test_duplicate_text_does_not_leak_across_splits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            event = root / "raw" / "sample_flood_2020"
            event.mkdir(parents=True)
            (event / "train.json").write_text(json.dumps([
                {"tweet_id": 1, "tweet_text": "Flood &amp; rescue", "class_label": "requests_or_urgent_needs"},
                {"tweet_id": 2, "tweet_text": "  ", "class_label": "requests_or_urgent_needs"},
            ]))
            (event / "dev.json").write_text("[]")
            (event / "test.json").write_text(json.dumps([
                {"tweet_id": 3, "tweet_text": "flood & rescue", "class_label": "requests_or_urgent_needs"},
            ]))
            stats = prepare(root / "raw", root / "out" / "corpus.csv", root / "reports")
            rows = read_csv(root / "out" / "corpus.csv", {"message_id", "split"})
            self.assertEqual([(r["message_id"], r["split"]) for r in rows], [("tw_3", "test")])
            self.assertEqual(stats["removed_duplicates"]["duplicate_text"], 1)
            self.assertEqual(stats["invalid_rows"]["empty_text"], 1)

    def test_two_judgments_required_and_preserved_when_pool_grows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            corpus = root / "corpus.csv"
            queries = root / "queries.csv"
            output = root / "annotation"
            write_csv(corpus, ("message_id", "event_id", "text", "gold_label", "split"), [
                {"message_id": f"tw_{i}", "event_id": "flood", "text": f"Flood rescue message {i}", "gold_label": "requests_or_urgent_needs", "split": "test"}
                for i in range(1, 6)
            ])
            write_csv(queries, ("query_id", "event_id", "query", "category_hint", "scenario"), [
                {"query_id": "Q01", "event_id": "flood", "query": "flood rescue", "category_hint": "requests_or_urgent_needs", "scenario": "Find help"}
            ])
            result = build(corpus, queries, output, [], per_run=2, max_candidates=10)
            self.assertEqual(result["assignments"], 2 * result["candidates"])
            self.assertEqual(merge(output)[1], result["candidates"])
            self.assertFalse((output / "qrels.csv").exists())

            for name in ANNOTATORS:
                path = output / "by_annotator" / f"{name}.csv"
                rows = read_csv(path, {"pool_id", "relevance"})
                for row in rows:
                    row["relevance"] = "2"
                write_csv(path, tuple(rows[0]) if rows else ("pool_id", "query_id", "event_id", "query", "category_hint", "message_id", "text", "relevance", "notes"), rows)
            self.assertEqual(merge(output), (result["candidates"], 0))

            changed = False
            for name in ANNOTATORS:
                path = output / "by_annotator" / f"{name}.csv"
                rows = read_csv(path, {"pool_id", "relevance"})
                if rows and not changed:
                    rows[0]["relevance"] = "0"
                    write_csv(path, tuple(rows[0]), rows)
                    changed = True
            self.assertEqual(merge(output)[1], 1)
            self.assertFalse((output / "qrels.csv").exists())
            issues = read_csv(output / "adjudication.csv", {"pool_id", "resolved_relevance"})
            issues[0]["resolved_relevance"] = "1"
            write_csv(output / "adjudication.csv", tuple(issues[0]), issues)
            self.assertEqual(merge(output, output / "adjudication.csv"), (result["candidates"], 0))
            self.assertEqual(read_csv(output / "adjudication.csv", {"resolved_relevance"})[0]["resolved_relevance"], "1")

            run = root / "run.csv"
            write_csv(run, ("query_id", "message_id", "rank", "score"), [
                {"query_id": "Q01", "message_id": "tw_5", "rank": "1", "score": "1.0"}
            ])
            build(corpus, queries, output, [f"bm25={run}"], per_run=2, max_candidates=10)
            all_rows = [row for name in ANNOTATORS for row in read_csv(output / "by_annotator" / f"{name}.csv", {"pool_id", "relevance"})]
            self.assertGreaterEqual(sum(row["relevance"] == "2" for row in all_rows), 2 * result["candidates"] - 1)
            self.assertEqual(sum(row["relevance"] == "0" for row in all_rows), 1)

    def test_ai_review_requires_resolved_disagreements(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pool = root / "pool.csv"
            review = root / "review_sheet.csv"
            qrels = root / "qrels.csv"
            base = {"pool_id": "Q01:tw_1", "query_id": "Q01", "event_id": "flood", "query": "rescue boats", "category_hint": "requests_or_urgent_needs", "message_id": "tw_1", "text": "Need boat rescue"}
            write_csv(pool, tuple(base), [base])
            draft = {**base, "ai_grade_1": "1", "ai_grade_2": "2", "reviewed_relevance": ""}
            write_csv(review, tuple(draft), [draft])
            with self.assertRaisesRegex(ValueError, "disagreements"):
                finalize(review, pool, qrels)
            self.assertFalse(qrels.exists())
            draft["reviewed_relevance"] = "2"
            write_csv(review, tuple(draft), [draft])
            result = finalize(review, pool, qrels)
            self.assertEqual(result["explicitly_reviewed"], 1)
            self.assertEqual(read_csv(qrels, {"relevance"})[0]["relevance"], "2")


if __name__ == "__main__":
    unittest.main()
