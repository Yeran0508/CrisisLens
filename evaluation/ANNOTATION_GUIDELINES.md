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

## Initial seed pool decisions

The initial 150-candidate lexical seed pool has [provisional qrels](qrels_seed_provisional.csv). Five independent AI annotators provided two grades per candidate. The user reviewed three specific disagreements; an assistant AI adjudicated the other 18; 129 AI agreements were accepted without an explicit human grade. Local `data/annotation/review_decisions.csv` records each decision's source and rationale, and `review_summary.json` gives the counts. The temporary AI-named draft files were deleted at the user's request. Do not describe this set as fully human-reviewed.

When B and D supply actual ranked runs, rebuild the pool with their run CSVs and judge every **new** top-K candidate. Preserve the existing seed judgments by message ID, and merge the new judgments before using Precision@K or nDCG@K as final results. If a human reviews more of the seed judgments, update the local decision record and qrels accordingly.
