"""
Trains TF-IDF + Multinomial Naive Bayes classifiers for:
  1) ticket category (6 classes)
  2) ticket priority (4 classes)

Run: python -m app.ml.train_model
Outputs (in app/ml/model/):
  - category_model.joblib
  - priority_model.joblib
  - metrics.json  (accuracy + classification report for both models)
"""
import json
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "tickets_dataset.csv"
MODEL_DIR = BASE_DIR / "model"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


def build_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words="english")),
        ("clf", MultinomialNB(alpha=0.3)),
    ])


def train():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATA_PATH}. Run `python -m app.ml.generate_dataset` first."
        )

    df = pd.read_csv(DATA_PATH)
    df["text"] = df["subject"].fillna("") + " " + df["description"].fillna("")

    metrics = {}

    # ---- Category model ----
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["category"], test_size=0.2, random_state=42, stratify=df["category"]
    )
    cat_pipeline = build_pipeline()
    cat_pipeline.fit(X_train, y_train)
    y_pred = cat_pipeline.predict(X_test)
    cat_acc = accuracy_score(y_test, y_pred)
    metrics["category_model"] = {
        "accuracy": round(cat_acc, 4),
        "classification_report": classification_report(y_test, y_pred, output_dict=True),
        "test_size": len(y_test),
        "train_size": len(y_train),
    }
    joblib.dump(cat_pipeline, MODEL_DIR / "category_model.joblib")

    # ---- Priority model ----
    X_train2, X_test2, y_train2, y_test2 = train_test_split(
        df["text"], df["priority"], test_size=0.2, random_state=42, stratify=df["priority"]
    )
    pri_pipeline = build_pipeline()
    pri_pipeline.fit(X_train2, y_train2)
    y_pred2 = pri_pipeline.predict(X_test2)
    pri_acc = accuracy_score(y_test2, y_pred2)
    metrics["priority_model"] = {
        "accuracy": round(pri_acc, 4),
        "classification_report": classification_report(y_test2, y_pred2, output_dict=True),
        "test_size": len(y_test2),
        "train_size": len(y_train2),
    }
    joblib.dump(pri_pipeline, MODEL_DIR / "priority_model.joblib")

    with open(MODEL_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Category model accuracy: {cat_acc:.2%}")
    print(f"Priority model accuracy: {pri_acc:.2%}")
    print(f"Models saved to {MODEL_DIR}")
    print(f"Full metrics saved to {MODEL_DIR / 'metrics.json'}")


if __name__ == "__main__":
    train()
