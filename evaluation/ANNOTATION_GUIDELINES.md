# CrisisLens retrieval relevance annotation

## Purpose

Judge whether a message answers the **query within its specified disaster event**. The `category_hint` is the user's selected information type for category-aware retrieval; it is a search preference, **not a gold label** and does not determine relevance by itself. Do not use the HumAID `gold_label` field when judging.

## Relevance scale

| Grade | Meaning | Example for “stranded families need boat rescue” |
| --- | --- | --- |
| **2** | Directly addresses the information need with specific useful information. | A message says people are trapped at a named location and ask for a boat. |
| **1** | Related, but general, indirect, incomplete, or only partly useful. | A message says rescue boats are operating in the flood zone but gives no request or location. |
| **0** | Does not address the information need, is about another event, or is too vague to help. | General sympathy, a donation advertisement, or a rescue report from an unrelated event. |

Judge the message text as written. Do not infer facts, current status, or locations from outside sources. If a message mentions multiple events, judge its relevance to the event named in the query. A category match alone is insufficient. A message can be relevant even if its HumAID category differs from `category_hint`.

## Procedure

1. Run `python3 scripts/build_annotation_pool.py` to create `data/annotation/pool.csv` and one file per annotator in `data/annotation/by_annotator/`.
2. Each person independently fills `relevance` with `0`, `1`, or `2` in their own CSV; use `notes` for uncertainty. Leave other columns unchanged. Every candidate receives two independent judgments.
3. Run `python3 scripts/merge_annotations.py`. It writes agreed judgments to `data/annotation/qrels.csv` and disagreements or missing judgments to `data/annotation/adjudication.csv`.
4. For each disagreement, discuss the message against this rubric. Enter the resolved grade in the `resolved_relevance` column of `adjudication.csv`, then rerun the merge with `--adjudicated data/annotation/adjudication.csv`.
5. Only use `qrels.csv` for final metrics when the merge reports zero unresolved rows. Keep the five filled annotation files and adjudication decisions as an audit trail.

The candidate pool is formed from a small event-restricted lexical seed plus the top results of any supplied BM25, TF-IDF, and category-aware run files. The seed is **only for gathering messages to judge**; it is not an evaluated method. Pooling multiple methods reduces the chance that one method determines all judged results. When B and D provide run files, rerun the pool builder with `--run bm25=... --run tfidf=... --run category=...`; existing annotations are preserved for already assigned candidate IDs.

## Run file contract for B and D

Each UTF-8 CSV run file must have `query_id,message_id,rank,score` columns. `query_id` must occur in `evaluation/queries.csv`; `message_id` must occur in `data/processed/corpus.csv`. Ranks start at 1. The pool builder rejects messages from an event other than the query event. A category-aware run should use the query's `category_hint`; document its filtering or boost setting with the retrieval results. For fair `Precision@K` and `nDCG@K`, every result in each evaluated top-K must be judged; the pool builder's `--per-run` must be at least K.

## Files and privacy

The five personal CSV files and `qrels.csv` are under ignored `data/annotation/` because they contain tweet text. Share them with teammates using an agreed private channel. `evaluation/queries.csv` and this rubric are tracked in Git.

## Current AI draft and human review

The 150-candidate seed pool has five **independent AI draft** annotation files in `data/annotation/ai_drafts/`, with two ratings per candidate. The original `by_annotator/` sheets remain separate so any teammate's work is preserved. These are provisional machine judgments, not completed human relevance labels. `data/annotation/AI_REVIEW.csv` shows the two grades side by side for every candidate; `AI_DISAGREEMENTS.csv` is a 21-row convenience view. Review the text against the query and event. Record decisions in the full **`AI_REVIEW.csv`**: fill `reviewed_relevance` with `0`, `1`, or `2` for every disagreement and for any agreement you want to change; add a `review_notes` explanation when useful. A blank `reviewed_relevance` on an agreement accepts the AI pair's common grade.

After review, run `python3 scripts/finalize_ai_review.py`. It refuses to write `qrels.csv` while any disagreement is unresolved and records how many rows received an explicit reviewed grade. If you want to document that **all** rows received human review, enter a grade in `reviewed_relevance` for all 150 rows. Rebuild the candidate pool and repeat review after B/D run files add new candidates.
