# Data pipeline and interfaces

## Source and reproduction

Use the 19-event [QCRI HumAID-events dataset](https://huggingface.co/datasets/QCRI/HumAID-events) at revision `2e7ea23332006f075068b90d401b178d847b447a`. Its JSON files already provide `train`, `dev`, and `test` partitions for each event. The repository's download script uses public HTTPS files; no API key or Python package installation is needed.

Run from the repository root:

```bash
python3 scripts/download_humaid_events.py
python3 scripts/prepare_data.py
python3 scripts/build_annotation_pool.py
python3 scripts/merge_annotations.py
```

The last command will report unresolved judgments until team members fill their annotation files. Raw and processed message files live under ignored `data/`. The generated audit, [data_stats.md](../reports/data_stats.md), is tracked.

## Cleaning and split policy

The script validates tweet IDs and the 10 class labels, removes empty text, collapses whitespace, decodes HTML entities, and removes duplicate IDs or normalized duplicate text across **all events and splits**. Duplicate detection applies Unicode NFKC normalization and case folding; message text in the corpus keeps its original case and punctuation. For repeated text, the retained copy is selected deterministically: `test`, then `validation`, then `train`, followed by event ID and message ID. This prevents identical text from crossing evaluation partitions. The source `dev` partition is named `validation` in the output.

The source includes **10 observed class labels**, not 11. `missing_or_found_people` has only 358 clean examples, so classification should report per-class recall and macro-F1. [event_label_counts.csv](../reports/event_label_counts.csv) shows the category mix for each event. The source's category list may mention an additional “don't know / can't judge” category, but it is absent from the downloaded event-wise files and from this model's label vocabulary.

## Corpus contract for B and C

`data/processed/corpus.csv` is UTF-8 with these columns:

| Column | Meaning |
| --- | --- |
| `message_id` | Stable string `tw_<tweet_id>`, for example `tw_1065844591805390849`; keep as text to avoid large-integer rounding. |
| `event_id` | Source event directory, e.g. `california_wildfires_2018`. |
| `text` | Cleaned message text used for indexing and classification. |
| `gold_label` | Original human HumAID category. Use for supervised training and held-out classification evaluation; do **not** show to relevance annotators or use as a predicted category. |
| `split` | `train`, `validation`, or `test` from the source. |

`data/processed/labels.json` contains the ordered class vocabulary. B can index all corpus rows for historical-message search; C should fit the vocabulary and classifier on `train` only, tune on `validation`, and reserve `test` for its final held-out report. For retrieval, each query's `event_id` restricts the search corpus. Do not expose `gold_label` as the UI's predicted category; D should use C's prediction output.

## Retrieval judgments

`evaluation/queries.csv` defines 15 fixed information needs with `query_id`, `event_id`, `query`, `category_hint`, and `scenario`. The category hint is the user-selected category for category-aware experiments, not a relevance answer. See [ANNOTATION_GUIDELINES.md](../evaluation/ANNOTATION_GUIDELINES.md) for the 0–2 rubric and independent annotation workflow.

The pool builder initially creates an event-restricted lexical seed with 10 candidates per query, including two repeatable random controls. This is a starting set for annotation, **not** a retrieval baseline. Once B and D produce run CSVs, merge their top results:

```bash
python3 scripts/build_annotation_pool.py \
  --run bm25=path/to/bm25.csv \
  --run tfidf=path/to/tfidf.csv \
  --run category=path/to/category.csv
```

Each run file needs `query_id,message_id,rank,score`. Existing candidates and any saved annotations remain in the pool when it is rebuilt. The pool builder hides method names and gold labels from annotators. It assigns each candidate to two of the five teammates, yielding two independent judgments before disagreement resolution. Final `data/annotation/qrels.csv` is written only when every pooled candidate has a resolved relevance grade. B should use that file with `evaluation/queries.csv` for Precision@K and nDCG@K. Set `--per-run` to at least the largest evaluated K, and check all evaluated top-K messages appear in qrels.

The initial seed pool now has [provisional qrels](../evaluation/qrels_seed_provisional.csv) for 150 candidates. Three grades reflect explicit user corrections, 18 disagreements were adjudicated by an assistant AI, and 129 AI-pair agreements were accepted without explicit human review. Local `data/annotation/review_decisions.csv` and `review_summary.json` record the provenance. The temporary AI-named draft files were removed at the user's request. This is an integration artifact, not a final human-judged evaluation set. Expand the pool with B/D runs, judge new candidates, and update qrels before final metrics.

## Data redistribution

HumAID message text and derived annotation sheets remain outside Git under `data/`. Share them with teammates through an agreed private method and follow the [dataset publisher's terms](https://huggingface.co/datasets/QCRI/HumAID-events). Scripts, query definitions, and aggregate counts are tracked so each teammate can regenerate local files.
