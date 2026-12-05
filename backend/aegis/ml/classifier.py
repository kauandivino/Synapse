"""Classificador linear (regressão logística) carregado de um artefato JSON."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Any

from .features import TfidfFeaturizer

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


class LinearTextClassifier:
    """kind: 'multinomial' (softmax sobre classes), 'binary' (sigmoide da classe positiva) ou
    'ovr' (um-contra-todos: sigmoide independente por classe, para sinais que coexistem)."""

    def __init__(self, artifact: dict[str, Any]):
        self.name: str = artifact["name"]
        self.kind: str = artifact["kind"]
        self.classes: list[str] = artifact["classes"]
        self.thresholds: dict[str, float] = artifact.get("thresholds", {})
        self.metrics: dict[str, Any] = artifact.get("metrics", {})
        self.meta: dict[str, Any] = {k: artifact.get(k) for k in ("version", "trained_at", "data", "model_card")}
        self.featurizer = TfidfFeaturizer(
            vocabulary=artifact["vocabulary"],
            idf=artifact["idf"],
            analyzer=artifact["analyzer"],
            ngram_range=artifact["ngram_range"],
            sublinear_tf=artifact["sublinear_tf"],
            preprocessor=artifact["preprocessor"],
        )
        self.coef: dict[str, dict[int, float]] = {
            cls: {int(i): float(w) for i, w in weights.items()} for cls, weights in artifact["coef"].items()
        }
        self.intercept: dict[str, float] = {cls: float(b) for cls, b in artifact["intercept"].items()}

    def _score(self, cls: str, x: dict[int, float]) -> float:
        weights = self.coef[cls]
        return self.intercept[cls] + sum(weights.get(i, 0.0) * v for i, v in x.items())

    def predict_proba(self, text: str) -> dict[str, float]:
        x = self.featurizer.transform(text)
        if self.kind == "ovr":
            return {cls: _sigmoid(self._score(cls, x)) for cls in self.classes}
        if self.kind == "binary":
            positive = self.classes[1]
            p = _sigmoid(self._score(positive, x))
            return {self.classes[0]: 1.0 - p, positive: p}
        scores = {cls: self._score(cls, x) for cls in self.classes}
        top = max(scores.values())
        exps = {cls: math.exp(s - top) for cls, s in scores.items()}
        total = sum(exps.values())
        return {cls: e / total for cls, e in exps.items()}


@lru_cache(maxsize=8)
def load_classifier(name: str) -> LinearTextClassifier | None:
    path = ARTIFACTS / f"{name}.json"
    if not path.is_file():
        return None
    return LinearTextClassifier(json.loads(path.read_text(encoding="utf-8")))
