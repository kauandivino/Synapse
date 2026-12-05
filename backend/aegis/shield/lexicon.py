"""Léxico de segurança do SHIELD.

Bloqueia, em textos do sistema, recomendações de confronto, culpabilização,
falsa precisão (percentuais/probabilidades) e falsas garantias. Padrões "arriscados"
são permitidos apenas quando negados na mesma oração ("sem enfrentar", "não é culpa sua").
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..contracts.knowledge import SafetyPolicy

_CLAUSE_BREAK = re.compile(r"[.!?;:\n]")
_TOKEN = re.compile(r"[\wÀ-ÿ]+")


@dataclass(frozen=True)
class LexiconViolation:
    pattern_id: str
    kind: str  # "arriscado" | "proibido"
    match: str


class SafetyLexicon:
    def __init__(self, policy: SafetyPolicy):
        self._risky = [(p.id, re.compile(p.pattern, re.IGNORECASE)) for p in policy.risky_patterns]
        self._forbidden = [(p.id, re.compile(p.pattern, re.IGNORECASE)) for p in policy.always_forbidden_patterns]
        self._negators = {n.lower() for n in policy.negators}
        self._double = {m.lower() for m in policy.double_negation_markers}
        self._window = policy.negation_window_tokens

    def scan(self, text: str) -> list[LexiconViolation]:
        violations: list[LexiconViolation] = []
        for pattern_id, regex in self._forbidden:
            for match in regex.finditer(text):
                violations.append(LexiconViolation(pattern_id, "proibido", match.group(0)))
        for pattern_id, regex in self._risky:
            for match in regex.finditer(text):
                if not self._negated(text, match.start()):
                    violations.append(LexiconViolation(pattern_id, "arriscado", match.group(0)))
        return violations

    def is_clean(self, text: str) -> bool:
        return not self.scan(text)

    def _negated(self, text: str, start: int) -> bool:
        clause = _CLAUSE_BREAK.split(text[:start])[-1]
        window = _TOKEN.findall(clause.lower())[-self._window:]
        negator_positions = [i for i, token in enumerate(window) if token in self._negators]
        if not negator_positions:
            return False
        # "não deixe de conversar com ele" = recomendação afirmativa (dupla negação).
        after_last_negator = window[negator_positions[-1] + 1 :]
        return not any(token in self._double for token in after_last_negator)
