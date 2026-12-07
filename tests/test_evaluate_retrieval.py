"""Check the Top-10 metric definitions and the missing-label guard."""

import math
from pathlib import Path
import tempfile
import unittest

from scripts.evaluate_retrieval import evaluate, ndcg, paired_randomization, precision

ROOT = Path(__file__).resolve().parents[1]


class MetricTests(unittest.TestCase):
    def test_precision_counts_grades_one_and_two_over_k(self):
        self.assertEqual(precision([2, 0, 1], 3), 2 / 3)
        self.assertEqual(precision([2], 10), 0.1)

    def test_ndcg_uses_exponential_gain_and_judged_ideal(self):
        dcg = 3 + 0 + 1 / 2
        ideal = 3 + 3 / math.log2(3) + 1 / 2
        self.assertAlmostEqual(ndcg([2, 0, 1], [2, 1, 0, 2], 3), dcg / ideal)
        self.assertEqual(ndcg([0, 0], [0, 0], 2), 0.0)

    def test_randomization_is_one_for_identical_runs(self):
        self.assertEqual(paired_randomization([0.5, 0.7], [0.5, 0.7]), 1.0)


class EvaluationTests(unittest.TestCase):
    def test_committed_runs_reproduce_without_missing_labels(self):
        metrics, per_query = evaluate(ROOT / "evaluation/queries.csv", ROOT / "evaluation/qrels_top10.csv",
                                      ROOT / "evaluation/runs", 10)
        self.assertEqual(metrics["queries"], 15)
        self.assertEqual(metrics["judged_pairs"], 318)
        self.assertEqual(len(per_query), 45)

    def test_unjudged_result_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            qrels = Path(tmp) / "qrels.csv"
            lines = (ROOT / "evaluation/qrels_top10.csv").read_text().splitlines()
            qrels.write_text("\n".join(l for l in lines if "tw_1061356202985025536" not in l) + "\n")
            with self.assertRaises(ValueError):
                evaluate(ROOT / "evaluation/queries.csv", qrels, ROOT / "evaluation/runs", 10)


if __name__ == "__main__":
    unittest.main()
