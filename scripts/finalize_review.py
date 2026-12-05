"""Turn a reviewed AI draft into qrels after resolving every disagreement."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def finalize(review_path: Path, pool_path: Path, qrels_path: Path) -> dict[str, int]:
    review = read_csv(review_path)
    pool = read_csv(pool_path)
    expected = {row["pool_id"]: row for row in pool}
    if len(expected) != len(pool) or len(review) != len(pool):
        raise ValueError("Review file must contain each pooled candidate exactly once")
    seen: set[str] = set()
    qrels = []
    unresolved = []
    explicit_reviews = 0
    overrides = 0
    for row in review:
        pool_id = row["pool_id"]
        if pool_id not in expected or pool_id in seen:
            raise ValueError(f"Unknown or repeated pool ID: {pool_id}")
        seen.add(pool_id)
        original = expected[pool_id]
        for field in ("query_id", "event_id", "query", "category_hint", "message_id", "text"):
            if row[field] != original[field]:
                raise ValueError(f"Protected field {field} changed for {pool_id}")
        first, second = row["ai_grade_1"].strip(), row["ai_grade_2"].strip()
        if first not in {"0", "1", "2"} or second not in {"0", "1", "2"}:
            raise ValueError(f"Invalid AI grades for {pool_id}")
        reviewed = row["reviewed_relevance"].strip()
        if reviewed and reviewed not in {"0", "1", "2"}:
            raise ValueError(f"Invalid reviewed grade for {pool_id}")
        if reviewed:
            explicit_reviews += 1
            grade = reviewed
            if grade != first or grade != second:
                overrides += 1
        elif first == second:
            grade = first
        else:
            unresolved.append(pool_id)
            continue
        qrels.append({"query_id": row["query_id"], "message_id": row["message_id"], "relevance": grade})
    if unresolved:
        qrels_path.unlink(missing_ok=True)
        raise ValueError(
            f"{len(unresolved)} AI disagreements still need reviewed_relevance; "
            f"first IDs: {', '.join(unresolved[:5])}"
        )
    qrels_path.parent.mkdir(parents=True, exist_ok=True)
    with qrels_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("query_id", "message_id", "relevance"))
        writer.writeheader()
        writer.writerows(qrels)
    summary = {
        "candidates": len(qrels),
        "explicitly_reviewed": explicit_reviews,
        "accepted_AI_agreements_without_explicit_grade": len(qrels) - explicit_reviews,
        "review_grade_differs_from_at_least_one_AI_grade": overrides,
    }
    (qrels_path.parent / "review_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=Path("data/annotation/review_sheet.csv"))
    parser.add_argument("--pool", type=Path, default=Path("data/annotation/pool.csv"))
    parser.add_argument("--qrels", type=Path, default=Path("data/annotation/qrels.csv"))
    args = parser.parse_args()
    print(finalize(args.review, args.pool, args.qrels))
