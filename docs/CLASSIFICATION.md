# Message classification (task C)

Run from the repository root with Python 3.12 (the committed model was trained with 3.12.3). The data pipeline also requires curl. Install the classification dependencies in your Python environment.

```bash
python3 -m pip install -r requirements-classification.txt
python3 scripts/download_humaid_events.py
python3 scripts/prepare_data.py
python3 scripts/classify_messages.py train
python3 scripts/classify_messages.py predict
```

A's corpus preserves the HumAID event-wise partitions (53,527 training, 7,792 validation, 15,159 test messages). The only model input is cleaned message text. The TF-IDF vectorizer lowercases words, uses unigrams and bigrams, requires at least two training documents per term, applies sublinear term frequency and smoothed IDF, and L2-normalizes each row. Both vocabulary and IDF are fitted on training text only.

Multinomial logistic regression uses L2 regularization, C=4, L-BFGS, tolerance 1e-5 and up to 500 iterations. Unweighted and balanced class weights are fitted on training rows. Validation macro-F1 selects the model, with the unweighted model winning ties. The selected training-only model is evaluated on the held-out test set. See [the classification report](../reports/classification/REPORT.md) for results and examples.

`train` overwrites the committed model and reports. Retraining selects the same balanced model, but floating-point differences between platforms can shift the scores slightly; one macOS run with the pinned packages gave test macro-F1 0.7247 instead of 0.7255. `predict` with the committed model reproduces the committed predictions exactly.

## Files for D

- `data/processed/category_predictions.csv` contains one row per searchable message, with columns `message_id,predicted_category`. Preserve IDs as strings. The CSV covers all three partitions because historical search indexes the full corpus.
- `models/classification/labels.json` lists the ten real category strings in classifier output order. Use these for the API's categories and selector.
- `models/classification/model.joblib` contains the fitted vectorizer and classifier. The predict command reloads it and rebuilds the CSV without retraining.

`api/main.py` loads the CSV once at service startup, equivalent to:

```python
import csv

with open("data/processed/category_predictions.csv", encoding="utf-8", newline="") as f:
    predictions = {row["message_id"]: row["predicted_category"] for row in csv.DictReader(f)}

def predict_category(message_id: str) -> str:
    return predictions[message_id]
```

Use the same A corpus for B and D. Treat an unknown message ID as a data version mismatch. Filter or boost by the predicted category. Full-corpus predictions include in-sample training predictions, so use the held-out report for classification performance.

## Demo for E

Search for an event and keyword using B's baseline, then show the predicted category alongside each hit. Select one of those categories and enable D's filter; every remaining result should carry that prediction. The same message ID has the same predicted category under either baseline.
