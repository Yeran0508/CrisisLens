# Retrieval comparison (Top-10)

Over 15 queries, **BM25 had the highest Precision@10 (0.893)** and **category-aware BM25 had the highest nDCG@10 (0.677)**. Both BM25 variants ranked better than TF-IDF cosine on nDCG@10. The two BM25 variants differ by 0.02 or less on both metrics, which is not a reliable difference with 15 queries.

| Method | Run file | Precision@10 | nDCG@10 |
| --- | --- | ---: | ---: |
| BM25 | [bm25.csv](../../evaluation/runs/bm25.csv) | **0.893** | 0.667 |
| TF-IDF cosine | [tfidf.csv](../../evaluation/runs/tfidf.csv) | 0.867 | 0.592 |
| Category-aware BM25 (boost ×1.5) | [category_boost.csv](../../evaluation/runs/category_boost.csv) | 0.873 | **0.677** |

## Setup

Each query searches only its own event. Relevance comes from [qrels_top10.csv](../../evaluation/qrels_top10.csv), which judges 318 query–message pairs on a 0/1/2 scale. Before scoring, the script checks that every Top-10 result of every run is judged; all 450 are. Metric choices follow the [handoff contract](../../evaluation/TOP10_HANDOFF.md):

- **Precision@10:** grades 1 and 2 count as relevant; the denominator is always 10 (every run returned 10 results for every query).
- **nDCG@10:** gain `2^rel − 1`, discount `log2(rank + 1)`. The ideal DCG sorts all judged candidates for the query, not only those a given run retrieved.
- Both are macro-averaged over the 15 queries.

The pool only contains results retrieved by these three runs and the seed. A relevant message none of them found is unjudged, so the ideal DCG may be too low and nDCG too high. The bias is shared by all three methods.

## Paired comparison

| Comparison | Metric | Mean difference | Wins / ties / losses | p |
| --- | --- | ---: | :---: | ---: |
| Boost − BM25 | P@10 | −0.020 | 2 / 9 / 4 | 0.53 |
| Boost − BM25 | nDCG@10 | +0.009 | 6 / 2 / 7 | 0.73 |
| BM25 − TF-IDF | nDCG@10 | +0.075 | 10 / 1 / 4 | 0.028 |
| Boost − TF-IDF | nDCG@10 | +0.084 | 10 / 1 / 4 | 0.041 |

p is a two-sided exact paired randomization test over the 15 per-query scores. Only the advantage of the BM25 variants over TF-IDF on nDCG@10 is below 0.05, and with 15 queries even that should be read as a tendency. The P@10 differences between all methods are at most 0.027. The full table is in [metrics.json](metrics.json).

## What the boost changed

The boost multiplies the BM25 score of messages whose predicted category matches the query's `category_hint`. It raised the share of hint-category messages in the Top-10 from 85 to 136 of 150, and replaced 51 of BM25's 150 results. It mainly reorders messages that already contain the query terms, so P@10 barely moved while the order of grade-2 and grade-1 messages did.

- **Helped:** Q10 (Kerala, people trapped need rescue boats) rose from 0.646 to 0.844 nDCG. The boost promoted direct appeals such as `tw_1030740720284364802` ("Need very urgent help 4000 peoples trapped…") over news about boats being sent. Q07 and Q04 gained 0.16 and 0.14 for the same reason.
- **Hurt:** Q02 (missing people after Camp Fire) fell from 0.894 to 0.715. BM25's Top-10 held eight grade-2 results, mostly news reports with missing-person counts. The `missing_or_found_people` boost dropped six of them; four of the seven messages it brought in, mostly individual appeals and missing-list posts, were graded 1.
- **Classifier errors carry through:** in Q04, two boosted messages about general storm damage (`tw_903719652802494464`, `tw_902909433407311872`) were predicted as infrastructure damage but do not mention roads or bridges, and were graded 0. That is why Q04's P@10 dropped from 1.0 to 0.8 while its nDCG rose. In Q09 the boost favored evacuation-order posts over shelter locations, lowering nDCG by 0.11.

Overall, 16 of the 136 boosted-category results in the Top-10 were not relevant, against 3 of the 14 others.

## TF-IDF versus BM25

TF-IDF lost most on Q05 (0.374 vs 0.793) and Q08 (0.252 vs 0.491). Cosine normalization favors very short tweets. In Q08 its top two results are three-word tweets such as "Good advice #HurricaneFlorence", graded 0. In Q05 it ranks short posts about rescue boats above families asking to be rescued, keeping one of BM25's four grade-2 results. P@10 stays close because most short tweets were still judged partly relevant.

## Per-query results

| Query | BM25 P / nDCG | TF-IDF P / nDCG | Boost P / nDCG |
| --- | :---: | :---: | :---: |
| Q01 evacuation orders and shelters | 1.0 / 0.521 | 1.0 / 0.467 | 1.0 / **0.580** |
| Q02 missing people after Camp Fire | 1.0 / **0.894** | 0.9 / 0.795 | 1.0 / 0.715 |
| Q03 death toll and injuries | 0.6 / 0.422 | 0.7 / **0.445** | 0.6 / 0.356 |
| Q04 flooded roads and damaged bridges | 1.0 / 0.802 | 1.0 / 0.889 | 0.8 / **0.946** |
| Q05 stranded families need boat rescue | 0.9 / **0.793** | 0.8 / 0.374 | 0.9 / 0.744 |
| Q06 donate supplies and relief funds | 0.7 / **0.678** | 0.7 / 0.592 | 0.7 / **0.678** |
| Q07 power outage and electricity restoration | 0.8 / 0.484 | 0.8 / 0.474 | 0.9 / **0.646** |
| Q08 evacuation warning and safety advice | 0.8 / **0.491** | 0.6 / 0.252 | 0.7 / 0.443 |
| Q09 evacuation shelter locations | 1.0 / 0.535 | 1.0 / **0.592** | 0.9 / 0.425 |
| Q10 people trapped need rescue boats | 0.9 / 0.646 | 1.0 / 0.559 | 1.0 / **0.844** |
| Q11 clean water and food needed | 1.0 / 0.721 | 1.0 / 0.614 | 1.0 / **0.751** |
| Q12 collapsed buildings and structural damage | 1.0 / 0.515 | 1.0 / 0.477 | 1.0 / **0.521** |
| Q13 evacuation centres for residents | 0.9 / **0.934** | 0.7 / 0.750 | 0.9 / 0.931 |
| Q14 aftershock warnings and safety advice | 0.8 / 0.685 | 0.8 / **0.714** | 0.7 / 0.682 |
| Q15 flood relief donations and volunteers | 1.0 / 0.887 | 1.0 / 0.887 | 1.0 / 0.887 |

Q13 and Q14 have no grade-2 judgments, so their nDCG is computed from grade-1 gains only. [per_query.csv](per_query.csv) also lists the number of grade 2, 1 and 0 results per run.

## Reproduce

```bash
python3 scripts/evaluate_retrieval.py
python3 -m unittest tests.test_evaluate_retrieval tests.test_evaluation_handoff
```

The script uses only the standard library and reads the committed run and qrels files, so the corpus is not needed. It writes `metrics.json` and `per_query.csv` in this folder.
