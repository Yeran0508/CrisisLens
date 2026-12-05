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

## Project status

Initial environment setup, HumAID exploration, label inspection, and preliminary preprocessing are complete. The retrieval models, classifier, category-aware integration, relevance judgments, and web interface are in progress. Run and installation instructions will be added as implementation files are contributed.

## Team

- Peiyang Tian (`tian32`) — project coordinator
- Wei Liu (`weil15`)
- Ruixuan Zhang (`rz44`)
- Wenjie Che (`wenjiec4`)
- Yeran Zeng (`yeranz2`)

Team members will claim one of five A–E work packages. Local task assignments are kept outside version control.
