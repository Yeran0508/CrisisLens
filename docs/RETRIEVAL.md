# Baseline retrieval (task B)

`scripts/retrieval.py` implements BM25 and TF-IDF cosine similarity with the Python standard library. It builds one index per event, so every search is restricted to the selected event.

## Run files

Generate the corpus first (see [DATA_PIPELINE.md](DATA_PIPELINE.md)), then run from the repository root:

```bash
python3 scripts/retrieval.py
```

This writes `evaluation/runs/bm25.csv`, `evaluation/runs/tfidf.csv` and `evaluation/runs/run_params.json` in under a second. Each run file has `query_id,event_id,method,rank,message_id,score` with up to 100 results per query (`--top-k`). The files contain IDs and scores only, no message text. By default the command overwrites the committed run files used by the fixed Top-10 evaluation; with the current corpus it reproduces them exactly. Use `--output` to write elsewhere. To add them to the annotation pool:

```bash
python3 scripts/build_annotation_pool.py --run bm25=evaluation/runs/bm25.csv --run tfidf=evaluation/runs/tfidf.csv
```

A query returns fewer than `top_k` results when fewer messages share a term with it. In the current runs, Q14 has 36 results; every other query has 100.

## Python interface

```python
from pathlib import Path
from scripts.retrieval import Retriever

retriever = Retriever.from_csv(Path("data/processed/corpus.csv"))
hits = retriever.search("hurricane_harvey_2017", "boat rescue", method="bm25", top_k=10)
```

Each hit has `rank`, `message_id`, `event_id`, `text`, `score` and `method`. An empty query, a query made only of stopwords, or a query with no matches returns `[]`. An unknown event or method raises `ValueError`. `retriever.events` lists the indexed events.

## Method details

Both methods use the same tokenizer. It lowercases the text, removes URLs, keeps alphanumeric tokens, drops a short English stopword list (including `rt` and `via`), and reduces simple plurals (`shelters` → `shelter`, `injuries` → `injury`).

- **BM25:** `k1 = 1.2`, `b = 0.75`, and idf `ln(1 + (N - df + 0.5) / (df + 0.5))`. Change the parameters with `--k1` and `--b`.
- **TF-IDF:** sublinear tf `1 + ln(tf)`, smoothed idf `ln((1 + N) / (1 + df)) + 1`, and cosine similarity between L2-normalized query and message vectors.

`N` and `df` are counted within the event. Only messages with a positive score are returned. Ties are broken by `message_id` so reruns produce the same output.

## Evaluation

`python3 scripts/evaluate_retrieval.py` scores the BM25, TF-IDF and category-boost runs against `evaluation/qrels_top10.csv` and writes `reports/retrieval/metrics.json` and `per_query.csv`. It stops if any Top-10 result is unjudged. Results and the metric definitions are in [the retrieval report](../reports/retrieval/REPORT.md).

## Tests

```bash
python3 -m unittest discover -s tests
```
