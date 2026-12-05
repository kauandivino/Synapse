"""PRISM — seleção adaptativa da próxima pergunta (pré-projeto, eixo 02).

    q* = argmax_q [ w_info·I(q) + w_needs·R(q) − w_burden·B(q) − w_effort·T(q) ]

* ``I(q)`` é calculado de forma **exata** sobre a base de regras: quanto a resposta
  pode estreitar o intervalo [mínimo, máximo] do nível (confirmar eleva o mínimo,
  negar reduz o máximo), mais um termo de *potencial* para regras ainda
  indeterminadas que o conceito influencia (evita a miopia de um passo).
* ``R(q)`` é a relevância para o plano de ação (heurística documentada).
* ``B(q)`` e ``T(q)`` são carga emocional e esforço (heurísticos documentados).

Restrições rígidas: a pergunta de perigo imediato vem primeiro; requisitos de cada
pergunta precisam estar satisfeitos; nenhuma pergunta é repetida, exceto para
esclarecer conflito ou ambiguidade (uma vez por conceito).

Propriedade garantida: o PRISM só para quando nenhuma resposta restante pode mudar
o nível, ou quando o nível máximo já foi atingido. Logo, a conclusão é a mesma do
formulário linear completo, com menos perguntas (medido no SYNTHSAFE, experimento E1).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from ..contracts.common import FactStatus
from ..contracts.knowledge import Question, QuestionBlock
from ..core.engine import Bounds, CoreEngine
from ..core.logic import TV
from ..knowledge.base import KnowledgeBase


@dataclass(frozen=True)
class QuestionScore:
    question_id: str  # id da pergunta ou do bloco
    concept_id: str  # conceito (pergunta) ou conceitos pendentes separados por vírgula (bloco)
    information: float
    potential: float
    needs: float
    burden: int
    effort: int
    score: float
    kind: str = "pergunta"

    def as_dict(self) -> dict[str, float | int | str]:
        return {
            "kind": self.kind,
            "question_id": self.question_id,
            "concept_id": self.concept_id,
            "information": round(self.information, 3),
            "potential": round(self.potential, 3),
            "needs": round(self.needs, 3),
            "burden": self.burden,
            "effort": self.effort,
            "score": round(self.score, 3),
        }


@dataclass(frozen=True)
class Selection:
    question: Question | None
    reason: str
    ranking: tuple[QuestionScore, ...]
    bounds: Bounds
    block: QuestionBlock | None = None
    block_members: tuple[str, ...] = ()

    @property
    def finished(self) -> bool:
        return self.question is None and self.block is None


class QuestionSelector:
    def __init__(self, kb: KnowledgeBase, engine: CoreEngine):
        self.kb = kb
        self.engine = engine
        self._influence = self._build_influence()

    def _build_influence(self) -> dict[str, frozenset[str]]:
        """Conceitos cuja resposta pode alterar o valor de cada conceito (axiomas e requisitos)."""
        neighbors: dict[str, set[str]] = {cid: set() for cid in [*self.kb.concepts, *self.kb.atoms]}
        for ax in self.kb.axioms:
            neighbors[ax.if_concept].add(ax.then_concept)
            neighbors[ax.then_concept].add(ax.if_concept)
        for question in self.kb.questions.values():
            for req in question.requires:
                neighbors[req.concept_id].add(question.concept_id)
        influence: dict[str, frozenset[str]] = {}
        for cid in self.kb.concepts:
            seen, stack = {cid}, [cid]
            while stack:
                for nxt in neighbors[stack.pop()]:
                    if nxt not in seen:
                        seen.add(nxt)
                        stack.append(nxt)
            influence[cid] = frozenset(seen)
        return influence

    # ------------------------------------------------------------------ elegibilidade

    def _requirements_met(self, question: Question, statuses: Mapping[str, FactStatus]) -> bool:
        return all(statuses.get(req.concept_id, FactStatus.UNKNOWN) in req.status_in for req in question.requires)

    def requirements_met(self, question: Question, statuses: Mapping[str, FactStatus]) -> bool:
        return self._requirements_met(question, statuses)

    def clarification_targets(self, bounds: Bounds, ambiguous: Iterable[str], clarified: Iterable[str]) -> list[str]:
        done = set(clarified)
        targets = [cid for cid in sorted(bounds.closure.conflicts) if cid not in done]
        targets += [cid for cid in ambiguous if cid not in done and cid not in targets]
        return [cid for cid in targets if cid in self.kb.questions_by_concept]

    def _pending(self, question: Question, asked: set[str], valuation, statuses) -> bool:
        return (
            question.id not in asked
            and valuation.get(question.concept_id, TV.UNKNOWN) is TV.UNKNOWN
            and self._requirements_met(question, statuses)
        )

    def eligible(self, explicit: Mapping[str, FactStatus], asked: set[str], bounds: Bounds) -> list[Question]:
        """Perguntas individuais elegíveis (inclui membros de blocos; usado pela entrevista sem blocos)."""
        statuses = bounds.closure.statuses()
        valuation = bounds.closure.valuation()
        return [q for q in self.kb.questions.values() if self._pending(q, asked, valuation, statuses)]

    def candidates(
        self, asked: set[str], bounds: Bounds, *, use_blocks: bool
    ) -> tuple[list[Question], list[tuple[QuestionBlock, tuple[str, ...]]]]:
        """Perguntas individuais e blocos candidatos. Membros de bloco só saem sozinhos se forem o último pendente."""
        statuses = bounds.closure.statuses()
        valuation = bounds.closure.valuation()
        singles: list[Question] = []
        blocks: list[tuple[QuestionBlock, tuple[str, ...]]] = []
        if use_blocks:
            for block in self.kb.blocks.values():
                if not all(statuses.get(r.concept_id, FactStatus.UNKNOWN) in r.status_in for r in block.requires):
                    continue
                pending = tuple(
                    cid
                    for cid in block.concept_ids
                    if self._pending(self.kb.questions_by_concept[cid], asked, valuation, statuses)
                )
                if len(pending) >= 2:
                    blocks.append((block, pending))
                elif len(pending) == 1:
                    singles.append(self.kb.questions_by_concept[pending[0]])
        for question in self.kb.questions.values():
            if use_blocks and question.concept_id in self.kb.block_of:
                continue
            if self._pending(question, asked, valuation, statuses):
                singles.append(question)
        return singles, blocks

    # ------------------------------------------------------------------ pontuação

    def score(self, question: Question, explicit: Mapping[str, FactStatus], bounds: Bounds) -> QuestionScore:
        cid = question.concept_id
        if_confirmed = self.engine.bounds({**explicit, cid: FactStatus.CONFIRMED})
        if_denied = self.engine.bounds({**explicit, cid: FactStatus.DENIED})
        information = (if_confirmed.lower - bounds.lower) + (bounds.upper - if_denied.upper)

        influence = self._influence[cid]
        potential = 0.0
        for rule, value in bounds.evaluations:
            if value is TV.UNKNOWN and rule.level > bounds.lower and rule.atoms & influence:
                potential = max(potential, (rule.level - bounds.lower) / 3)

        relevance = question.needs_relevance
        needs = relevance.value if relevance and bounds.lower >= relevance.min_level else 0.0

        w = self.kb.prism.weights
        score = (
            w.information * (information + self.kb.prism.potential_factor * potential)
            + w.needs * needs
            - w.burden * question.burden
            - w.effort * question.effort
        )
        return QuestionScore(question.id, cid, float(information), potential, needs, question.burden, question.effort, score)

    def score_block(
        self, block: QuestionBlock, pending: tuple[str, ...], explicit: Mapping[str, FactStatus], bounds: Bounds
    ) -> QuestionScore:
        """Informação exata do bloco: quanto o intervalo pode estreitar entre os extremos
        "todos marcados" (eleva o mínimo) e "nenhum marcado" (reduz o máximo) — mesma
        definição das perguntas individuais, sem somar contribuições redundantes."""
        all_confirmed = self.engine.bounds({**explicit, **{cid: FactStatus.CONFIRMED for cid in pending}})
        all_denied = self.engine.bounds({**explicit, **{cid: FactStatus.DENIED for cid in pending}})
        information = float((all_confirmed.lower - bounds.lower) + (bounds.upper - all_denied.upper))
        members = [self.score(self.kb.questions_by_concept[cid], explicit, bounds) for cid in pending]
        potential = max(m.potential for m in members)
        relevance = block.needs_relevance
        if relevance is not None:
            needs = relevance.value if bounds.lower >= relevance.min_level else 0.0
        else:
            needs = max(m.needs for m in members)
        w = self.kb.prism.weights
        score = (
            w.information * (information + self.kb.prism.potential_factor * potential)
            + w.needs * needs
            - w.burden * block.burden
            - w.effort * block.effort
        )
        return QuestionScore(block.id, ",".join(pending), information, potential, needs, block.burden, block.effort, score, "bloco")

    # ------------------------------------------------------------------ seleção

    def select(
        self,
        explicit: Mapping[str, FactStatus],
        asked: Iterable[str],
        *,
        ambiguous: Iterable[str] = (),
        clarified: Iterable[str] = (),
        answered_count: int = 0,
        use_blocks: bool = True,
    ) -> Selection:
        asked_set = set(asked)
        bounds = self.engine.bounds(explicit)
        policy = self.kb.prism

        first = self.kb.questions[policy.first_question_id]
        if first.id not in asked_set and first.concept_id not in explicit:
            return Selection(first, "restricao_perigo_imediato_primeiro", (), bounds)

        if bounds.lower >= policy.stop_when_level:
            return Selection(None, "nivel_maximo_atingido", (), bounds)
        if answered_count >= policy.max_questions:
            return Selection(None, "limite_de_perguntas", (), bounds)

        for cid in self.clarification_targets(bounds, ambiguous, clarified):
            question = self.kb.questions_by_concept[cid]
            if self._requirements_met(question, bounds.closure.statuses()):
                return Selection(question, "esclarecer_conflito_ou_ambiguidade", (), bounds)

        singles, blocks = self.candidates(asked_set, bounds, use_blocks=use_blocks)
        scored: list[tuple[QuestionScore, int, Question | None, QuestionBlock | None, tuple[str, ...]]] = []
        for question in singles:
            scored.append((self.score(question, explicit, bounds), question.fonar_order, question, None, ()))
        for block, pending in blocks:
            scored.append((self.score_block(block, pending, explicit, bounds), block.fonar_order, None, block, pending))
        scored.sort(key=lambda item: (-item[0].score, item[1]))
        useful = [item for item in scored if item[0].information > 0 or item[0].potential > 0 or item[0].needs > 0]
        ranking = tuple(item[0] for item in (useful or scored)[:10])
        if not useful:
            reason = "nivel_estavel" if bounds.lower == bounds.upper else "sem_perguntas_disponiveis"
            return Selection(None, reason, ranking, bounds)
        _, _, question, block, pending = useful[0]
        return Selection(question, "maior_valor_de_informacao", ranking, bounds, block, pending)
