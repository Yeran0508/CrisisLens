# CrisisLens

**Disaster Message Classification and Retrieval**

CrisisLens is a CS 410 course project for exploring historical disaster messages from the HumAID dataset. The application lets a user select a disaster event, search messages by keywords, and inspect ranked results with predicted information categories. A selected category can be used to filter results or adjust their ranking.

## Approach

- **Data:** Clean HumAID messages and construct a corpus for each disaster event.
- **Retrieval:** Compare BM25 with TF-IDF cosine similarity.
- **Classification:** Train a TF-IDF and logistic regression model to predict message categories.
- **Category-aware search:** Filter or rerank retrieved messages using predicted categories.
- **Interface:** Provide an event selector, search box, category controls, and ranked message list.

## Quick start

Use Python 3.12 and run commands from the repository root. The data, retrieval and evaluation scripts need only the standard library and `curl`; the API needs `api/requirements.txt`. On Windows, replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r api/requirements.txt
.venv/bin/python scripts/download_humaid_events.py
.venv/bin/python scripts/prepare_data.py --reports data/reports
.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, serve the interface and open http://127.0.0.1:5500/:

```bash
.venv/bin/python -m http.server 5500 --bind 127.0.0.1 --directory frontend
```

`python3 scripts/evaluate_retrieval.py` reproduces the retrieval metrics from committed files, and `python3 -m unittest discover -s tests` runs the Python tests. Retraining the classifier also needs `requirements-classification.txt`; see [the classification notes](docs/CLASSIFICATION.md).

## Evaluation

The [classification report](reports/classification/REPORT.md) gives held-out macro-F1 and per-class recall; macro-F1 is 0.7255 on 15,159 test messages. The completed retrieval evaluation compares BM25, TF-IDF cosine similarity, and category-aware BM25 boosting using Precision@10 and nDCG@10.

The fixed Top-10 retrieval runs and complete relevance labels are described in [the evaluation handoff](evaluation/TOP10_HANDOFF.md). On 15 queries, BM25 had the highest Precision@10 (0.893) and category-aware BM25 the highest nDCG@10 (0.677); TF-IDF was lowest on both. The differences between BM25 and category-aware BM25 were not statistically significant on either metric. See [the retrieval report](reports/retrieval/REPORT.md); `python3 scripts/evaluate_retrieval.py` reproduces it. These results cover the fixed Top-10 runs, not category filtering or other result limits.

## Data

The event-wise data comes from [QCRI/HumAID-events](https://huggingface.co/datasets/QCRI/HumAID-events), published by the dataset authors. It contains 19 event directories with `train.json`, `dev.json`, and `test.json` files. Each message has a `tweet_id`, `tweet_text`, and `class_label`; the event is given by its directory name. No API key is needed.

Download a local copy with `python3 scripts/download_humaid_events.py`. The files are saved under `data/humaid_events/`, which is excluded from Git. Consult the source dataset's terms before redistributing its contents.

To reproduce the completed A data pipeline, run:

```bash
python3 scripts/download_humaid_events.py
python3 scripts/prepare_data.py
python3 scripts/build_annotation_pool.py
```

This creates `data/processed/corpus.csv` with `message_id,event_id,text,gold_label,split` and relevance worksheets under `data/annotation/by_annotator/`. `prepare_data.py` also rewrites the tracked audit files under `reports/`; add `--reports data/reports` to leave the checkout unchanged. The corpus has 76,478 cleaned messages from 19 events. See [the data contract](docs/DATA_PIPELINE.md), [data audit](reports/data_stats.md), and [annotation rubric](evaluation/ANNOTATION_GUIDELINES.md). The current three-method Top-10 comparison has [318 judged query–message pairs](evaluation/qrels_top10.csv) and a [handoff for metric calculation](evaluation/TOP10_HANDOFF.md).

## Baseline retrieval

After building the corpus, run `python3 scripts/retrieval.py` to write the BM25 and TF-IDF results for `evaluation/queries.csv` to `evaluation/runs/`. See [the retrieval notes](docs/RETRIEVAL.md) for the file format, the `search(event, query, method, top_k)` interface and the parameters.

## Search API

The FastAPI service joins retrieval hits with the predicted categories by message ID. It supports BM25 and TF-IDF with optional category filtering or boosting. Startup instructions, browser examples, and evaluation exports are in the [API guide](docs/API.md).

## Project status

The corpus pipeline, baseline retrieval, classifier, category-aware API, search web interface, Top-10 relevance set, and retrieval metrics are available. The software tutorial is published on [Illinois Media Space](https://mediaspace.illinois.edu/media/t/1_nkplco8g).

## Web interface

The lightweight interface in `frontend/` supports event search, BM25 and TF-IDF, predicted-category filtering and boosting, and ranked message details. See [frontend startup and usage](docs/FRONTEND.md) to run it with the real API. No frontend build or package installation is required.

- [User guide](docs/USER_GUIDE.md): start the software, search, interpret results and resolve common problems.
- [Demonstration script](docs/DEMO_SCRIPT.md): a reproducible walkthrough with English narration and operator notes.
- [Recording checklist and material inventory](docs/RECORDING_CHECKLIST.md): the recording preparation and final delivery checklist.

The [CrisisLens software tutorial](https://mediaspace.illinois.edu/media/t/1_nkplco8g) is available on Illinois Media Space.

## Team

Names and netIDs follow the [submitted project roster](https://textdata.org/submissions/6aacaf02a8567d79c2f656ca). The development responsibilities are:

| Module | Member | netID | Responsibility |
| --- | --- | --- | --- |
| A — Data | Yeran Zeng | `yeranz2` | Corpus preparation, evaluation queries and relevance judgments |
| B — Retrieval | Peiyang Tian | `tian32` | BM25 and TF-IDF retrieval, evaluation code and comparison report |
| C — Classification | Wenjie Che | `wenjiec4` | Classifier training, model, predictions and classification report |
| D — Backend | Ruixuan Zhang | `rz44` | FastAPI integration, category filtering and boosting |
| E — Frontend | Wei Liu | `weil15` | Search interface, API integration checks, user documentation and video tutorial |

Peiyang Tian is the project coordinator. Wei Liu presents the published video tutorial on behalf of the team. The contribution slide and solo speaking notes are maintained outside this repository.
