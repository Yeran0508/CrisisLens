"""Merge independent relevance grades and list cases needing human resolution."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from pathlib import Path


ANNOTATORS = ("tian32", "weil15", "rz44", "wenjiec4", "yeranz2")
ISSUE_FIELDS = (
    "pool_id", "query_id", "event_id", "query", "message_id", "text",
    "annotator_1", "grade_1", "annotator_2", "grade_2", "resolved_relevance", "notes",
)
QRELS_FIELDS = ("query_id", "message_id", "relevance")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def merge(root: Path, adjudicated: Path | None = None) -> tuple[int, int]:
    pool = read_csv(root / "pool.csv")
    decisions = {}
    if adjudicated:
        for row in read_csv(adjudicated):
            grade = row.get("resolved_relevance", "").strip()
            if grade:
                if grade not in {"0", "1", "2"}:
                    raise ValueError(f"Invalid resolved grade for {row['pool_id']}: {grade}")
                decisions[row["pool_id"]] = grade

    ratings: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for name in ANNOTATORS:
        for row in read_csv(root / "by_annotator" / f"{name}.csv"):
            grade = row["relevance"].strip()
            if grade and grade not in {"0", "1", "2"}:
                raise ValueError(f"Invalid grade from {name} for {row['pool_id']}: {grade}")
            ratings[row["pool_id"]].append((name, grade, row.get("notes", "")))

    qrels = []
    issues = []
    unresolved = 0
    for row in pool:
        pair = sorted(ratings[row["pool_id"]])
        if len(pair) != 2 or pair[0][0] == pair[1][0]:
            raise ValueError(f"Expected two distinct annotators for {row['pool_id']}")
        first, second = pair
        resolved = decisions.get(row["pool_id"], "")
        if first[1] and first[1] == second[1]:
            final = first[1]
        elif resolved:
            final = resolved
        else:
            final = ""
        if final:
            qrels.append({"query_id": row["query_id"], "message_id": row["message_id"], "relevance": final})
        if not first[1] or first[1] != second[1]:
            if not final:
                unresolved += 1
            issues.append({
                "pool_id": row["pool_id"],
                "query_id": row["query_id"],
                "event_id": row["event_id"],
                "query": row["query"],
                "message_id": row["message_id"],
                "text": row["text"],
                "annotator_1": first[0],
                "grade_1": first[1],
                "annotator_2": second[0],
                "grade_2": second[1],
                "resolved_relevance": resolved,
                "notes": " | ".join(x for x in (first[2], second[2]) if x),
            })
    write_csv(root / "adjudication.csv", ISSUE_FIELDS, issues)
    qrels_path = root / "qrels.csv"
    if unresolved:
        qrels_path.unlink(missing_ok=True)
    else:
        write_csv(qrels_path, QRELS_FIELDS, qrels)
    return len(qrels), unresolved


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("data/annotation"))
    parser.add_argument("--adjudicated", type=Path, help="Adjudication CSV with resolved_relevance filled")
    args = parser.parse_args()
    complete, unresolved = merge(args.root, args.adjudicated)
    print(f"Agreed/resolved: {complete}; unresolved: {unresolved}")
    if unresolved:
        print(f"Fill {args.root / 'adjudication.csv'} after annotators submit their grades")
