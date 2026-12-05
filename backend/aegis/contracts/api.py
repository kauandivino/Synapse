"""Contrato HTTP entre a interface e o orquestrador.

Entradas e visões são uniões discriminadas: a interface renderiza por ``view.kind``
e o servidor valida cada entrada pelo campo ``type``.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from .assessment import PendingItem, ReasonItem
from .common import FactStatus, Sufficiency
from .plan import ActionItem, ServiceView, UnmetNeed


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- entradas


class SafetyAnswerInput(_In):
    type: Literal["safety_answer"]
    answer: Literal["sim", "nao_sei", "nao"]


class ContinueUnsafeInput(_In):
    type: Literal["continue_anyway"]


class AnswerInput(_In):
    type: Literal["answer"]
    question_id: str = Field(max_length=64)
    option_id: str = Field(max_length=32)


class SkipInput(_In):
    type: Literal["skip"]
    question_id: str = Field(max_length=64)


class BlockAnswerInput(_In):
    """Resposta a uma lista de marcação: itens marcados = sim; demais = não (choice 'selecionados')."""

    type: Literal["block_answer"]
    block_id: str = Field(max_length=64)
    choice: Literal["selecionados", "nenhuma", "prefiro_nao"]
    selected: list[str] = Field(default_factory=list, max_length=12)


class FreeTextInput(_In):
    type: Literal["free_text"]
    text: str = Field(min_length=1, max_length=6000)


class CandidateDecision(_In):
    candidate_id: str = Field(max_length=32)
    accept: bool


class ConfirmInput(_In):
    type: Literal["confirm"]
    decisions: list[CandidateDecision] = Field(max_length=40)


class FinishInput(_In):
    type: Literal["finish"]


class ContinueInterviewInput(_In):
    type: Literal["continue_interview"]


class CorrectInput(_In):
    type: Literal["correct"]
    concept_id: str = Field(max_length=64)
    option_id: str = Field(max_length=32)


class EmergencyInput(_In):
    type: Literal["emergency"]


class ContextAnswerInput(_In):
    variable_id: str = Field(max_length=48)
    values: list[str] = Field(default_factory=list, max_length=12)
    none: bool = False
    refused: bool = False


class PersonInput(_In):
    kind: str = Field(max_length=32)
    roles: list[str] = Field(default_factory=list, max_length=5)


class DeepenInput(_In):
    """Aprofundamento de um eixo na análise completa: respostas por id de opção, nunca texto livre."""

    type: Literal["deepen"]
    axis_id: str = Field(max_length=32)
    answers: list[ContextAnswerInput] = Field(default_factory=list, max_length=40)
    people: list[PersonInput] | None = Field(default=None, max_length=12)


class ResumeInput(_In):
    type: Literal["resume"]


TurnInput = Annotated[
    SafetyAnswerInput | ContinueUnsafeInput | AnswerInput | SkipInput | BlockAnswerInput | FreeTextInput | ConfirmInput | FinishInput | ContinueInterviewInput | CorrectInput | EmergencyInput | ResumeInput | DeepenInput,
    Field(discriminator="type"),
]


class TurnRequest(_In):
    state_token: str = Field(min_length=10, max_length=65536)
    input: TurnInput


# ---------------------------------------------------------------- visões


class OptionView(BaseModel):
    id: str
    label: str


class HelpChannel(BaseModel):
    id: str
    label: str
    phone: str
    href: str
    description: str
    kind: Literal["emergencia", "orientacao", "saude", "apoio"]


class ProgressInfo(BaseModel):
    answered: int
    step: int = 1  # 1 Segurança · 2 Sua situação · 3 Seu plano
    step_labels: list[str] = Field(default_factory=list)


class SupportCard(BaseModel):
    """Acolhimento adaptado ao que a mulher escreveu. Nunca altera a avaliação de risco."""

    kind: str
    title: str
    text: str
    channel_ids: list[str]
    note: str


class SafetyCheckView(BaseModel):
    kind: Literal["safety_check"] = "safety_check"
    title: str
    text: str
    options: list[OptionView]
    privacy_tips: list[str]


class DeviceUnsafeView(BaseModel):
    kind: Literal["device_unsafe"] = "device_unsafe"
    title: str
    text: str
    tips: list[str]
    continue_label: str


class QuestionView(BaseModel):
    kind: Literal["question"] = "question"
    question_id: str
    mode: Literal["single", "multi"] = "single"
    text: str
    help: str | None
    options: list[OptionView]
    items: list[OptionView] = Field(default_factory=list)
    none_label: str | None = None
    refuse_label: str | None = None
    allow_free_text: bool
    free_text_prompt: str
    intro: str | None
    acknowledgement: str | None
    notice: str | None
    privacy_tips: list[str]
    emergency_hint: bool
    progress: ProgressInfo
    can_finish: bool
    support: SupportCard | None = None
    # Confirmação final de um ponto que ficou em aberto: o que ela escreveu antes, nas palavras dela.
    context_label: str | None = None
    context_excerpt: str | None = None


class CandidateView(BaseModel):
    candidate_id: str
    concept_id: str
    label: str
    status: FactStatus
    excerpt: str
    confirmable: bool
    kind: Literal["resposta", "explicito", "implicito", "conjunto", "regra"] = "explicito"
    question_text: str | None = None


class ConfirmView(BaseModel):
    kind: Literal["confirm"] = "confirm"
    intro: str
    candidates: list[CandidateView]
    notice: str | None
    emergency_hint: bool
    support: SupportCard | None = None


class FactReview(BaseModel):
    concept_id: str
    label: str
    status: FactStatus
    question_id: str
    options: list[OptionView]


class LevelBlock(BaseModel):
    level: int | None
    key: str | None
    name: str
    headline: str
    interpretation: str | None


class SourceRef(BaseModel):
    id: str
    title: str
    url: str | None
    verification: str


class SummaryItem(BaseModel):
    label: str
    answer: str


class SummarySection(BaseModel):
    title: str
    items: list[SummaryItem]


class ProfessionalSummary(BaseModel):
    """Resumo para mostrar no atendimento, organizado pelos blocos do FONAR. Não é gravado nem enviado."""

    title: str
    intro: str
    level_text: str
    sections: list[SummarySection]


class LevelStep(BaseModel):
    level: int
    name: str


class RuleNode(BaseModel):
    """Regra do CORE como aparece no painel: o que a sustenta (respostas dela) e o que falta."""

    rule_id: str
    level: int
    title: str
    explanation: str
    state: Literal["aplicada", "possivel", "descartada", "contexto"]
    supporting: list[str]
    pending: list[str]
    awaiting: list[str] = Field(default_factory=list)  # contexto que a regra espera (estado "contexto")
    scoped: bool = False


class CounterfactualView(BaseModel):
    label: str
    level_without: int
    decisive: bool


class TimelinePoint(BaseModel):
    turn: int
    lower: int
    upper: int
    level: int | None
    origin: Literal["triagem", "aprofundamento"] = "triagem"
    axis_title: str | None = None


class NeedProvider(BaseModel):
    service_id: str
    name: str
    open_now: bool | None = None


class NeedView(BaseModel):
    need_id: str
    label: str
    covered_by: list[NeedProvider]  # serviços indicados e canais obrigatórios que atendem esta necessidade


# ---------------------------------------------------------------- PANORAMA (análise completa)


class ChangeItem(BaseModel):
    kind: Literal[
        "nivel", "faixa", "nao_se_aplica", "regra", "padrao", "direito", "forma", "acao", "correcao", "equivalencia", "conflito", "nenhuma"
    ]
    text: str


class ChangeView(BaseModel):
    """O que mudou com o último aprofundamento: nível, faixa, regras, conexões, direitos e plano."""

    title: str
    axis_id: str
    lower_before: int
    lower_after: int
    upper_before: int
    upper_after: int
    level_before: int | None
    level_after: int | None
    items: list[ChangeItem]


class AxisStatusView(BaseModel):
    axis_id: str
    kicker: str
    title: str
    section: str
    answered: int
    total: int
    suggested: bool
    reasons: list[str]
    known: list[str]  # o que já se sabe neste eixo (rótulos curtos)


class ContextAnswerView(BaseModel):
    variable_id: str
    values: list[str]
    none: bool
    refused: bool


class FormView(BaseModel):
    form_id: str
    title: str
    law_ref: str
    definition: str
    named: str
    crime_note: str | None
    behaviors: list[str]
    present: bool


class PatternMemberView(BaseModel):
    id: str
    label: str
    axis_id: str
    expected: Literal["confirmed", "denied"]
    status: Literal["confirmed", "denied", "unknown"]
    matches: bool


class PatternView(BaseModel):
    pattern_id: str
    title: str
    tone: Literal["risco", "cuidado", "forca"]
    state: Literal["presente", "sinais"]
    meaning: str
    why: str
    plan_hint: str
    matched: int
    min: int
    members: list[PatternMemberView]
    axes: list[str]
    source_ids: list[str]


class LegalRightView(BaseModel):
    right_id: str
    text: str
    short: str
    icon: str
    kind: Literal["pedir", "saber"]
    ref: str
    state: Literal["vale", "pode_valer"]


class LegalView(BaseModel):
    frame_id: str
    title: str
    law: str
    summary: str
    state: Literal["vale", "pode_valer"]
    rights: list[LegalRightView]
    source_ids: list[str]


class StrengthView(BaseModel):
    strength_id: str
    label: str
    detail: str


class PersonView(BaseModel):
    pid: str
    kind: str
    kind_label: str
    roles: list[str]
    role_labels: list[str]
    label: str


class EcomapView(BaseModel):
    main_label: str | None  # quem causa o mal (vínculo), se ela contou
    main_lives_with: bool | None
    people: list[PersonView]


class ConstellationNode(BaseModel):
    id: str
    label: str
    axis_id: str
    kind: Literal["fator", "contexto", "falta"]


class ConstellationLink(BaseModel):
    pattern_id: str
    source: str
    target: str


class AxisRef(BaseModel):
    axis_id: str
    title: str


class ConstellationView(BaseModel):
    axes: list[AxisRef]
    nodes: list[ConstellationNode]
    links: list[ConstellationLink]


class PlanPathView(BaseModel):
    path: Literal["ficar", "sair", "ambos"]
    title: str
    action_ids: list[str]
    first: bool


class PanoramaView(BaseModel):
    intro: str
    story: list[str]
    change: ChangeView | None = None
    axes: list[AxisStatusView]
    answers: list[ContextAnswerView]
    facts: dict[str, FactStatus]  # status efetivo dos fatores do FONAR (para pré-preencher o aprofundamento)
    hidden: list[str]  # variáveis que não se aplicam pelo que ela já contou
    forms: list[FormView]
    patterns: list[PatternView]
    legal: list[LegalView]
    legal_disclaimer: str
    strengths: list[StrengthView]
    ecomap: EcomapView
    constellation: ConstellationView
    paths: list[PlanPathView]
    not_applicable: list[str]
    awaiting_note: str | None = None
    people_hint: str
    locked_hint: str


class ResultView(BaseModel):
    kind: Literal["result"] = "result"
    level: LevelBlock
    lower: int
    upper: int
    upper_name: str | None
    sufficiency: Sufficiency
    sufficiency_text: str
    summary: str
    increasing: list[ReasonItem]
    protective: list[ReasonItem]
    denied_severe: list[ReasonItem]
    vulnerabilities: list[ReasonItem]
    pending: list[PendingItem]
    top_actions: list[ActionItem]
    more_actions: list[ActionItem]
    services: list[ServiceView]
    unmet_needs: list[UnmetNeed]
    emergency: bool
    can_continue: bool
    facts_review: list[FactReview]
    disclaimer: str
    sources: list[SourceRef]
    decisive_factors: list[str] = Field(default_factory=list)
    professional_summary: ProfessionalSummary | None = None
    support: SupportCard | None = None
    progress: ProgressInfo | None = None
    # Painel completo (segunda camada, aberto só se ela quiser): tudo já calculado pelo CORE, SAFEGRAPH e SENTINEL.
    level_scale: list[LevelStep] = Field(default_factory=list)
    rules: list[RuleNode] = Field(default_factory=list)
    counterfactuals: list[CounterfactualView] = Field(default_factory=list)
    timeline: list[TimelinePoint] = Field(default_factory=list)
    needs: list[NeedView] = Field(default_factory=list)
    panorama: PanoramaView | None = None


class EmergencyView(BaseModel):
    kind: Literal["emergency"] = "emergency"
    title: str
    steps: list[str]
    resume_label: str
    can_resume: bool


class FallbackView(BaseModel):
    kind: Literal["fallback"] = "fallback"
    title: str
    text: str


class ExpiredView(BaseModel):
    kind: Literal["expired"] = "expired"
    title: str
    text: str


TurnView = Annotated[
    SafetyCheckView | DeviceUnsafeView | QuestionView | ConfirmView | ResultView | EmergencyView | FallbackView | ExpiredView,
    Field(discriminator="kind"),
]


class ResponseMeta(BaseModel):
    demo_only: bool
    schema_version: str
    knowledge_version: str
    knowledge_hash: str
    safety_status: Literal["allow", "fallback"]
    llm_used: bool
    turn: int


class TurnResponse(BaseModel):
    state_token: str | None
    view: TurnView
    help: list[HelpChannel]
    meta: ResponseMeta
