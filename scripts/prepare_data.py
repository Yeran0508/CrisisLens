"""Build a deterministic, event-aware corpus from QCRI/HumAID-events.

Run from the repository root after scripts/download_humaid_events.py.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
import html
import json
from pathlib import Path
import re
import unicodedata


SPLITS = {"train": "train", "dev": "validation", "test": "test"}
PRIORITY = {"test": 0, "validation": 1, "train": 2}
LABELS = (
    "caution_and_advice",
    "displaced_people_and_evacuations",
    "infrastructure_and_utility_damage",
    "injured_or_dead_people",
    "missing_or_found_people",
    "not_humanitarian",
    "other_relevant_information",
    "requests_or_urgent_needs",
    "rescue_volunteering_or_donation_effort",
    "sympathy_and_support",
)
FIELDS = ("message_id", "event_id", "text", "gold_label", "split")


def text_key(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(html.unescape(value).split())


def make_table(title: str, counts: Counter[str]) -> str:
    lines = [f"### {title}", "", "| Value | Count |", "| --- | ---: |"]
    if counts:
        lines.extend(f"| `{key}` | {counts[key]:,} |" for key in sorted(counts))
    else:
        lines.append("| None | 0 |")
    return "\n".join(lines)


def prepare(raw_root: Path, output: Path, report_root: Path) -> dict:
    event_dirs = sorted(p for p in raw_root.iterdir() if p.is_dir())
    if not event_dirs:
        raise ValueError(f"No event directories found in {raw_root}")

    candidates: list[dict[str, str]] = []
    invalid: Counter[str] = Counter()
    raw_by_split: Counter[str] = Counter()
    for event_dir in event_dirs:
        for source_split, split in SPLITS.items():
            source = event_dir / f"{source_split}.json"
            if not source.is_file():
                raise FileNotFoundError(source)
            rows = json.loads(source.read_text(encoding="utf-8"))
            if not isinstance(rows, list):
                raise ValueError(f"Expected a JSON array: {source}")
            raw_by_split[split] += len(rows)
            for row in rows:
                if not isinstance(row, dict):
                    invalid["non_object"] += 1
                    continue
                raw_id = row.get("tweet_id")
                if isinstance(raw_id, bool) or not re.fullmatch(r"[0-9]+", str(raw_id)):
                    invalid["invalid_tweet_id"] += 1
                    continue
                text = clean_text(row.get("tweet_text"))
                if not text:
                    invalid["empty_text"] += 1
                    continue
                label = row.get("class_label")
                if label not in LABELS:
                    invalid["invalid_label"] += 1
                    continue
                candidates.append(
                    {
                        "message_id": f"tw_{raw_id}",
                        "event_id": event_dir.name,
                        "text": text,
                        "gold_label": label,
                        "split": split,
                    }
                )

    # Prefer test, then validation, then train copies. This preserves held-out
    # examples and prevents identical text from appearing in multiple splits.
    candidates.sort(
        key=lambda row: (PRIORITY[row["split"]], row["event_id"], row["message_id"])
    )
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()
    duplicates: Counter[str] = Counter()
    corpus: list[dict[str, str]] = []
    for row in candidates:
        key = text_key(row["text"])
        if row["message_id"] in seen_ids:
            duplicates["duplicate_message_id"] += 1
            continue
        if key in seen_texts:
            duplicates["duplicate_text"] += 1
            continue
        seen_ids.add(row["message_id"])
        seen_texts.add(key)
        corpus.append(row)
    corpus.sort(key=lambda row: (row["event_id"], row["message_id"]))

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(corpus)
    (output.parent / "labels.json").write_text(
        json.dumps(LABELS, indent=2) + "\n", encoding="utf-8"
    )

    event_counts = Counter(row["event_id"] for row in corpus)
    label_counts = Counter(row["gold_label"] for row in corpus)
    split_counts = Counter(row["split"] for row in corpus)
    event_split: dict[str, Counter[str]] = defaultdict(Counter)
    event_label: dict[str, Counter[str]] = defaultdict(Counter)
    for row in corpus:
        event_split[row["event_id"]][row["split"]] += 1
        event_label[row["event_id"]][row["gold_label"]] += 1
    stats = {
        "source": "https://huggingface.co/datasets/QCRI/HumAID-events",
        "raw_rows": sum(raw_by_split.values()),
        "clean_rows": len(corpus),
        "events": len(event_dirs),
        "raw_by_split": dict(sorted(raw_by_split.items())),
        "invalid_rows": dict(sorted(invalid.items())),
        "removed_duplicates": dict(sorted(duplicates.items())),
        "by_split": dict(sorted(split_counts.items())),
        "by_event": dict(sorted(event_counts.items())),
        "by_label": dict(sorted(label_counts.items())),
        "by_event_and_split": {
            event: dict(sorted(counts.items())) for event, counts in sorted(event_split.items())
        },
        "by_event_and_label": {
            event: {label: counts[label] for label in LABELS}
            for event, counts in sorted(event_label.items())
        },
    }
    report_root.mkdir(parents=True, exist_ok=True)
    with (report_root / "event_label_counts.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("event_id", *LABELS))
        for event, counts in sorted(event_label.items()):
            writer.writerow((event, *(counts[label] for label in LABELS)))
    (report_root / "data_stats.json").write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf-8"
    )
    report = [
        "# HumAID data audit",
        "",
        f"Source: {stats['source']}",
        "",
        f"Raw rows: **{stats['raw_rows']:,}**. Clean rows: **{stats['clean_rows']:,}**. Events: **{stats['events']}**.",
        "",
        "The original `train`/`dev`/`test` splits are preserved as `train`/`validation`/`test`. "
        "Duplicate text is checked globally after whitespace cleanup, HTML entity decoding, "
        "Unicode NFKC normalization and case folding. When copies occur, the test copy is "
        "retained before validation, then train. Original message text retains its case and punctuation.",
        "",
        make_table("Clean rows by split", split_counts),
        "",
        make_table("Clean rows by event", event_counts),
        "",
        make_table("Clean rows by gold label", label_counts),
        "",
        make_table("Invalid rows removed", invalid),
        "",
        make_table("Duplicates removed", duplicates),
        "",
        "The smallest class is `missing_or_found_people`; use macro-F1 and per-class recall "
        "when evaluating classification. Event sizes also vary substantially.",
        "",
    ]
    (report_root / "data_stats.md").write_text("\n".join(report), encoding="utf-8")
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/humaid_events"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/corpus.csv"))
    parser.add_argument("--reports", type=Path, default=Path("reports"))
    args = parser.parse_args()
    result = prepare(args.raw, args.output, args.reports)
    print(f"Prepared {result['clean_rows']:,} rows from {result['events']} events")
