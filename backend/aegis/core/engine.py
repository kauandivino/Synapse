"""AEGIS CORE — inferência neuro-simbólica com intervalo de nível e suficiência.

O modelo neural (PRISM) só propõe candidatos; aqui entram apenas fatos explícitos
(resposta direta, texto confirmado pela usuária ou correção). A decisão é
determinística, versionada e rastreável até regra, conceito e fonte.

Semântica do resultado:

* ``lower``: maior nível de regra que é certamente verdadeira (mínimo garantido);
* ``upper``: maior nível de regra ainda possível com as lacunas atuais;
* ``sufficiency``: ``adequada`` quando lower == upper (nenhuma resposta faltante
  mudaria o nível), ``parcial`` quando já há nível ≥ 2 mas poderia subir,
  ``insuficiente`` quando nada foi confirmado e ainda há fatores possíveis —
  nesse caso o nível é ``None`` (não se atribui nível 1 artificialmente).

Contexto (PANORAMA): átomos de contexto usados em regras têm dois valores na decisão —
verdadeiros só quando ela informou; não informado conta como falso ("a regra espera o
contexto"). Assim a triagem rápida não ganha incerteza artificial (ninguém pergunta a idade
na triagem), e informar contexto só pode manter ou elevar o mínimo, porque os átomos aparecem
apenas de forma positiva e sempre junto de fatores de risco (P9 e P10, provados com Z3).
A avaliação de Kleene completa continua sendo feita para mostrar quais regras aguardam contexto.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from ..contracts.assessment import (
    Assessment,
    Counterfactual,
    EffectiveFactView,
    RuleTrace,
)
from ..contracts.common import FactStatus, Sufficiency
from ..knowledge.base import CompiledRule, KnowledgeBase
from .closure import ClosureResult, compute_closure
from .explain import build_explanation
from .logic import TV, evaluate, pending_atoms, supporting_atoms


def effective_statuses(assessment: Assessment) -> dict[str, FactStatus]:
    """Fatos efetivos para gatilhos de ações; conflitos só contam se confirmados explicitamente."""
    out: dict[str, FactStatus] = {}
    for fact in assessment.effective_facts:
        if fact.conflict:
            if fact.origin == "explicita" and fact.status == FactStatus.CONFIRMED:
                out[fact.concept_id] = FactStatus.CONFIRMED
            continue
        out[fact.concept_id] = fact.status
    return out


@dataclass(frozen=True)
class Bounds:
    lower: int
    upper: int
    evaluations: tuple[tuple[CompiledRule, TV], ...]
    closure: ClosureResult

    @property
    def sufficiency(self) -> Sufficiency:
        if self.lower == self.upper:
            return Sufficiency.ADEQUATE
        return Sufficiency.PARTIAL if self.lower >= 2 else Sufficiency.INSUFFICIENT

    @property
    def level(self) -> int | None:
        return None if self.sufficiency == Sufficiency.INSUFFICIENT else self.lower


class CoreEngine:
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.scope_atoms = frozenset().union(*(rule.scope for rule in kb.rules))

    def decision_valuation(self, valuation: Mapping[str, TV]) -> dict[str, TV]:
        """Valoração usada nas regras: átomo de contexto não informado conta como falso (dois valores)."""
        decision = dict(valuation)
        for atom in self.scope_atoms:
            if decision.get(atom) is not TV.TRUE:
                decision[atom] = TV.FALSE
        return decision

    # Caminho rápido usado pelo PRISM para calcular valor de informação.
    def bounds(self, explicit: Mapping[str, FactStatus]) -> Bounds:
        closure = compute_closure(explicit, self.kb.axioms)
        valuation = self.decision_valuation(closure.valuation())
        lower, upper = 1, 1
        evaluations: list[tuple[CompiledRule, TV]] = []
        for rule in self.kb.rules:
            value = evaluate(rule.condition, valuation)
            evaluations.append((rule, value))
            if value is TV.TRUE:
                lower = max(lower, rule.level)
            if value is not TV.FALSE:
                upper = max(upper, rule.level)
        return Bounds(lower=lower, upper=upper, evaluations=tuple(evaluations), closure=closure)

    def assess(self, explicit: Mapping[str, FactStatus]) -> Assessment:
        bounds = self.bounds(explicit)
        kleene = bounds.closure.valuation()
        valuation = self.decision_valuation(kleene)

        def awaiting(rule: CompiledRule, value: TV) -> list[str]:
            # Regra que só não vale porque falta contexto: mostra o que ela espera, sem mudar o nível.
            if not rule.scope or value is not TV.FALSE or evaluate(rule.condition, kleene) is TV.FALSE:
                return []
            return sorted(a for a in rule.scope if kleene.get(a, TV.UNKNOWN) is TV.UNKNOWN)

        traces = [
            RuleTrace(
                rule_id=rule.id,
                level=rule.level,
                title=rule.rule.title,
                explanation=rule.rule.explanation,
                value=value.value,
                supporting=supporting_atoms(rule.condition, valuation),
                pending=pending_atoms(rule.condition, valuation) if value is TV.UNKNOWN else [],
                source_ids=list(rule.rule.source_ids),
                scoped=bool(rule.scope),
                awaiting=awaiting(rule, value),
            )
            for rule, value in bounds.evaluations
        ]
        decisive = [t for t in traces if t.value == "T" and t.level == bounds.lower]
        explanation = build_explanation(self.kb, bounds, valuation, traces, decisive)
        emergency = valuation.get("perigo_imediato") is TV.TRUE

        counterfactuals = []
        for reason in explanation.increasing:
            if explicit.get(reason.concept_id) != FactStatus.CONFIRMED:
                continue  # derivados e conflitos não têm contrafactual simples
            alternative = self.bounds({**explicit, reason.concept_id: FactStatus.DENIED})
            counterfactuals.append(
                Counterfactual(
                    concept_id=reason.concept_id,
                    label=reason.label,
                    level_without=alternative.lower,
                    decisive=alternative.lower < bounds.lower,
                )
            )

        effective_views = [
            EffectiveFactView(
                concept_id=fact.concept_id,
                status=fact.status,
                origin=fact.origin,  # type: ignore[arg-type]
                via=list(fact.via),
                conflict=fact.concept_id in bounds.closure.conflicts,
            )
            for fact in sorted(bounds.closure.effective.values(), key=lambda f: f.concept_id)
        ]
        return Assessment(
            level=bounds.level,
            lower=bounds.lower,
            upper=bounds.upper,
            sufficiency=bounds.sufficiency,
            emergency=emergency,
            decisive_rules=decisive,
            rules=traces,
            increasing=explanation.increasing,
            protective=explanation.protective,
            denied_severe=explanation.denied_severe,
            vulnerabilities=explanation.vulnerabilities,
            pending=explanation.pending,
            conflicts=sorted(bounds.closure.conflicts),
            effective_facts=effective_views,
            counterfactuals=counterfactuals,
            summary=explanation.summary,
            knowledge_version=self.kb.version,
            rules_version=self.kb.rules_version,
            knowledge_hash=self.kb.content_hash,
        )
