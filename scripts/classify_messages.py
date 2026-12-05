"""Train or apply the message classifier from the repository root."""
import argparse
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

DATA = Path("data/processed")
MODEL = Path("models/classification")
REPORT = Path("reports/classification")


def train(rows):
    labels = json.loads((DATA / "labels.json").read_text())
    subsets = dict(tuple(rows.groupby("split")))
    if set(subsets) != {"train", "validation", "test"}:
        raise ValueError("Expected A's train, validation and test splits")
    training, validation, test = (subsets[k] for k in ("train", "validation", "test"))
    if set(training.gold_label) != set(labels) or not rows.gold_label.isin(labels).all():
        raise ValueError("Corpus labels disagree with labels.json")

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    features = vectorizer.fit_transform(training.text)
    valid_features = vectorizer.transform(validation.text)
    trials = []
    best_score = -1
    for weight in (None, "balanced"):
        clf = LogisticRegression(C=4, class_weight=weight, max_iter=500,
                                 solver="lbfgs", tol=1e-5)
        clf.fit(features, training.gold_label)
        score = f1_score(validation.gold_label, clf.predict(valid_features),
                         labels=labels, average="macro")
        trials.append({"class_weight": weight, "validation_macro_f1": score})
        if score > best_score:
            best_score, best = score, clf

    model = Pipeline([("tfidf", vectorizer), ("classifier", best)])
    predicted = model.predict(test.text)
    matrix = pd.DataFrame(confusion_matrix(test.gold_label, predicted, labels=labels),
                          index=labels, columns=labels)
    support = matrix.sum(axis=1)
    per_class = pd.DataFrame({"support": support, "recall": matrix.to_numpy().diagonal() / support})
    REPORT.mkdir(parents=True, exist_ok=True)
    MODEL.mkdir(parents=True, exist_ok=True)
    matrix.to_csv(REPORT / "confusion_matrix.csv", index_label="gold_label")
    per_class.to_csv(REPORT / "per_class_recall.csv", index_label="label")
    metrics = {"split_sizes": rows.split.value_counts().to_dict(), "trials": trials,
               "selected_class_weight": best.class_weight, "vocabulary_size": len(vectorizer.vocabulary_),
               "test_macro_f1": f1_score(test.gold_label, predicted, labels=labels, average="macro")}
    (REPORT / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    joblib.dump(model, MODEL / "model.joblib", compress=3)
    (MODEL / "labels.json").write_text(json.dumps(best.classes_.tolist(), indent=2) + "\n")
    print(json.dumps(metrics, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["train", "predict"])
    args = parser.parse_args()
    rows = pd.read_csv(DATA / "corpus.csv", dtype=str, keep_default_na=False)
    if rows.message_id.duplicated().any() or rows.message_id.eq("").any():
        raise ValueError("Expected a unique nonempty message_id for every row")
    if args.action == "train":
        train(rows)
    else:
        model = joblib.load(MODEL / "model.joblib")
        predictions = pd.DataFrame({"message_id": rows.message_id,
                                    "predicted_category": model.predict(rows.text)})
        predictions.to_csv(DATA / "category_predictions.csv", index=False)
        print(f"Wrote {len(predictions)} predictions")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
