# Retrieval evaluation handoff (Top-10)

This fixed comparison uses all 15 queries in [queries.csv](queries.csv), restricted to each query's `event_id`:

| Method | Run file | Setting |
| --- | --- | --- |
| BM25 | [runs/bm25.csv](runs/bm25.csv) | Baseline, use ranks 1–10 |
| TF-IDF cosine | [runs/tfidf.csv](runs/tfidf.csv) | Baseline, use ranks 1–10 |
| Category-aware BM25 | [runs/category_boost.csv](runs/category_boost.csv) | D's `boost` mode; `category_hint` from each query; factor 1.5; Top-10 |

With the API running, the category run was exported using `python -m scripts.export_api_run --method bm25 --mode boost --top-k 10 --output evaluation/runs/category_boost.csv`. Its parameters are saved in [runs/category_boost.json](runs/category_boost.json).

## Relevance labels

[qrels_top10.csv](qrels_top10.csv) has `query_id,message_id,relevance`, where relevance is 0 (not relevant), 1 (partly relevant), or 2 (directly relevant), following [the annotation rubric](ANNOTATION_GUIDELINES.md). It covers **318 distinct query–message pairs**: the initial 150-candidate seed plus 168 candidates added from the three ranked runs. Every result in each method's Top-10 for all 15 queries has a label. Full message text and the expanded candidate review sheet remain in the local ignored `data/annotation/` directory.

The earlier [qrels_seed_provisional.csv](qrels_seed_provisional.csv) covers only the 150-candidate seed and must not be used for the final three-method comparison.

## Metric contract for B

Compute macro-averaged Precision@10 and nDCG@10 over the 15 queries. For Precision@10, treat relevance grades 1 and 2 as relevant. For nDCG@10, use gain `2^relevance - 1`, discount `log2(rank + 1)`, and ideal DCG from all judged candidates for that query. A run with fewer than ten results should still use 10 as the Precision@10 denominator. State these choices in the results report.

Before calculating metrics, verify every Top-10 `(query_id, message_id)` in each run occurs in `qrels_top10.csv`; do not silently count missing labels as 0. The three run files and qrels are fixed inputs so B's metrics can be reproduced. If the team changes K or evaluates category filtering instead of boosting, expand the pool and qrels for those new result lists first.
