"""Extrator local de fatos (modelo próprio): roda no servidor, sem enviar texto a terceiros.

Pipeline por oração: detector de conceito (softmax sobre conceitos + 'nenhum') →
polaridade (classificador com escopo de negação). A evidência é a própria oração,
portanto sempre literal.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .classifier import LinearTextClassifier, load_classifier
from .features import NEGATORS, split_clauses
from ..textutil import normalize

NONE_CLASS = "nenhum"


@dataclass(frozen=True)
class LocalCandidate:
    concept_id: str
    status: str  # confirmed | denied | ambiguous
    evidence: str
    confidence: float


class LocalFactModel:
    def __init__(self, concept_clf: LinearTextClassifier, polarity_clf: LinearTextClassifier | None):
        self.concept_clf = concept_clf
        self.polarity_clf = polarity_clf

    @property
    def version(self) -> str:
        return str(self.concept_clf.meta.get("version") or self.concept_clf.name)

    def polarity(self, clause: str) -> str:
        if self.polarity_clf is not None:
            probs = self.polarity_clf.predict_proba(clause)
            return "denied" if probs.get("denied", 0.0) >= self.polarity_clf.thresholds.get("denied", 0.5) else "confirmed"
        return "denied" if any(tok in NEGATORS for tok in normalize(clause).split()) else "confirmed"

    def concept_score(self, text: str, concept_id: str) -> tuple[float, str, str]:
        """Maior probabilidade do conceito entre as orações, com a oração e sua polaridade.

        Usado quando o texto responde a uma pergunta conhecida: o conceito da pergunta não
        precisa ser o mais provável, basta passar do piso de resposta."""
        best_p, best_clause = 0.0, ""
        for clause in split_clauses(text):
            p = self.concept_clf.predict_proba(clause).get(concept_id, 0.0)
            if p > best_p:
                best_p, best_clause = p, clause
        return best_p, best_clause, self.polarity(best_clause) if best_clause else "confirmed"

    def extract(self, text: str, allowed: Iterable[str], *, min_confidence: float | None = None) -> list[LocalCandidate]:
        allowed_set = set(allowed)
        best: dict[str, LocalCandidate] = {}
        for clause in split_clauses(text):
            probs = self.concept_clf.predict_proba(clause)
            ranked = sorted(probs.items(), key=lambda item: -item[1])
            concept, confidence = ranked[0]
            if concept == NONE_CLASS or concept not in allowed_set:
                continue
            threshold = min_confidence if min_confidence is not None else self.concept_clf.thresholds.get(concept, 0.5)
            if confidence < threshold:
                continue
            status = self.polarity(clause)
            previous = best.get(concept)
            if previous is not None:
                merged = previous.status if previous.status == status else "ambiguous"
                keep = previous if previous.confidence >= confidence else LocalCandidate(concept, status, clause, confidence)
                best[concept] = LocalCandidate(concept, merged, keep.evidence, max(previous.confidence, confidence))
            else:
                best[concept] = LocalCandidate(concept, status, clause, confidence)
        return sorted(best.values(), key=lambda c: -c.confidence)


def load_fact_model() -> LocalFactModel | None:
    concept = load_classifier("fatos_conceito")
    if concept is None:
        return None
    return LocalFactModel(concept, load_classifier("fatos_polaridade"))
