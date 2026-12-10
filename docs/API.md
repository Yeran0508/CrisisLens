# CrisisLens JSON API

## Run locally

Use Python 3.12. The API has been tested with Python 3.12.16. Run `python --version` to confirm that your terminal is using Python 3.12 before installing dependencies. Run the following commands from the repository root. They use PowerShell and `python`; on macOS/Linux use `python3`, or `.venv/bin/python` inside a virtual environment.

```powershell
python -m pip install -r api/requirements.txt
```

If `data/processed/corpus.csv` is missing, download and prepare the corpus. The `--reports` option writes regenerated statistics under the local `data/` directory. [Data pipeline](DATA_PIPELINE.md)

```powershell
python scripts/download_humaid_events.py
python scripts/prepare_data.py --reports data/reports
```

Start the API.

```powershell
python -m uvicorn api.main:app --reload
```

At startup, the service builds a search index for each event and loads `data/processed/category_predictions.csv` and `models/classification/labels.json`. It joins predictions to the corpus by `message_id`. If any corpus message lacks a prediction, startup fails with a data version error. [Baseline retrieval](RETRIEVAL.md) · [Classification](CLASSIFICATION.md)

Try requests in [Swagger UI](http://127.0.0.1:8000/docs).

## Endpoints

| Endpoint          | Response                                                          |
| ----------------- | ----------------------------------------------------------------- |
| `GET /events`     | List of events with `event_id` and `name`                         |
| `GET /categories` | List of predicted category IDs                                    |
| `GET /search`     | Ranked messages with their text, predicted categories, and scores |

### Search parameters

| Parameter  | Behavior                                                                                                                                 |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| `event`    | Required. Use an `event_id` from `/events`.                                                                                              |
| `query`    | Required. Search terms, such as `death toll and injuries`.                                                                               |
| `method`   | `bm25` (default) or `tfidf` (TF-IDF cosine similarity).                                                                                  |
| `category` | Optional. Use a category ID from `/categories`. Omitting it returns the original retrieval order.                                        |
| `mode`     | `filter` (default) keeps messages in the selected category. `boost` increases their ranking scores. Applies when `category` is supplied. |
| `top_k`    | Maximum number of results. Positive integer, defaults to `10`.                                                                           |

Blank queries, queries with no matches, and filters that remove every match return `200` with an empty `results` array. Unknown event or category IDs return `404`. Missing required parameters or invalid values for `method`, `mode`, or `top_k` return `422`.

## Request and response examples

Use the same query to compare the two baseline methods, filtering, and boosting.

```http
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&method=bm25
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&method=tfidf
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&category=injured_or_dead_people&mode=filter
GET /search?event=california_wildfires_2018&query=death%20toll%20and%20injuries&category=injured_or_dead_people&mode=boost&top_k=1
```

In the final request, boosting moves message `tw_1070377277630922752` from third to first place. The example substitutes placeholder text for the original message.

```json
{
  "event": "california_wildfires_2018",
  "query": "death toll and injuries",
  "method": "bm25",
  "category": "injured_or_dead_people",
  "mode": "boost",
  "boost_factor": 1.5,
  "results": [
    {
      "message_id": "tw_1070377277630922752",
      "text": "Message text from the corpus",
      "predicted_category": "injured_or_dead_people",
      "score": 7.295703425891424,
      "original_rank": 3,
      "ranking_score": 10.943555138837135,
      "rank": 1
    }
  ]
}
```

### Ranking rules

`score` and `original_rank` preserve the baseline retrieval score and position. Filtering and boosting apply to all keyword matches in the event before the API returns up to `top_k` results.

- Baseline search and filtering preserve the retrieval order. `ranking_score` equals `score`.
- Boosting multiplies the score by `1.5` for messages in the selected category. The API sorts by descending `ranking_score` and uses `original_rank` to break ties.
- `rank` is the final position, starting at `1`. `boost_factor` is `1.5` when boosting is active and `null` otherwise.

## Browser integration

Populate the event and category selectors from `/events` and `/categories`. The API accepts cross-origin `GET` requests. Render each result in response order using its `rank`, `text`, and `predicted_category`.

```javascript
const params = new URLSearchParams({
  event: "california_wildfires_2018",
  query: "death toll and injuries",
  method: "bm25",
  category: "injured_or_dead_people",
  mode: "boost",
  top_k: "10",
});
const response = await fetch(`http://127.0.0.1:8000/search?${params}`);
const data = await response.json();
if (!response.ok) throw new Error(JSON.stringify(data.detail));
const { results } = data;
```

## Evaluation exports

With the API running, export retrieval runs from a second terminal. The exporter calls `/search` for each row in `evaluation/queries.csv` and uses `category_hint` for category-aware runs. The CSV follows the baseline run format, with `rank` and `score` taken from the API's final `rank` and `ranking_score`. A JSON file alongside each CSV records the method, mode, Top-K, and boost factor.

```powershell
python -m scripts.export_api_run --method bm25 --top-k 100 --output data/api_runs/bm25.csv
python -m scripts.export_api_run --method tfidf --top-k 100 --output data/api_runs/tfidf.csv
python -m scripts.export_api_run --method bm25 --mode boost --top-k 10 --output data/api_runs/category.csv
python scripts/build_annotation_pool.py --run bm25=data/api_runs/bm25.csv --run tfidf=data/api_runs/tfidf.csv --run category=data/api_runs/category.csv
```

Use `--mode filter` to export strictly filtered results. Use the expanded, reviewed relevance judgments to calculate final Precision@K and nDCG@K.

## Verification

On the current corpus, each baseline export produced 1,436 results. The message IDs, order, and scores rounded to six decimal places matched the corresponding files in `evaluation/runs/`. The annotation pool builder accepted the boost export for all 15 queries.

HTTP integration checks covered filtering and boosting for both retrieval methods across all 15 queries, preservation of baseline scores and ranks, empty results, `404` and `422` responses, and cross-origin requests. Run the data pipeline and retrieval unit tests with `python -m unittest discover -s tests`.
