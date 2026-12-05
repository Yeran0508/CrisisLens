# CrisisLens

**Disaster Message Classification and Retrieval**

CrisisLens is a CS 410 course project for exploring historical disaster messages from the HumAID dataset. The planned application lets a user select a disaster event, search messages by keywords, and inspect ranked results with predicted information categories. A selected category can be used to filter results or adjust their ranking.

## Planned approach

- **Data:** Clean HumAID messages and construct a corpus for each disaster event.
- **Retrieval:** Compare BM25 with TF-IDF cosine similarity.
- **Classification:** Train a TF-IDF and logistic regression model to predict message categories.
- **Category-aware search:** Filter or rerank retrieved messages using predicted categories.
- **Interface:** Provide an event selector, search box, category controls, and ranked message list.

## Evaluation

The classifier will be evaluated on held-out labeled messages using macro-F1 and per-class recall. Retrieval will be evaluated using a small query set with human relevance judgments, comparing BM25, TF-IDF cosine similarity, and category-aware ranking using Precision@K and nDCG@K.

## Data

The event-wise data comes from [QCRI/HumAID-events](https://huggingface.co/datasets/QCRI/HumAID-events), published by the dataset authors. It contains 19 event directories with `train.json`, `dev.json`, and `test.json` files. Each message has a `tweet_id`, `tweet_text`, and `class_label`; the event is given by its directory name. No API key is needed.

Download a local copy with `python3 scripts/download_humaid_events.py`. The files are saved under `data/humaid_events/`, which is excluded from Git. Consult the source dataset's terms before redistributing its contents.

To reproduce the completed A data pipeline, run:

```bash
python3 scripts/download_humaid_events.py
python3 scripts/prepare_data.py
python3 scripts/build_annotation_pool.py
```

This creates `data/processed/corpus.csv` with `message_id,event_id,text,gold_label,split` and two-person relevance sheets under `data/annotation/by_annotator/`. The corpus has 76,478 cleaned messages from 19 events. See [the data contract](docs/DATA_PIPELINE.md), [data audit](reports/data_stats.md), and [annotation rubric](evaluation/ANNOTATION_GUIDELINES.md). [Provisional qrels for the initial lexical seed pool](evaluation/qrels_seed_provisional.csv) are available for integration checks. They cover 150 candidates: 3 user-reviewed grades, 18 assistant-AI adjudications, and 129 accepted agreements between two independent AI annotators. They are **not a fully human-reviewed retrieval gold standard**. Add B/D run candidates and judge them before reporting final retrieval metrics.

## Project status

The event-aware corpus preparation and retrieval annotation materials are complete. The retrieval models, classifier, category-aware integration, human relevance judgments, and web interface are in progress. Run and installation instructions for those components will be added as they are contributed.

## Team

- Peiyang Tian (`tian32`) — project coordinator
- Wei Liu (`weil15`)
- Ruixuan Zhang (`rz44`)
- Wenjie Che (`wenjiec4`)
- Yeran Zeng (`yeranz2`)

Team members will claim one of five A–E work packages. Local task assignments are kept outside version control.
