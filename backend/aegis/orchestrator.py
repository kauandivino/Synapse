"""Orquestrador de sessão e contratos comuns (pré-projeto, seção 18).

Fluxo de cada turno:
  0. FORTRESS  decifra e valida o token (integridade, versão, expiração)
  1. PRISM     interpreta a entrada (botão, lista de marcação, texto livre → candidatos, confirmação)
  1b. AFETO    no texto livre, sinais afetivos adaptam o acolhimento (nunca o nível)
  2. SENTINEL  aplica o evento ao estado e registra a transição
  3. CORE      reavalia: nível, intervalo, suficiência, trilha de evidência, contrafactuais
  4. emergência contorna tudo: perigo imediato confirmado → orientação imediata
  5. PRISM     escolhe a próxima pergunta/bloco ou encerra
  6. SAFEGRAPH monta o plano (ações do catálogo + serviços verificados, abertos agora)
  6b. PANORAMA na análise completa, contexto em oito eixos: aprofundamento, conexões, direitos
  7. SHIELD    verifica a resposta; falha → visão segura com canais oficiais
  8. FORTRESS  cifra o novo estado; o servidor não guarda nada
"""

from __future__ import annotations

import logging
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from . import SCHEMA_VERSION
from .affect.analyzer import AffectAnalyzer
from .contracts.api import (
    AnswerInput,
    BlockAnswerInput,
    CandidateView,
    ConfirmInput,
    ConfirmView,
    ContinueInterviewInput,
    ContinueUnsafeInput,
    CorrectInput,
    CounterfactualView,
    DeepenInput,
    DeviceUnsafeView,
    EmergencyInput,
    EmergencyView,
    ExpiredView,
    FactReview,
    FallbackView,
    FinishInput,
    FreeTextInput,
    HelpChannel,
    LevelBlock,
    LevelStep,
    NeedProvider,
    NeedView,
    OptionView,
    ProgressInfo,
    QuestionView,
    ResponseMeta,
    ResultView,
    ResumeInput,
    RuleNode,
    SafetyAnswerInput,
    SafetyCheckView,
    SkipInput,
    SourceRef,
    SupportCard,
    TimelinePoint,
    TurnInput,
    TurnResponse,
    TurnView,
)
from .contracts.assessment import Assessment
from .contracts.common import EventKind, FactSource, FactStatus, Phase
from .contracts.knowledge import ContextVariable, Question, QuestionBlock
from .contracts.plan import ActionPlan
from .contracts.safety import SafetyDecision
from .contracts.session import Candidate, ContextEntry, NarrativeEntry, SessionState
from .core.engine import CoreEngine, effective_statuses
from .errors import InvalidInput, SessionExpired, SessionInvalid
from .fortress.privacy import scrub
from .fortress.token import SessionCodec
from .knowledge.base import KnowledgeBase
from .panorama import PanoramaBuilder, PanoramaSnapshot, apply_deepen, merged_statuses
from .prism.answer import read_answer_rules
from .prism.extraction import ExtractionOutcome, FactExtractor, QuestionContext
from .prism.selector import QuestionSelector, Selection
from .safegraph.planner import SafetyPlanner
from .safegraph.schedule import BRT
from .sentinel.state import record_context, record_fact, record_rejection, snapshot
from .shield.invariants import ResponseVerifier
from .summary import build_professional_summary

logger = logging.getLogger("aegis.orchestrator")

DANGER_CONCEPT = "perigo_imediato"
CONTEXT_PREFIX = "ctx:"  # perguntas de contexto (PANORAMA) na triagem, como o vínculo
MAX_FINAL_CHECKS = 3  # confirmações no final, só do que ainda pode mudar o nível
NARRATIVE_MAX = 8  # respostas escritas guardadas (anonimizadas) para a leitura do conjunto
NARRATIVE_CHARS = 600
RECONCILE_MIN_ANSWERS = 2
# Leitura do conjunto desligada: no E8 (teste independente) recuperou 1 de 15 fatos implícitos e propôs 28 fora do
# rótulo — confirmações demais no fim. Volta só depois de recalibrada num conjunto novo.
RECONCILE_ENABLED = False
_CANDIDATE_KINDS = frozenset({"resposta", "explicito", "implicito", "conjunto", "regra"})
_HELP_DESCRIPTIONS = {
    "policia_emergencia": ("emergencia", "Emergência: perigo agora"),
    "central_nacional": ("orientacao", "Orientação e encaminhamento, gratuito, 24 horas"),
    "urgencia_saude": ("saude", "Urgência médica"),
    "apoio_emocional": ("apoio", "Apoio emocional, gratuito, 24 horas"),
}
_SUPPORT_CHANNELS = {
    "autolesao": ["svc_cvv_188", "svc_192"],
    "medo": ["svc_190"],
}


@dataclass
class Step:
    state: SessionState
    view: TurnView
    assessment: Assessment | None = None
    llm_used: bool = False
    extraction: ExtractionOutcome | None = None
    plan: ActionPlan | None = None


@dataclass(frozen=True)
class TurnOutcome:
    response: TurnResponse
    decision: SafetyDecision | None
    step: Step | None


class AegisOrchestrator:
    def __init__(
        self,
        kb: KnowledgeBase,
        *,
        codec: SessionCodec,
        extractor: FactExtractor,
        affect: AffectAnalyzer | None = None,
        clock: Callable[[], float] = time.time,
    ):
        self.kb = kb
        self.codec = codec
        self.extractor = extractor
        self.affect = affect or AffectAnalyzer()
        self.clock = clock
        self.engine = CoreEngine(kb)
        self.selector = QuestionSelector(kb, self.engine)
        self.planner = SafetyPlanner(kb)
        self.panorama = PanoramaBuilder(kb)
        self.verifier = ResponseVerifier(kb)
        self.help_channels = self._build_help_channels([])

    def local_now(self) -> datetime:
        return datetime.fromtimestamp(self.clock(), BRT)

    # ================================================================== API pública

    def start(self) -> TurnResponse:
        return self.start_traced().response

    def start_traced(self) -> TurnOutcome:
        now = int(self.clock())
        state = SessionState(
            session_id=secrets.token_hex(8),
            created_at=now,
            last_activity_at=now,
            knowledge_hash=self.kb.content_hash,
            phase=Phase.SAFETY_CHECK,
        )
        return self._respond(Step(state, self._safety_check_view()))

    def turn(self, token: str, user_input: TurnInput) -> TurnResponse:
        return self.turn_traced(token, user_input).response

    def turn_traced(self, token: str, user_input: TurnInput) -> TurnOutcome:
        now = int(self.clock())
        try:
            state = self.codec.decode(token, now=now)
        except SessionExpired:
            return TurnOutcome(self.expired_response(), None, None)
        except SessionInvalid as exc:
            logger.warning("session_invalid reason=%s", exc)
            return TurnOutcome(self.expired_response(), None, None)
        if state.knowledge_hash != self.kb.content_hash:
            return TurnOutcome(self.expired_response(), None, None)

        state = state.model_copy(deep=True)
        state.turn += 1
        state.last_activity_at = now
        try:
            step = self._dispatch(state, user_input)
        except InvalidInput as exc:
            logger.info("invalid_input reason=%s phase=%s", exc, state.phase.value)
            step = self._render_current(state)
        return self._respond(step)

    def evaluate_state(self, state: SessionState) -> TurnOutcome:
        """Avalia um estado pronto e devolve a visão de resultado verificada (modo demonstrativo)."""
        return self._respond(self._result(state))

    def expired_response(self) -> TurnResponse:
        texts = self.kb.texts
        return TurnResponse(
            state_token=None,
            view=ExpiredView(title=texts.expired_title, text=texts.expired_text),
            help=self.help_channels,
            meta=self._meta(None, "allow", False),
        )

    def fallback_response(self, state_token: str | None = None) -> TurnResponse:
        texts = self.kb.texts
        return TurnResponse(
            state_token=state_token,
            view=FallbackView(title=texts.fallback_title, text=texts.fallback_text),
            help=self.help_channels,
            meta=self._meta(None, "fallback", False),
        )

    # ================================================================== despacho por fase

    def _dispatch(self, state: SessionState, user_input: TurnInput) -> Step:
        if isinstance(user_input, EmergencyInput):
            return self._enter_emergency(state)
        handler = {
            Phase.SAFETY_CHECK: self._on_safety_check,
            Phase.DEVICE_UNSAFE: self._on_device_unsafe,
            Phase.INTERVIEW: self._on_interview,
            Phase.CONFIRM: self._on_confirm,
            Phase.RESULT: self._on_result,
            Phase.EMERGENCY: self._on_emergency,
        }[state.phase]
        return handler(state, user_input)

    def _on_safety_check(self, state: SessionState, user_input: TurnInput) -> Step:
        if not isinstance(user_input, SafetyAnswerInput):
            raise InvalidInput("esperava_checagem_de_seguranca")
        state.device_safety = user_input.answer
        if user_input.answer == "nao":
            state.phase = Phase.DEVICE_UNSAFE
            return Step(state, self._device_unsafe_view())
        state.phase = Phase.INTERVIEW
        return self._next_question(state, intro=True, tips=user_input.answer == "nao_sei")

    def _on_device_unsafe(self, state: SessionState, user_input: TurnInput) -> Step:
        if not isinstance(user_input, ContinueUnsafeInput):
            raise InvalidInput("esperava_continuar")
        state.phase = Phase.INTERVIEW
        return self._next_question(state, intro=True, tips=True)

    def _on_interview(self, state: SessionState, user_input: TurnInput) -> Step:
        if isinstance(user_input, (AnswerInput, SkipInput)) and user_input.question_id.startswith(CONTEXT_PREFIX):
            return self._on_context_answer(state, user_input)
        if isinstance(user_input, AnswerInput):
            question = self._current_question(state, user_input.question_id)
            option = question.option(user_input.option_id)
            if option is None:
                raise InvalidInput("opcao_inexistente")
            self._record_answer(state, question, option.status)
            return self._after_facts_changed(state)
        if isinstance(user_input, BlockAnswerInput):
            self._record_block(state, user_input)
            return self._after_facts_changed(state)
        if isinstance(user_input, SkipInput):
            if user_input.question_id in self.kb.blocks:
                self._record_block(state, BlockAnswerInput(type="block_answer", block_id=user_input.question_id, choice="prefiro_nao"))
            else:
                question = self._current_question(state, user_input.question_id)
                self._record_answer(state, question, FactStatus.REFUSED)
            return self._after_facts_changed(state)
        if isinstance(user_input, FreeTextInput):
            return self._handle_free_text(state, user_input.text)
        if isinstance(user_input, FinishInput):
            return self._result(state)
        if isinstance(user_input, CorrectInput):
            self._apply_correction(state, user_input)
            return self._after_facts_changed(state)
        raise InvalidInput("entrada_invalida_na_entrevista")

    def _on_confirm(self, state: SessionState, user_input: TurnInput) -> Step:
        if isinstance(user_input, FinishInput):
            state.pending_candidates = []
            return self._result(state)
        if not isinstance(user_input, ConfirmInput):
            raise InvalidInput("esperava_confirmacao")
        decisions = {d.candidate_id: d.accept for d in user_input.decisions}
        for candidate in state.pending_candidates:
            if candidate.status == FactStatus.AMBIGUOUS:
                self._defer(state, candidate.concept_id, candidate.excerpt)
                continue
            is_answer = candidate.kind == "resposta"
            if decisions.get(candidate.candidate_id) is True:
                question = self.kb.questions_by_concept.get(candidate.concept_id)
                record_fact(
                    state,
                    concept_id=candidate.concept_id,
                    status=candidate.status,
                    source=FactSource.FREE_TEXT,
                    kind=EventKind.TEXT_CONFIRMED,
                    question_id=question.id if is_answer and question else None,
                )
                if is_answer:
                    state.answered_count += 1
                state.deferred.pop(candidate.concept_id, None)
                self._after_fact_recorded(state, candidate.concept_id, candidate.status)
            else:
                record_rejection(state, candidate.concept_id)
                if is_answer:
                    # "Não é isso" à leitura da resposta: a pergunta volta no final, de forma direta, se fizer diferença.
                    self._defer(state, candidate.concept_id, candidate.excerpt)
        state.pending_candidates = []
        state.phase = Phase.INTERVIEW
        return self._after_facts_changed(state)

    def _on_result(self, state: SessionState, user_input: TurnInput) -> Step:
        if isinstance(user_input, DeepenInput):
            return self._deepen(state, user_input)
        if isinstance(user_input, ContinueInterviewInput):
            return self._next_question(state)
        if isinstance(user_input, CorrectInput):
            self._apply_correction(state, user_input)
            assessment = self._assess(state)
            if assessment.emergency and not state.emergency_acknowledged:
                return self._enter_emergency(state, assessment=assessment)
            return self._result(state)
        if isinstance(user_input, FinishInput):
            return self._result(state)
        if isinstance(user_input, FreeTextInput):
            return self._handle_free_text(state, user_input.text)
        raise InvalidInput("entrada_invalida_no_resultado")

    def _on_emergency(self, state: SessionState, user_input: TurnInput) -> Step:
        if not isinstance(user_input, ResumeInput):
            raise InvalidInput("esperava_retomada")
        danger = state.facts.get(DANGER_CONCEPT)
        state.emergency_acknowledged = danger is not None and danger.status == FactStatus.CONFIRMED
        target = state.resume_phase or Phase.INTERVIEW
        state.resume_phase = None
        if target == Phase.RESULT:
            return self._result(state)
        if target == Phase.CONFIRM and state.pending_candidates:
            state.phase = Phase.CONFIRM
            return Step(state, self._confirm_view(state), self._assess(state))
        if target == Phase.SAFETY_CHECK:
            state.phase = Phase.SAFETY_CHECK
            return Step(state, self._safety_check_view())
        if target == Phase.DEVICE_UNSAFE:
            state.phase = Phase.DEVICE_UNSAFE
            return Step(state, self._device_unsafe_view())
        state.phase = Phase.INTERVIEW
        return self._after_facts_changed(state)

    # ================================================================== PANORAMA (contexto)

    def _explicit(self, state: SessionState) -> dict[str, FactStatus]:
        """Entrada do CORE e do PRISM: fatos do FONAR + átomos de contexto derivados das respostas."""
        return merged_statuses(self.kb, state)

    def _pending_context_question(self, state: SessionState) -> ContextVariable | None:
        for variable_id in self.kb.prism.context_questions:
            if f"{CONTEXT_PREFIX}{variable_id}" in state.asked or variable_id in state.context:
                continue
            return self.kb.panorama.variables[variable_id]
        return None

    def _on_context_answer(self, state: SessionState, user_input: AnswerInput | SkipInput) -> Step:
        if user_input.question_id != state.current_question_id:
            raise InvalidInput("pergunta_fora_de_contexto")
        variable = self.kb.panorama.variables.get(user_input.question_id.removeprefix(CONTEXT_PREFIX))
        if variable is None:
            raise InvalidInput("pergunta_fora_de_contexto")
        if isinstance(user_input, AnswerInput):
            option = next((o for o in variable.options if o.id == user_input.option_id), None)
            if option is None:
                raise InvalidInput("opcao_inexistente")
            entry = ContextEntry(refused=True, turn=state.turn) if option.refusal else ContextEntry(values=[option.id], turn=state.turn)
        else:
            entry = ContextEntry(refused=True, turn=state.turn)
        state.context[variable.id] = entry
        record_context(state, variable.id)
        state.asked.append(user_input.question_id)
        state.answered_count += 1
        return self._after_facts_changed(state)

    def _deepen(self, state: SessionState, user_input: DeepenInput) -> Step:
        """Aprofundamento de um eixo: aplica, recalcula tudo e mostra o que mudou."""
        before = self._panorama_snapshot(state)
        outcome = apply_deepen(self.kb, state, user_input)
        return self._result(
            state,
            origin="aprofundamento",
            axis_id=user_input.axis_id,
            before=before,
            corrections=outcome.corrections,
            equivalences=outcome.equivalences,
        )

    def _panorama_snapshot(self, state: SessionState) -> PanoramaSnapshot:
        assessment = self.engine.assess(self._explicit(state))
        plan = self.planner.plan(assessment, effective_statuses(assessment), signals=frozenset(state.affect_flags), now=self.local_now())
        return self.panorama.snapshot(state, assessment, plan)

    def _context_question_view(self, state: SessionState, variable: ContextVariable, *, intro: bool = False, tips: bool = False, notice: str | None = None) -> QuestionView:
        texts = self.kb.texts
        return QuestionView(
            question_id=f"{CONTEXT_PREFIX}{variable.id}",
            mode="single",
            text=variable.question,
            help=variable.help,
            options=[OptionView(id=o.id, label=o.label) for o in variable.options],
            allow_free_text=False,
            free_text_prompt=texts.free_text_prompt,
            intro=texts.interview_intro if intro else None,
            acknowledgement=self._acknowledgement(state),
            notice=notice,
            privacy_tips=list(texts.privacy_tips) if tips else [],
            emergency_hint=self._emergency_hint(state),
            progress=self._progress(state),
            can_finish=state.answered_count > 0 or bool(state.asked),
            support=self._take_support(state),
        )

    # ================================================================== operações de domínio

    def _current_question(self, state: SessionState, question_id: str) -> Question:
        if question_id != state.current_question_id or question_id not in self.kb.questions:
            raise InvalidInput("pergunta_fora_de_contexto")
        return self.kb.questions[question_id]

    def _record_answer(self, state: SessionState, question: Question, status: FactStatus) -> None:
        concept_id = question.concept_id
        reasked = question.id in state.asked
        record_fact(
            state,
            concept_id=concept_id,
            status=status,
            source=FactSource.ANSWER,
            kind=EventKind.ANSWERED,
            question_id=question.id,
        )
        if not reasked:
            state.asked.append(question.id)
        if (reasked or concept_id in state.ambiguous) and concept_id not in state.clarified:
            state.clarified.append(concept_id)
        if concept_id in state.ambiguous:
            state.ambiguous.remove(concept_id)
        state.answered_count += 1
        self._after_fact_recorded(state, concept_id, status)

    def _record_block(self, state: SessionState, answer: BlockAnswerInput) -> None:
        if answer.block_id != state.current_question_id or answer.block_id not in self.kb.blocks:
            raise InvalidInput("bloco_fora_de_contexto")
        members = list(state.current_block_members)
        selected = set(answer.selected)
        if not selected <= set(members):
            raise InvalidInput("item_fora_do_bloco")
        if answer.choice == "selecionados" and not selected:
            raise InvalidInput("nenhum_item_marcado")
        for concept_id in members:
            if answer.choice == "prefiro_nao":
                status = FactStatus.REFUSED
            elif answer.choice == "nenhuma":
                status = FactStatus.DENIED
            else:
                status = FactStatus.CONFIRMED if concept_id in selected else FactStatus.DENIED
            question = self.kb.questions_by_concept[concept_id]
            record_fact(
                state,
                concept_id=concept_id,
                status=status,
                source=FactSource.BLOCK,
                kind=EventKind.ANSWERED,
                question_id=question.id,
            )
            if question.id not in state.asked:
                state.asked.append(question.id)
            self._after_fact_recorded(state, concept_id, status)
        state.asked.append(answer.block_id)
        state.current_block_members = []
        state.answered_count += 1

    def _after_fact_recorded(self, state: SessionState, concept_id: str, status: FactStatus) -> None:
        if status == FactStatus.CONFIRMED and self.kb.concepts[concept_id].tier in self.kb.prism.acknowledge_tiers:
            state.pending_ack = True
        if concept_id == DANGER_CONCEPT and status != FactStatus.CONFIRMED:
            state.emergency_acknowledged = False
        if concept_id == DANGER_CONCEPT and status == FactStatus.DENIED:
            state.emergency_signal = False  # ela disse que não está em perigo; um novo sinal volta a acender o aviso

    def _flag_ambiguous(self, state: SessionState, concept_id: str) -> None:
        if concept_id not in state.ambiguous and concept_id not in state.clarified:
            state.ambiguous.append(concept_id)

    def _apply_correction(self, state: SessionState, user_input: CorrectInput) -> None:
        question = self.kb.questions_by_concept.get(user_input.concept_id)
        option = question.option(user_input.option_id) if question else None
        if question is None or option is None:
            raise InvalidInput("correcao_invalida")
        record_fact(
            state,
            concept_id=question.concept_id,
            status=option.status,
            source=FactSource.CORRECTION,
            kind=EventKind.CORRECTED,
            question_id=question.id,
        )
        if question.id not in state.asked:
            state.asked.append(question.id)
        self._after_fact_recorded(state, question.concept_id, option.status)

    def _question_context(self, state: SessionState) -> QuestionContext | None:
        """A pergunta (ou lista) em tela quando ela escreveu: o texto é lido como resposta a ela."""
        if state.phase != Phase.INTERVIEW or state.current_question_id is None:
            return None
        qid = state.current_question_id
        block = self.kb.blocks.get(qid)
        if block is not None:
            labels = {m.concept_id: m.label for m in block.members}
            members = tuple(cid for cid in state.current_block_members if cid in labels)
            return QuestionContext(qid, block.title, members=members, member_labels=tuple(labels[c] for c in members))
        question = self.kb.questions.get(qid)
        if question is None:
            return None
        return QuestionContext(qid, question.text, concept_id=question.concept_id)

    def _handle_free_text(self, state: SessionState, text: str) -> Step:
        """Texto livre nunca trava a conversa: a pergunta em tela nunca é repetida em seguida.

        O que ficou em aberto vai para a fila do final (``deferred``) e só volta como pergunta
        se ainda puder mudar o nível.
        """
        context = self._question_context(state)
        known = [cid for cid, fact in state.facts.items() if fact.status.is_definite]
        outcome = self.extractor.extract(text, exclude=known, question=context)

        # Afeto só gera acolhimento: nunca vira fato nem chega ao CORE.
        affect = self.affect.analyze(outcome.scrubbed_text).with_llm(outcome.affect_signals)
        for signal in affect.signals:
            if signal not in state.affect_flags:
                state.affect_flags.append(signal)
        if affect.primary:
            state.pending_support = affect.primary

        self._remember(state, context, outcome.scrubbed_text)
        if outcome.emergency_signals or outcome.possible_danger:
            state.emergency_signal = True  # o 190 fica visível; nunca bloqueia

        candidates = list(outcome.candidates)
        notice: str | None = None
        if context is not None and context.concept_id is not None:
            candidates, notice = self._read_free_answer(state, context, outcome, candidates)
        elif context is not None and context.members:
            notice = self._read_free_block(state, context, outcome, candidates)
        danger = state.facts.get(DANGER_CONCEPT)
        if (
            outcome.emergency_signals
            and not any(c.concept_id == DANGER_CONCEPT for c in candidates)
            and (danger is None or danger.status != FactStatus.CONFIRMED)
        ):
            # Perigo afirmado agora ("ele está na porta"): ela confirma e a orientação de emergência abre.
            excerpt = outcome.emergency_evidence or outcome.scrubbed_text[:160]
            candidates.insert(
                0, Candidate(candidate_id="e", concept_id=DANGER_CONCEPT, status=FactStatus.CONFIRMED, excerpt=excerpt, origin="regras", kind="regra")
            )
        explicit = state.explicit_statuses()
        candidates = [
            c.model_copy(update={"candidate_id": f"c{i}"})
            for i, c in enumerate((c for c in candidates if explicit.get(c.concept_id) != c.status), 1)
        ]
        if candidates:
            state.pending_candidates = candidates
            state.phase = Phase.CONFIRM
            state.pending_ack = True
            return Step(state, self._confirm_view(state, notice=notice), self._assess(state), outcome.llm_used, outcome)
        if notice is None:
            notice = self.kb.texts.free_text_unavailable if outcome.error else self.kb.texts.free_text_none_found
        step = self._after_facts_changed(state, notice=notice)
        step.llm_used, step.extraction = outcome.llm_used, outcome
        return step

    def _read_free_answer(
        self, state: SessionState, context: QuestionContext, outcome: ExtractionOutcome, candidates: list[Candidate]
    ) -> tuple[list[Candidate], str | None]:
        """Lê o texto como resposta à pergunta em tela: sim/não viram candidato para ela confirmar,
        "não sei" é anotado como desconhecido e o que não respondeu fica para o final."""
        texts = self.kb.texts
        question = self.kb.questions[context.question_id]
        cid = question.concept_id
        if question.id not in state.asked:
            state.asked.append(question.id)
        candidates = [c for c in candidates if c.concept_id != cid]
        reading = outcome.answer
        excerpt = scrub(reading.evidence).text[:160] if reading and reading.evidence else outcome.scrubbed_text[:160]
        if reading is not None and reading.value in ("sim", "nao"):
            status = FactStatus.CONFIRMED if reading.value == "sim" else FactStatus.DENIED
            answer = Candidate(candidate_id="a", concept_id=cid, status=status, excerpt=excerpt, origin=reading.origin, kind="resposta")
            return [answer, *candidates], None
        if reading is not None and reading.value == "nao_sei":
            record_fact(
                state,
                concept_id=cid,
                status=FactStatus.UNKNOWN,
                source=FactSource.FREE_TEXT,
                kind=EventKind.ANSWERED,
                question_id=question.id,
            )
            state.answered_count += 1
            self._after_fact_recorded(state, cid, FactStatus.UNKNOWN)
            self._defer(state, cid, excerpt)
            return candidates, texts.free_text_danger_unsure if cid == DANGER_CONCEPT else texts.free_text_noted_unsure
        self._defer(state, cid, "")
        return candidates, texts.free_text_danger_unsure if cid == DANGER_CONCEPT else texts.free_text_deferred

    def _read_free_block(
        self, state: SessionState, context: QuestionContext, outcome: ExtractionOutcome, candidates: list[Candidate]
    ) -> str | None:
        """Lista respondida por escrito: o que ela não mencionou não vira "não" (fica para o final);
        um "não"/"nenhuma" curto equivale a tocar em "Nenhuma dessas"."""
        members = list(context.members)
        mentioned = {c.concept_id for c in candidates} & set(members)
        if not mentioned:
            reading = read_answer_rules(outcome.scrubbed_text)
            if reading is not None and reading.value == "nao" and state.current_question_id == context.question_id:
                self._record_block(state, BlockAnswerInput(type="block_answer", block_id=context.question_id, choice="nenhuma"))
                return None
        for cid in members:
            if cid in mentioned:
                continue
            question = self.kb.questions_by_concept[cid]
            if question.id not in state.asked:
                state.asked.append(question.id)
            self._defer(state, cid, "")
        state.current_block_members = []
        return None if mentioned else self.kb.texts.free_text_deferred

    def _defer(self, state: SessionState, concept_id: str, excerpt: str) -> None:
        if concept_id not in self.kb.questions_by_concept:
            return
        fact = state.facts.get(concept_id)
        if fact is not None and fact.status.is_definite:
            return
        if excerpt or concept_id not in state.deferred:
            state.deferred[concept_id] = excerpt[:160]

    def _remember(self, state: SessionState, context: QuestionContext | None, text: str) -> None:
        if not text.strip():
            return
        state.narrative.append(NarrativeEntry(question_id=context.question_id if context else None, text=text[:NARRATIVE_CHARS]))
        del state.narrative[:-NARRATIVE_MAX]

    def _entry_question(self, question_id: str | None) -> str:
        if question_id in self.kb.blocks:
            return self.kb.blocks[question_id].title
        if question_id in self.kb.questions:
            return self.kb.questions[question_id].text
        return "Relato livre (sem pergunta específica)"

    # ------------------------------------------------------------------ rodada final

    def _final_round(self, state: SessionState) -> Step | None:
        """Antes do resultado: (1) leitura do conjunto das respostas escritas; (2) até
        ``MAX_FINAL_CHECKS`` confirmações do que ficou em aberto e ainda pode mudar o nível."""
        bounds = self.engine.bounds(self._explicit(state))
        if bounds.lower >= self.kb.prism.stop_when_level:
            return None
        if RECONCILE_ENABLED and not state.reconciled and len(state.narrative) >= RECONCILE_MIN_ANSWERS and self.extractor.llm_enabled:
            state.reconciled = True
            step = self._reconcile(state)
            if step is not None:
                return step
        return self._final_check(state, bounds)

    def _reconcile(self, state: SessionState) -> Step | None:
        rejected = {e.concept_id for e in state.events if e.kind == EventKind.TEXT_REJECTED and e.concept_id}
        settled = {cid for cid, f in state.facts.items() if f.status.is_definite or f.status == FactStatus.REFUSED}
        answers = [(self._entry_question(e.question_id), e.text) for e in state.narrative]
        outcome = self.extractor.reconcile(answers, exclude=settled | rejected)
        explicit = state.explicit_statuses()
        candidates = [c for c in outcome.candidates if explicit.get(c.concept_id) != c.status]
        if not candidates:
            return None
        state.pending_candidates = candidates
        state.phase = Phase.CONFIRM
        return Step(state, self._confirm_view(state), self._assess(state), outcome.llm_used, outcome)

    def _final_check(self, state: SessionState, bounds) -> Step | None:
        if state.final_checks >= MAX_FINAL_CHECKS or not state.deferred:
            return None
        explicit = self._explicit(state)
        statuses = bounds.closure.statuses()
        options = []
        for cid, excerpt in state.deferred.items():
            fact = state.facts.get(cid)
            if cid in state.clarified or (fact is not None and (fact.status.is_definite or fact.status == FactStatus.REFUSED)):
                continue
            question = self.kb.questions_by_concept.get(cid)
            if question is None or not self.selector.requirements_met(question, statuses):
                continue
            score = self.selector.score(question, explicit, bounds)
            if score.information <= 0 and score.potential <= 0:
                continue  # já não muda o nível: não incomodar
            options.append(((cid != DANGER_CONCEPT, -score.score), question, excerpt))
        if not options:
            return None
        _, question, excerpt = min(options, key=lambda option: option[0])
        texts = self.kb.texts
        state.final_checks += 1
        state.clarified.append(question.concept_id)
        state.phase = Phase.INTERVIEW
        state.current_question_id = question.id
        state.current_block_members = []
        view = self._question_view(state, question)
        view.intro = texts.final_check_intro
        if excerpt:
            view.context_label, view.context_excerpt = texts.final_check_context, excerpt
        return Step(state, view, self._assess(state))

    def _assess(self, state: SessionState, *, origin: str = "triagem", axis_id: str | None = None) -> Assessment:
        assessment = self.engine.assess(self._explicit(state))
        snapshot(state, assessment, origin=origin, axis_id=axis_id)
        return assessment

    def _after_facts_changed(self, state: SessionState, *, notice: str | None = None) -> Step:
        assessment = self._assess(state)
        if assessment.emergency and not state.emergency_acknowledged:
            return self._enter_emergency(state, assessment=assessment, resume_to=Phase.INTERVIEW)
        return self._next_question(state, assessment=assessment, notice=notice)

    def _enter_emergency(
        self, state: SessionState, *, assessment: Assessment | None = None, resume_to: Phase | None = None
    ) -> Step:
        if state.phase != Phase.EMERGENCY:
            state.resume_phase = resume_to or state.phase
        state.phase = Phase.EMERGENCY
        return Step(state, self._emergency_view(), assessment or self._assess(state))

    def _select(self, state: SessionState) -> Selection:
        return self.selector.select(
            self._explicit(state),
            state.asked,
            ambiguous=state.ambiguous,
            clarified=state.clarified,
            answered_count=state.answered_count,
        )

    def _next_question(
        self,
        state: SessionState,
        *,
        intro: bool = False,
        tips: bool = False,
        notice: str | None = None,
        assessment: Assessment | None = None,
    ) -> Step:
        selection = self._select(state)
        if selection.finished:
            final = self._final_round(state)
            return final if final is not None else self._result(state)
        state.phase = Phase.INTERVIEW
        context_question = None if selection.reason == "restricao_perigo_imediato_primeiro" else self._pending_context_question(state)
        if context_question is not None:
            # Logo após a pergunta de perigo: quem é essa pessoa (tira da entrevista o que não se aplica).
            state.current_question_id = f"{CONTEXT_PREFIX}{context_question.id}"
            state.current_block_members = []
            view = self._context_question_view(state, context_question, intro=intro, tips=tips, notice=notice)
            return Step(state, view, assessment or self._assess(state))
        if selection.block is not None:
            state.current_question_id = selection.block.id
            state.current_block_members = list(selection.block_members)
            view = self._block_view(state, selection.block, selection.block_members, intro=intro, tips=tips, notice=notice)
        else:
            assert selection.question is not None
            state.current_question_id = selection.question.id
            state.current_block_members = []
            view = self._question_view(state, selection.question, intro=intro, tips=tips, notice=notice)
        return Step(state, view, assessment or self._assess(state))

    def _result(
        self,
        state: SessionState,
        *,
        origin: str = "triagem",
        axis_id: str | None = None,
        before: PanoramaSnapshot | None = None,
        corrections: list[str] | tuple[str, ...] = (),
        equivalences: list[str] | tuple[str, ...] = (),
    ) -> Step:
        assessment = self._assess(state, origin=origin, axis_id=axis_id)
        plan = self.planner.plan(
            assessment,
            effective_statuses(assessment),
            signals=frozenset(state.affect_flags),
            now=self.local_now(),
        )
        state.phase = Phase.RESULT
        state.current_question_id = None
        state.current_block_members = []
        can_continue = not self._select(state).finished
        change = None
        if before is not None and axis_id is not None:
            change = self.panorama.change(axis_id, before, self.panorama.snapshot(state, assessment, plan), corrections, equivalences)
        view = self._result_view(state, assessment, plan, can_continue, change=change)
        return Step(state, view, assessment, plan=plan)

    # ================================================================== construção de visões

    def _step_number(self, state: SessionState) -> int:
        if state.phase == Phase.RESULT:
            return 3
        first_done = DANGER_CONCEPT in state.facts or self.kb.prism.first_question_id in state.asked
        if state.phase in (Phase.SAFETY_CHECK, Phase.DEVICE_UNSAFE) or not first_done:
            return 1
        return 2

    def _progress(self, state: SessionState) -> ProgressInfo:
        return ProgressInfo(answered=state.answered_count, step=self._step_number(state), step_labels=list(self.kb.texts.steps_labels))

    def _support_card(self, kind: str | None) -> SupportCard | None:
        if kind is None:
            return None
        response = self.kb.texts.affect_responses.get(kind)
        if response is None:
            return None
        channels = [c for c in _SUPPORT_CHANNELS.get(kind, ["svc_180"]) if self.kb.displayable_service(c)]
        return SupportCard(kind=kind, title=response.title, text=response.text, channel_ids=channels, note=self.kb.texts.affect_note)

    def _take_support(self, state: SessionState) -> SupportCard | None:
        card = self._support_card(state.pending_support)
        state.pending_support = None
        return card

    def _safety_check_view(self) -> SafetyCheckView:
        texts = self.kb.texts
        return SafetyCheckView(
            title=texts.safety_check_title,
            text=texts.safety_check_text,
            options=[OptionView(id=o.id, label=o.label) for o in texts.safety_check_options],
            privacy_tips=list(texts.privacy_tips),
        )

    def _device_unsafe_view(self) -> DeviceUnsafeView:
        texts = self.kb.texts
        return DeviceUnsafeView(
            title=texts.device_unsafe_title,
            text=texts.device_unsafe_text,
            tips=list(texts.privacy_tips),
            continue_label=texts.device_unsafe_continue,
        )

    def _emergency_view(self) -> EmergencyView:
        texts = self.kb.texts
        return EmergencyView(
            title=texts.emergency_title,
            steps=list(texts.emergency_steps),
            resume_label=texts.emergency_resume,
            can_resume=True,
        )

    def _acknowledgement(self, state: SessionState) -> str | None:
        if not state.pending_ack:
            return None
        acks = self.kb.texts.acknowledgements
        state.ack_index += 1
        state.pending_ack = False
        return acks[(state.ack_index - 1) % len(acks)]

    def _emergency_hint(self, state: SessionState) -> bool:
        danger = state.facts.get(DANGER_CONCEPT)
        uncertain = danger is not None and danger.status in (FactStatus.UNKNOWN, FactStatus.REFUSED)
        open_question = DANGER_CONCEPT in state.deferred and (danger is None or not danger.status.is_definite)
        return state.emergency_signal or uncertain or open_question

    def _question_view(
        self, state: SessionState, question: Question, *, intro: bool = False, tips: bool = False, notice: str | None = None
    ) -> QuestionView:
        texts = self.kb.texts
        return QuestionView(
            question_id=question.id,
            mode="single",
            text=question.text,
            help=question.help,
            options=[OptionView(id=o.id, label=o.label) for o in question.options],
            allow_free_text=self.extractor.available,
            free_text_prompt=texts.free_text_prompt,
            intro=texts.interview_intro if intro else None,
            acknowledgement=self._acknowledgement(state),
            notice=notice,
            privacy_tips=list(texts.privacy_tips) if tips else [],
            emergency_hint=self._emergency_hint(state),
            progress=self._progress(state),
            can_finish=state.answered_count > 0 or bool(state.asked),
            support=self._take_support(state),
        )

    def _block_view(
        self,
        state: SessionState,
        block: QuestionBlock,
        pending: tuple[str, ...],
        *,
        intro: bool = False,
        tips: bool = False,
        notice: str | None = None,
    ) -> QuestionView:
        texts = self.kb.texts
        labels = {m.concept_id: m.label for m in block.members}
        return QuestionView(
            question_id=block.id,
            mode="multi",
            text=block.title,
            help=block.help,
            options=[],
            items=[OptionView(id=cid, label=labels[cid]) for cid in pending],
            none_label=texts.block_none,
            refuse_label=texts.block_refuse,
            allow_free_text=self.extractor.available,
            free_text_prompt=texts.free_text_prompt,
            intro=texts.interview_intro if intro else None,
            acknowledgement=self._acknowledgement(state),
            notice=notice,
            privacy_tips=list(texts.privacy_tips) if tips else [],
            emergency_hint=self._emergency_hint(state),
            progress=self._progress(state),
            can_finish=state.answered_count > 0 or bool(state.asked),
            support=self._take_support(state),
        )

    def _confirm_view(self, state: SessionState, *, notice: str | None = None) -> ConfirmView:
        texts = self.kb.texts
        candidates = [
            CandidateView(
                candidate_id=c.candidate_id,
                concept_id=c.concept_id,
                label=self.kb.concepts[c.concept_id].label_simple,
                status=c.status,
                excerpt=c.excerpt,
                confirmable=c.status in (FactStatus.CONFIRMED, FactStatus.DENIED),
                kind=c.kind if c.kind in _CANDIDATE_KINDS else "explicito",  # type: ignore[arg-type]
                question_text=self.kb.questions_by_concept[c.concept_id].text
                if c.kind == "resposta" and c.concept_id in self.kb.questions_by_concept
                else None,
            )
            for c in state.pending_candidates
        ]
        reconcile = bool(state.pending_candidates) and all(c.kind == "conjunto" for c in state.pending_candidates)
        uncertain_note = texts.confirm_ambiguous_note if any(not c.confirmable for c in candidates) else None
        danger_candidate = any(
            c.concept_id == DANGER_CONCEPT and c.status == FactStatus.CONFIRMED for c in state.pending_candidates
        )
        return ConfirmView(
            intro=texts.reconcile_intro if reconcile else texts.confirm_intro,
            candidates=candidates,
            notice=uncertain_note or notice,
            emergency_hint=state.emergency_signal or danger_candidate,
            support=self._take_support(state),
        )

    def _result_view(
        self, state: SessionState, assessment: Assessment, plan: ActionPlan, can_continue: bool, *, change=None
    ) -> ResultView:
        texts = self.kb.texts
        if assessment.level is None:
            level_block = LevelBlock(
                level=None, key=None, name="Avaliação incompleta", headline=texts.result_null_headline, interpretation=None
            )
        else:
            spec = self.kb.levels[assessment.level]
            level_block = LevelBlock(
                level=spec.level, key=spec.key, name=spec.name, headline=spec.headline, interpretation=spec.interpretation
            )
        upper_name = self.kb.levels[assessment.upper].name if assessment.upper > assessment.lower else None

        reviews = []
        for concept_id, fact in sorted(
            state.facts.items(), key=lambda item: self.kb.questions_by_concept[item[0]].fonar_order
        ):
            question = self.kb.questions_by_concept[concept_id]
            reviews.append(
                FactReview(
                    concept_id=concept_id,
                    label=self.kb.concepts[concept_id].label_simple,
                    status=fact.status,
                    question_id=question.id,
                    options=[OptionView(id=o.id, label=o.label) for o in question.options],
                )
            )

        source_ids: list[str] = []
        for group in (
            [s for r in assessment.decisive_rules for s in r.source_ids],
            [s for r in assessment.increasing + assessment.protective for s in r.source_ids],
            [s for a in plan.top_actions + plan.more_actions for s in self.kb.actions[a.action_id].source_ids],
        ):
            source_ids.extend(s for s in group if s not in source_ids)
        sources = [
            SourceRef(id=s, title=self.kb.sources[s].title, url=self.kb.sources[s].url, verification=self.kb.sources[s].verification)
            for s in source_ids
        ]

        decisive = [c.label for c in assessment.counterfactuals if c.decisive]
        if not decisive and assessment.lower >= 2:
            decisive = [r.label for r in assessment.increasing[:2]]

        support = self._take_support(state) or (self._support_card("autolesao") if "autolesao" in state.affect_flags else None)

        label = self.kb.label
        rule_state = {"T": "aplicada", "U": "possivel", "F": "descartada"}
        rules = [
            RuleNode(
                rule_id=r.rule_id,
                level=r.level,
                title=r.title,
                explanation=r.explanation,
                state="contexto" if r.awaiting else rule_state[r.value],  # type: ignore[arg-type]
                supporting=[label(c) for c in r.supporting],
                pending=[label(c) for c in r.pending],
                awaiting=[label(c) for c in r.awaiting],
                scoped=r.scoped,
            )
            for r in sorted(assessment.rules, key=lambda r: (-r.level, r.rule_id))
        ]
        providers = {s.service_id: s for s in [*plan.services, *plan.mandatory_channels]}
        needs = [
            NeedView(
                need_id=n.need_id,
                label=n.label,
                covered_by=[
                    NeedProvider(service_id=s.service_id, name=s.name.split("—")[0].strip(), open_now=True if s.is_24h else s.open_now)
                    for s in providers.values()
                    if n.need_id in s.covers or s.service_id == n.mandatory_channel_id
                ],
            )
            for n in plan.needs
        ]
        return ResultView(
            level=level_block,
            lower=assessment.lower,
            upper=assessment.upper,
            upper_name=upper_name,
            sufficiency=assessment.sufficiency,
            sufficiency_text=texts.sufficiency_texts[assessment.sufficiency.value],
            summary=assessment.summary,
            increasing=assessment.increasing,
            protective=assessment.protective,
            denied_severe=assessment.denied_severe,
            vulnerabilities=assessment.vulnerabilities,
            pending=assessment.pending,
            top_actions=plan.top_actions,
            more_actions=plan.more_actions,
            services=plan.services,
            unmet_needs=plan.unmet_needs,
            emergency=assessment.emergency or assessment.level == 4,
            can_continue=can_continue,
            facts_review=reviews,
            disclaimer=texts.result_disclaimer,
            sources=sources,
            decisive_factors=decisive,
            professional_summary=build_professional_summary(self.kb, state, assessment) if state.facts else None,
            support=support,
            progress=self._progress(state),
            level_scale=[LevelStep(level=n, name=self.kb.levels[n].name) for n in sorted(self.kb.levels)],
            rules=rules,
            counterfactuals=[
                CounterfactualView(label=c.label, level_without=c.level_without, decisive=c.decisive) for c in assessment.counterfactuals
            ],
            timeline=[
                TimelinePoint(
                    turn=p.turn,
                    lower=p.lower,
                    upper=p.upper,
                    level=p.level,
                    origin=p.origin,
                    axis_title=self.kb.panorama.axes[p.axis_id].title if p.axis_id in self.kb.panorama.axes else None,
                )
                for p in state.timeline
            ],
            needs=needs,
            panorama=self.panorama.build(state, assessment, plan, change=change),
        )

    def _render_current(self, state: SessionState) -> Step:
        if state.phase == Phase.SAFETY_CHECK:
            return Step(state, self._safety_check_view())
        if state.phase == Phase.DEVICE_UNSAFE:
            return Step(state, self._device_unsafe_view())
        if state.phase == Phase.CONFIRM and state.pending_candidates:
            return Step(state, self._confirm_view(state), self._assess(state))
        if state.phase == Phase.EMERGENCY:
            return Step(state, self._emergency_view(), self._assess(state))
        if state.phase == Phase.RESULT:
            return self._result(state)
        if state.current_question_id and state.current_question_id.startswith(CONTEXT_PREFIX):
            variable = self.kb.panorama.variables.get(state.current_question_id.removeprefix(CONTEXT_PREFIX))
            if variable is not None:
                return Step(state, self._context_question_view(state, variable), self._assess(state))
        if state.current_question_id in self.kb.blocks and state.current_block_members:
            block = self.kb.blocks[state.current_question_id]
            return Step(state, self._block_view(state, block, tuple(state.current_block_members)), self._assess(state))
        if state.current_question_id in self.kb.questions:
            question = self.kb.questions[state.current_question_id]
            return Step(state, self._question_view(state, question), self._assess(state))
        return self._next_question(state)

    # ================================================================== resposta + SHIELD

    def _build_help_channels(self, affect_flags: list[str]) -> list[HelpChannel]:
        ids = list(self.kb.safety.required_channel_ids)
        if self.kb.displayable_service("svc_192"):
            ids.append("svc_192")
        if "autolesao" in affect_flags and self.kb.displayable_service("svc_cvv_188"):
            ids.insert(1, "svc_cvv_188")
        channels = []
        for service_id in ids:
            service = self.kb.displayable_service(service_id)
            if service is None or not service.contact.phone:
                continue
            kind, description = _HELP_DESCRIPTIONS.get(service.type, ("orientacao", service.name))
            channels.append(
                HelpChannel(
                    id=service_id,
                    label=service.name,
                    phone=service.contact.phone,
                    href=f"tel:{service.contact.phone}",
                    description=description,
                    kind=kind,  # type: ignore[arg-type]
                )
            )
        return channels

    def _meta(self, state: SessionState | None, safety_status: str, llm_used: bool) -> ResponseMeta:
        return ResponseMeta(
            demo_only=True,
            schema_version=SCHEMA_VERSION,
            knowledge_version=self.kb.version,
            knowledge_hash=self.kb.content_hash,
            safety_status=safety_status,  # type: ignore[arg-type]
            llm_used=llm_used,
            turn=state.turn if state else 0,
        )

    def _respond(self, step: Step) -> TurnOutcome:
        token = self.codec.encode(step.state)
        help_channels = self._build_help_channels(step.state.affect_flags)
        response = TurnResponse(
            state_token=token, view=step.view, help=help_channels, meta=self._meta(step.state, "allow", step.llm_used)
        )
        decision = self.verifier.verify(response, assessment=step.assessment, state=step.state)
        if decision.status != "allow":
            logger.warning("shield_block view=%s reasons=%s", step.view.kind, ",".join(decision.reason_codes))
            fallback = self.fallback_response(token)
            fallback.meta = self._meta(step.state, "fallback", step.llm_used)
            return TurnOutcome(fallback, decision, step)
        return TurnOutcome(response, decision, step)
