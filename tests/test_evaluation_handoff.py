"""Guard the fixed Top-10 run/qrels contract used for retrieval evaluation."""

from collections import defaultdict
import csv
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


class EvaluationHandoffTests(unittest.TestCase):
    def test_every_method_top_ten_has_a_relevance_grade(self):
        queries = {row["query_id"]: row for row in read_csv(ROOT / "evaluation/queries.csv")}
        qrels_rows = read_csv(ROOT / "evaluation/qrels_top10.csv")
        qrels = {(row["query_id"], row["message_id"]): row["relevance"] for row in qrels_rows}
        self.assertEqual(len(qrels), len(qrels_rows))
        self.assertEqual(len(qrels), 318)
        self.assertTrue(set(qrels.values()) <= {"0", "1", "2"})

        for name in ("bm25", "tfidf", "category_boost"):
            with self.subTest(method=name):
                runs = defaultdict(list)
                for row in read_csv(ROOT / f"evaluation/runs/{name}.csv"):
                    if int(row["rank"]) <= 10:
                        self.assertEqual(row["event_id"], queries[row["query_id"]]["event_id"])
                        runs[row["query_id"]].append(row)
                self.assertEqual(set(runs), set(queries))
                for query_id, hits in runs.items():
                    self.assertEqual([int(hit["rank"]) for hit in hits], list(range(1, 11)))
                    self.assertTrue(all((query_id, hit["message_id"]) in qrels for hit in hits))

        settings = json.loads((ROOT / "evaluation/runs/category_boost.json").read_text())
        self.assertEqual(settings, {"method": "bm25", "mode": "boost", "top_k": 10, "boost_factor": 1.5})


if __name__ == "__main__":
    unittest.main()
