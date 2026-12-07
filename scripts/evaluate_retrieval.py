"""Score the fixed Top-10 retrieval runs against evaluation/qrels_top10.csv."""
import argparse
from collections import defaultdict
import csv
from itertools import product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METHODS = {"bm25": "BM25", "tfidf": "TF-IDF cosine", "category_boost": "Category-aware BM25 (boost)"}


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def load_qrels(path):
    qrels = defaultdict(dict)
    for row in read_csv(path):
        grade = int(row["relevance"])
        if grade not in (0, 1, 2):
            raise ValueError(f"Bad relevance {grade} for {row['query_id']} {row['message_id']}")
        if row["message_id"] in qrels[row["query_id"]]:
            raise ValueError(f"Duplicate judgment for {row['query_id']} {row['message_id']}")
        qrels[row["query_id"]][row["message_id"]] = grade
    return qrels


def load_run(path, queries, k):
    ranked = defaultdict(list)
    for row in read_csv(path):
        if row["event_id"] != queries[row["query_id"]]["event_id"]:
            raise ValueError(f"{path.name}: {row['query_id']} result outside its event")
        ranked[row["query_id"]].append((int(row["rank"]), row["message_id"]))
    run = {}
    for query_id in queries:
        hits = sorted(ranked.get(query_id, []))
        if [r for r, _ in hits[:k]] != list(range(1, min(k, len(hits)) + 1)):
            raise ValueError(f"{path.name}: ranks for {query_id} are not 1..n")
        run[query_id] = [m for _, m in hits[:k]]
    return run


def precision(grades, k):
    return sum(g >= 1 for g in grades) / k


def dcg(grades):
    return sum((2 ** g - 1) / math.log2(rank + 1) for rank, g in enumerate(grades, 1))


def ndcg(grades, judged, k):
    ideal = dcg(sorted(judged, reverse=True)[:k])
    return dcg(grades) / ideal if ideal else 0.0


def paired_randomization(a, b):
    """Exact two-sided p-value for the mean paired difference (sign flips)."""
    diffs = [x - y for x, y in zip(a, b)]
    observed = abs(sum(diffs))
    hits = total = 0
    for signs in product((1, -1), repeat=len(diffs)):
        total += 1
        hits += abs(sum(s * d for s, d in zip(signs, diffs))) >= observed - 1e-12
    return hits / total


def evaluate(queries_path, qrels_path, runs_dir, k):
    queries = {row["query_id"]: row for row in read_csv(queries_path)}
    qrels = load_qrels(qrels_path)
    per_query, summary = [], {}
    scores = {}
    for name, label in METHODS.items():
        run = load_run(runs_dir / f"{name}.csv", queries, k)
        missing = [(q, m) for q, ms in run.items() for m in ms if m not in qrels[q]]
        if missing:
            raise ValueError(f"{name}: {len(missing)} Top-{k} results lack judgments, e.g. {missing[:3]}")
        p_scores, n_scores = [], []
        for query_id, messages in run.items():
            grades = [qrels[query_id][m] for m in messages]
            p, n = precision(grades, k), ndcg(grades, qrels[query_id].values(), k)
            p_scores.append(p)
            n_scores.append(n)
            per_query.append({
                "query_id": query_id, "method": name, "results": len(messages),
                "grade_2": grades.count(2), "grade_1": grades.count(1), "grade_0": grades.count(0),
                f"precision_at_{k}": round(p, 6), f"ndcg_at_{k}": round(n, 6),
            })
        scores[name] = {"precision": p_scores, "ndcg": n_scores}
        summary[name] = {
            "label": label,
            f"precision_at_{k}": sum(p_scores) / len(p_scores),
            f"ndcg_at_{k}": sum(n_scores) / len(n_scores),
        }

    comparisons = []
    for a, b in (("category_boost", "bm25"), ("category_boost", "tfidf"), ("bm25", "tfidf")):
        for metric in ("precision", "ndcg"):
            x, y = scores[a][metric], scores[b][metric]
            comparisons.append({
                "a": a, "b": b, "metric": f"{metric}_at_{k}",
                "mean_difference": sum(x) / len(x) - sum(y) / len(y),
                "wins": sum(i > j + 1e-12 for i, j in zip(x, y)),
                "ties": sum(abs(i - j) <= 1e-12 for i, j in zip(x, y)),
                "losses": sum(i < j - 1e-12 for i, j in zip(x, y)),
                "randomization_p": paired_randomization(x, y),
            })

    metrics = {
        "k": k,
        "queries": len(queries),
        "judged_pairs": sum(len(v) for v in qrels.values()),
        "relevant_grades_for_precision": [1, 2],
        "gain": "2^relevance - 1",
        "discount": "log2(rank + 1)",
        "ideal_dcg": "all judged candidates for the query",
        "methods": summary,
        "comparisons": comparisons,
    }
    return metrics, per_query


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, default=ROOT / "evaluation/queries.csv")
    parser.add_argument("--qrels", type=Path, default=ROOT / "evaluation/qrels_top10.csv")
    parser.add_argument("--runs", type=Path, default=ROOT / "evaluation/runs")
    parser.add_argument("--out", type=Path, default=ROOT / "reports/retrieval")
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()

    metrics, per_query = evaluate(args.queries, args.qrels, args.runs, args.k)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    with (args.out / "per_query.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(per_query[0]))
        writer.writeheader()
        writer.writerows(per_query)

    for name, row in metrics["methods"].items():
        print(f"{row['label']:<30} P@{args.k} {row[f'precision_at_{args.k}']:.4f}  "
              f"nDCG@{args.k} {row[f'ndcg_at_{args.k}']:.4f}")


if __name__ == "__main__":
    main()
