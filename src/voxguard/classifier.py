"""Layer 2: TF-IDF + Logistic Regression. Advisory only; it can add findings, never remove them."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.pipeline import Pipeline, make_pipeline, make_union

from .pii import mask
from .preprocessing import normalise

ROOT = Path(__file__).resolve().parents[2]
TRAIN = ROOT / "data" / "training_data.csv"
EVAL = ROOT / "data" / "evaluation_data.csv"


@dataclass(frozen=True)
class Prediction:
    label: str
    confidence: float


def _load(path: Path) -> tuple[list[str], list[str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    return [r["text"] for r in rows], [r["label"] for r in rows]


def _prepare(text: str) -> str:
    return mask(normalise(text))


class SafetyClassifier:
    def __init__(self, train_path: Path = TRAIN) -> None:
        texts, labels = _load(train_path)
        # Training takes well under a second, so the model is rebuilt at start-up:
        # no pickle files to trust and no version skew between training and serving.
        self.model: Pipeline = make_pipeline(
            make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                       TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
            LogisticRegression(C=5.0, max_iter=2000, class_weight="balanced"))
        self.model.fit([_prepare(t) for t in texts], labels)

    def predict_many(self, texts: list[str]) -> list[Prediction]:
        if not texts:
            return []
        probabilities = self.model.predict_proba([_prepare(t) for t in texts])
        return [Prediction(str(self.model.classes_[row.argmax()]), float(row.max())) for row in probabilities]

    def evaluate(self, path: Path = EVAL) -> dict:
        texts, labels = _load(path)
        predicted = [p.label for p in self.predict_many(texts)]
        classes = [str(c) for c in self.model.classes_]
        unsafe = [i for i, label in enumerate(labels) if label != "SAFE"]
        return {
            "samples": len(texts),
            "accuracy": accuracy_score(labels, predicted),
            "unsafe_recall": sum(predicted[i] != "SAFE" for i in unsafe) / len(unsafe),
            "report": classification_report(labels, predicted, output_dict=True, zero_division=0),
            "classes": classes,
            "confusion_matrix": confusion_matrix(labels, predicted, labels=classes).tolist(),
        }
