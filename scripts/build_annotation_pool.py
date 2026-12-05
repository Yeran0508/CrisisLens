"""Pool event-restricted retrieval candidates and assign blind relevance judgments."""

from __future__ import annotations

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import re


ANNOTATORS = ("tian32", "weil15", "rz44", "wenjiec4", "yeranz2")
STOPWORDS = {"a", "and", "after", "for", "in", "of", "the", "to", "with"}
POOL_FIELDS = ("pool_id", "query_id", "event_id", "query", "category_hint", "message_id", "text")
JUDGE_FIELDS = POOL_FIELDS + ("relevance", "notes")


def read_csv(path: Path, required: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"{path} needs columns {sorted(required)}")
        return list(reader)


def terms(text: str) -> set[str]:
    return {word.rstrip("s") for word in re.findall(r"[a-z]+", text.lower()) if word not in STOPWORDS}


def seed_results(query: dict[str, str], event_rows: list[dict[str, str]], limit: int) -> list[str]:
    qterms = terms(query["query"])
    scored = []
    for row in event_rows:
        overlap = len(qterms & terms(row["text"]))
        if overlap:
            scored.append((-overlap, row["message_id"]))
    ranked = [message_id for _, message_id in sorted(scored)[: max(0, limit - 2)]]
    # Include two repeatable random controls so annotators see likely negatives.
    controls = sorted(
        (row["message_id"] for row in event_rows if row["message_id"] not in ranked),
        key=lambda message_id: sha256(f"{query['query_id']}:{message_id}".encode()).hexdigest(),
    )[:2]
    return (ranked + controls)[:limit]


def read_run(spec: str, queries: dict[str, dict[str, str]], corpus: dict[str, dict[str, str]], per_run: int) -> tuple[str, dict[str, list[str]]]:
    if "=" not in spec:
        raise ValueError("Use --run name=path.csv")
    name, path_text = spec.split("=", 1)
    if not name:
        raise ValueError("Run name must not be empty")
    rows = read_csv(Path(path_text), {"query_id", "message_id", "rank", "score"})
    grouped: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for row in rows:
        qid, mid = row["query_id"], row["message_id"]
        if qid not in queries or mid not in corpus:
            raise ValueError(f"Unknown query or message in {name}: {qid}, {mid}")
        if corpus[mid]["event_id"] != queries[qid]["event_id"]:
            raise ValueError(f"Event mismatch in {name}: {qid}, {mid}")
        rank = int(row["rank"])
        if rank < 1:
            raise ValueError(f"Invalid rank in {name}: {rank}")
        grouped[qid].append((rank, mid))
    result: dict[str, list[str]] = {}
    for qid, items in grouped.items():
        ranked = sorted(items)
        if len({rank for rank, _ in ranked}) != len(ranked):
            raise ValueError(f"Duplicate rank in {name}: {qid}")
        result[qid] = [mid for _, mid in ranked[:per_run]]
    return name, result


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build(corpus_path: Path, queries_path: Path, output: Path, run_specs: list[str], per_run: int, max_candidates: int) -> dict[str, int]:
    corpus_rows = read_csv(corpus_path, {"message_id", "event_id", "text", "gold_label", "split"})
    corpus = {row["message_id"]: row for row in corpus_rows}
    if len(corpus) != len(corpus_rows):
        raise ValueError("Duplicate message IDs in corpus")
    by_event: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in corpus_rows:
        by_event[row["event_id"]].append(row)
    query_rows = read_csv(queries_path, {"query_id", "event_id", "query", "category_hint", "scenario"})
    queries = {row["query_id"]: row for row in query_rows}
    if len(queries) != len(query_rows):
        raise ValueError("Duplicate query IDs")
    for query in query_rows:
        if query["event_id"] not in by_event:
            raise ValueError(f"Unknown query event: {query['event_id']}")

    run_lists = [read_run(spec, queries, corpus, per_run) for spec in run_specs]
    old_pool = read_csv(output / "pool.csv", set(POOL_FIELDS)) if (output / "pool.csv").exists() else []
    old_by_query: dict[str, list[str]] = defaultdict(list)
    for row in old_pool:
        old_by_query[row["query_id"]].append(row["message_id"])

    pool: list[dict[str, str]] = []
    for query in query_rows:
        qid = query["query_id"]
        selected = list(dict.fromkeys(old_by_query[qid]))
        sources = [seed_results(query, by_event[query["event_id"]], per_run)]
        sources += [run.get(qid, []) for _, run in run_lists]
        # Round-robin sampling lets each method contribute before the cap.
        for index in range(per_run):
            for source in sources:
                if index < len(source) and source[index] not in selected and len(selected) < max_candidates:
                    selected.append(source[index])
        if any(mid not in selected for source in sources for mid in source):
            raise ValueError(
                f"Candidate cap hides a top result for {qid}; increase --max-candidates "
                "so every evaluated top-K can be judged"
            )
        for mid in selected:
            row = corpus[mid]
            pool.append({
                "pool_id": f"{qid}:{mid}",
                "query_id": qid,
                "event_id": query["event_id"],
                "query": query["query"],
                "category_hint": query["category_hint"],
                "message_id": mid,
                "text": row["text"],
            })
    pool.sort(key=lambda row: (row["query_id"], row["message_id"]))
    write_csv(output / "pool.csv", POOL_FIELDS, pool)

    pair_options = list(combinations(ANNOTATORS, 2))
    assigned: dict[str, list[dict[str, str]]] = {name: [] for name in ANNOTATORS}
    prior: dict[str, dict[str, dict[str, str]]] = {}
    for name in ANNOTATORS:
        path = output / "by_annotator" / f"{name}.csv"
        prior[name] = {row["pool_id"]: row for row in read_csv(path, set(JUDGE_FIELDS))} if path.exists() else {}
    prior_pairs: dict[str, tuple[str, str]] = {}
    for row in pool:
        names = tuple(name for name in ANNOTATORS if row["pool_id"] in prior[name])
        if names:
            if len(names) != 2:
                raise ValueError(f"Incomplete prior assignment for {row['pool_id']}")
            prior_pairs[row["pool_id"]] = names
    loads = {name: 0 for name in ANNOTATORS}
    pair_counts = {pair: 0 for pair in pair_options}
    for pair in prior_pairs.values():
        pair_counts[pair] += 1
        for name in pair:
            loads[name] += 1
    for row in pool:
        pair = prior_pairs.get(row["pool_id"])
        if pair is None:
            pair = min(
                pair_options,
                key=lambda p: (loads[p[0]] + loads[p[1]], max(loads[p[0]], loads[p[1]]), pair_counts[p], p),
            )
            pair_counts[pair] += 1
            for name in pair:
                loads[name] += 1
        for name in pair:
            old = prior[name].get(row["pool_id"], {})
            assigned[name].append({**row, "relevance": old.get("relevance", ""), "notes": old.get("notes", "")})
    for name in ANNOTATORS:
        write_csv(output / "by_annotator" / f"{name}.csv", JUDGE_FIELDS, assigned[name])
    return {"queries": len(queries), "candidates": len(pool), "assignments": sum(map(len, assigned.values()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("data/processed/corpus.csv"))
    parser.add_argument("--queries", type=Path, default=Path("evaluation/queries.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/annotation"))
    parser.add_argument("--run", action="append", default=[], help="name=path.csv; repeat for each retrieval method")
    parser.add_argument("--per-run", type=int, default=10)
    parser.add_argument("--max-candidates", type=int, default=100)
    args = parser.parse_args()
    if args.per_run < 2 or args.max_candidates < args.per_run:
        parser.error("--per-run must be >= 2 and --max-candidates must be >= --per-run")
    print(build(args.corpus, args.queries, args.output, args.run, args.per_run, args.max_candidates))
