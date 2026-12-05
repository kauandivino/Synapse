"""Esquemas da base de conhecimento (arquivos em ``knowledge/``).

Todos os modelos rejeitam campos desconhecidos: um erro de digitação no JSON
falha na carga, nunca em produção silenciosamente.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import FactStatus, Tier


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Exclusion(_Strict):
    item: str
    reason: str


class Manifest(_Strict):
    knowledge_version: str
    status: str
    updated_at: date
    maintainers: str
    files: list[str]
    principles: list[str]
    deliberate_exclusions: list[Exclusion]


class Source(_Strict):
    id: str
    kind: Literal["documento_oficial", "instrumento", "norma", "literatura", "servico"]
    title: str
    citation: str | None = None
    url: str | None = None
    identifiers: dict[str, str] = Field(default_factory=dict)
    verification: Literal["verificado", "referencia_pre_projeto", "pendente"]
    verification_note: str | None = None
    verified_at: date | None = None


class Concept(_Strict):
    id: str
    label: str
    label_simple: str
    why: str | None = None
    tier: Tier
    domain: str
    fonar_ref: str | None = None
    complementary: bool = False
    source_ids: list[str]
    extraction_hint: str | None = None
    sensitive: bool = False

    @property
    def extractable(self) -> bool:
        return self.extraction_hint is not None


class AnswerOption(_Strict):
    id: str
    label: str
    status: FactStatus


class Requirement(_Strict):
    concept_id: str
    status_in: list[FactStatus]


class NeedsRelevance(_Strict):
    min_level: int = Field(ge=1, le=4)
    value: float = Field(gt=0, le=3)


class Question(_Strict):
    id: str
    concept_id: str
    text: str
    help: str | None = None
    options: list[AnswerOption]
    burden: int = Field(ge=1, le=3)
    effort: int = Field(ge=1, le=2)
    fonar_order: int
    phase: Literal["seguranca", "entrevista"] = "entrevista"
    requires: list[Requirement] = Field(default_factory=list)
    needs_relevance: NeedsRelevance | None = None

    def option(self, option_id: str) -> AnswerOption | None:
        return next((o for o in self.options if o.id == option_id), None)

    def option_for_status(self, status: FactStatus) -> AnswerOption | None:
        return next((o for o in self.options if o.status == status), None)


class BlockMember(_Strict):
    concept_id: str
    label: str


class QuestionBlock(_Strict):
    """Lista de marcação (como no FONAR): marcado = sim; não marcado após confirmar = não."""

    id: str
    title: str
    help: str | None = None
    members: list[BlockMember] = Field(min_length=2)
    burden: int = Field(ge=1, le=3)
    effort: int = Field(ge=1, le=3)
    fonar_order: int
    requires: list[Requirement] = Field(default_factory=list)
    needs_relevance: NeedsRelevance | None = None

    @property
    def concept_ids(self) -> list[str]:
        return [m.concept_id for m in self.members]


class Rule(_Strict):
    id: str
    version: str
    level: int = Field(ge=2, le=4)
    title: str
    explanation: str
    rationale: str
    condition: Any
    source_ids: list[str]
    review_status: str


class RuleSet(_Strict):
    rules_version: str
    review_status: str
    semantics: str
    rules: list[Rule]


class Axiom(_Strict):
    id: str
    if_concept: str
    if_status: FactStatus
    then_concept: str
    then_status: FactStatus
    note: str | None = None


class LevelSpec(_Strict):
    level: int = Field(ge=1, le=4)
    key: str
    name: str
    interpretation: str
    minimum_response: str
    mandatory_categories: list[str]
    headline: str
    fonar_mapping_hypothesis: str
    source_ids: list[str]


class Action(_Strict):
    id: str
    category: str
    levels: list[int]
    priority: dict[str, int]
    title: str
    body: str
    steps: list[str] = Field(default_factory=list)
    when: Any | None = None
    need_id: str | None = None
    channel_id: str | None = None
    # Caminho do plano (PANORAMA): ficar mais segura onde está, se afastar com segurança, ou ambos.
    path: Literal["ficar", "sair", "ambos"] = "ambos"
    source_ids: list[str]
    review_status: str

    def priority_for(self, level: int) -> int:
        return self.priority.get(str(level), 99)


class Need(_Strict):
    id: str
    label: str
    description: str
    trigger: Any
    weight: float = Field(gt=0)
    mandatory_channel_id: str | None = None


class Contact(_Strict):
    phone: str | None = None
    whatsapp: str | None = None
    address: str | None = None
    website: str | None = None


class ScheduleWindow(_Strict):
    """Janela semanal de atendimento. days: 0=segunda … 6=domingo. close < open atravessa a meia-noite."""

    days: list[int] = Field(min_length=1)
    open: str = Field(pattern=r"^\d{2}:\d{2}$")
    close: str = Field(pattern=r"^\d{2}:\d{2}$")


class ServiceRecord(_Strict):
    service_id: str
    name: str
    type: str
    scope: Literal["nacional", "estadual", "municipal"]
    municipality: str | None = None
    capabilities: list[str]
    channels: list[Literal["telefone", "presencial", "whatsapp", "online"]]
    contact: Contact
    hours: str | None = None
    is_24h: bool = False
    accessibility: list[str] = Field(default_factory=list)
    access_cost: float = Field(gt=0)
    source_ids: list[str] = Field(default_factory=list)
    source_url: str | None = None
    verified_at: date | None = None
    verification_status: Literal["verificado", "pendente", "rejeitado"]
    verification_note: str | None = None
    availability_status: Literal["desconhecida"] = "desconhecida"
    confidential: bool = False
    schedule: list[ScheduleWindow] | None = None
    schedule_confidence: Literal["publicado", "parcial", "desconhecido"] = "desconhecido"

    @property
    def displayable(self) -> bool:
        return self.verification_status == "verificado" and not self.confidential

    @property
    def remote(self) -> bool:
        return any(c in ("telefone", "whatsapp", "online") for c in self.channels)


class ServiceCatalog(_Strict):
    catalog_version: str
    municipality_scope: str
    curation_policy: str
    channel_semantics: str | None = None
    schedule_semantics: str | None = None
    services: list[ServiceRecord]


class ChoiceText(_Strict):
    id: str
    label: str


class AffectResponse(_Strict):
    title: str
    text: str


class PanoramaTexts(_Strict):
    """Modelos de frase do PANORAMA (história em poucas palavras, 'o que mudou', motivos e caminhos)."""

    intro: str
    story_vinculo: str
    story_coabita: str
    story_forms: str
    story_no_forms: str
    story_level: str
    story_level_none: str
    story_patterns: str
    story_strengths: str
    story_next: str
    change_title: str
    change_level_up: str
    change_level_down: str
    change_range: str
    change_not_applicable: str
    change_rule: str
    change_pattern: str
    change_frame: str
    change_form: str
    change_action: str
    change_correction: str
    change_equivalence: str
    change_conflict: str
    change_none: str
    reason_level: str
    reason_rights: str
    reason_plan: str
    reason_rules: str
    legal_disclaimer: str
    path_ficar: str
    path_sair: str
    path_ambos: str
    people_hint: str
    locked_hint: str
    awaiting_rules: str


class Texts(_Strict):
    demo_banner: str
    welcome_title: str
    welcome_body: str
    safety_check_title: str
    safety_check_text: str
    safety_check_options: list[ChoiceText]
    privacy_tips: list[str]
    device_unsafe_title: str
    device_unsafe_text: str
    device_unsafe_continue: str
    interview_intro: str
    free_text_prompt: str
    free_text_none_found: str
    free_text_unavailable: str
    confirm_intro: str
    confirm_ambiguous_note: str
    free_text_noted_unsure: str
    free_text_danger_unsure: str
    free_text_deferred: str
    reconcile_intro: str
    final_check_intro: str
    final_check_context: str
    acknowledgements: list[str]
    emergency_title: str
    emergency_steps: list[str]
    emergency_resume: str
    emergency_hint: str
    result_null_headline: str
    sufficiency_texts: dict[str, str]
    result_disclaimer: str
    call_log_warning: str
    fallback_title: str
    fallback_text: str
    expired_title: str
    expired_text: str
    unmet_need_fallback: str
    steps_labels: list[str]
    block_none: str
    block_refuse: str
    affect_note: str
    affect_responses: dict[str, AffectResponse]
    professional_summary_title: str
    professional_summary_intro: str
    panorama: PanoramaTexts


# ---------------------------------------------------------------- PANORAMA (contexto em oito eixos)

Role = Literal["N", "E", "P", "C"]  # nível · enquadramento legal · plano · compreensão/tom


class AxisSpec(_Strict):
    id: str
    order: int
    kicker: str
    title: str
    intro: str
    content_warning: str | None = None
    section: str  # seção do painel enriquecida por este eixo
    people: bool = False  # eixo com o mapa de pessoas (ecomapa)


class ContextOption(_Strict):
    id: str
    label: str
    concept_id: str | None = None  # em listas: marcar confirma este fator do FONAR
    forms: list[str] = Field(default_factory=list)  # formas de violência (Lei Maria da Penha, art. 7º)
    refusal: bool = False  # "Prefiro não dizer": registra recusa, nunca vira valor
    signal: str | None = None  # sinal de acolhimento (AFFECT): adapta o cuidado, nunca entra no CORE
    story: str | None = None  # trecho usado na história em poucas palavras


class ContextVariable(_Strict):
    id: str
    axis: str
    kind: Literal["single", "multi", "fact"]
    question: str
    label: str
    help: str | None = None
    options: list[ContextOption] = Field(default_factory=list)
    none_label: str | None = None  # listas: "Nada disso" (nega só os itens de contexto, nunca fatores do FONAR)
    concept_id: str | None = None  # kind == "fact": fator do FONAR respondido aqui
    roles: list[Role] = Field(min_length=1)
    source_ids: list[str] = Field(default_factory=list)
    sensitive: bool = False
    show_if: Any | None = None  # condição positiva; a pergunta some só se for falsa
    triage: bool = False  # também perguntada na triagem rápida
    max_selected: int | None = Field(default=None, ge=1)


class PeopleFilter(_Strict):
    roles: list[str] = Field(min_length=1)
    kinds: list[str] = Field(default_factory=list)


class AtomSpec(_Strict):
    """Átomo de contexto derivado de uma resposta (ou do mapa de pessoas). Valor: confirmado, negado ou desconhecido."""

    id: str
    axis: str
    label: str
    variable: str | None = None
    values: list[str] = Field(default_factory=list)
    people: PeopleFilter | None = None
    forms: list[str] = Field(default_factory=list)


class FormSpec(_Strict):
    id: str
    title: str
    law_ref: str
    definition: str
    named: str
    crime_note: str | None = None
    source_ids: list[str]


class StrengthSpec(_Strict):
    id: str
    label: str
    detail: str
    when: Any


class PersonKind(_Strict):
    id: str
    label: str
    child: bool = False


class PersonRole(_Strict):
    id: str
    label: str
    tone: Literal["ajuda", "risco", "machuca", "neutro"]


class ContextSpec(_Strict):
    context_version: str
    review_status: str
    semantics: str
    max_people: int = Field(ge=1, le=20)
    axes: list[AxisSpec]
    variables: list[ContextVariable]
    atoms: list[AtomSpec]
    forms: list[FormSpec]
    strengths: list[StrengthSpec]
    person_kinds: list[PersonKind]
    person_roles: list[PersonRole]


class PatternMember(_Strict):
    id: str
    status: Literal["confirmed", "denied"] = "confirmed"


class ConnectionPattern(_Strict):
    """Conexão entre eixos: explica e orienta o plano; nunca muda o nível."""

    id: str
    title: str
    tone: Literal["risco", "cuidado", "forca"]
    meaning: str
    why: str
    plan_hint: str
    min: int = Field(ge=1)
    members: list[PatternMember] = Field(min_length=1)
    requires: list[PatternMember] = Field(default_factory=list)
    frame_ids: list[str] = Field(default_factory=list)
    source_ids: list[str]


class PatternSet(_Strict):
    patterns_version: str
    review_status: str
    semantics: str
    patterns: list[ConnectionPattern]


RightIcon = Literal[
    "protecao", "casa", "filhos", "justica", "dinheiro", "trabalho", "escola", "saude", "documento", "alerta", "pessoa", "celular"
]


class LegalRight(_Strict):
    id: str
    text: str
    short: str = Field(min_length=3, max_length=60)  # rótulo da grade "Você pode pedir" (D20)
    icon: RightIcon
    kind: Literal["pedir", "saber"]  # pedir: algo que ela pode solicitar; saber: proteção que a lei reconhece
    ref: str
    when: Any | None = None
    source_ids: list[str]


class LegalFrame(_Strict):
    id: str
    order: int
    title: str
    law: str
    summary: str
    applies: Any
    # Mundo aberto: contexto desconhecido (ex.: vínculo não informado) mostra "pode valer". Nos demais,
    # o que ela não contou fica de fora (nada de "pode valer" para todo mundo).
    open_world: bool = False
    rights: list[LegalRight] = Field(min_length=1)
    source_ids: list[str]


class CommunityRole(_Strict):
    id: str
    label: str
    ask: str


class CommunityMessage(_Strict):
    id: str
    title: str
    text: str


class CodeWord(_Strict):
    title: str
    intro: str
    examples: list[str]
    tip: str


class NetworkBackup(_Strict):
    label: str
    note: str


class NetworkAlert(_Strict):
    """Mensagem pronta enviada pelo SMS/WhatsApp do próprio aparelho: o AEGIS não envia nem vê o contato."""

    title: str
    intro: str
    history_note: str


class Checkin(_Strict):
    title: str
    intro: str
    template: str
    times: list[str] = Field(min_length=1)
    note: str

    @model_validator(mode="after")
    def _has_slot(self) -> "Checkin":
        if "{hora}" not in self.template:
            raise ValueError("checkin.template precisa de {hora}")
        return self


class ConversationScript(_Strict):
    id: str
    kinds: list[str] = Field(min_length=1)  # tipos de pessoa do mapa (context.person_kinds)
    label: str
    opener: str
    ask: str
    if_hard: str


class ConversationScripts(_Strict):
    title: str
    intro: str
    items: list[ConversationScript] = Field(min_length=1)


class OwnNetwork(_Strict):
    title: str
    intro: str
    from_map: str
    empty_map: str
    roles: list[CommunityRole]
    messages: list[CommunityMessage]
    clipboard_note: str
    code_word: CodeWord
    backup: NetworkBackup
    alert: NetworkAlert
    checkin: Checkin
    scripts: ConversationScripts


class Voice(_Strict):
    id: str
    theme: str
    relations: list[str] = Field(default_factory=list)
    text: str
    helped: str


class Voices(_Strict):
    title: str
    intro: str
    items: list[Voice] = Field(min_length=1)


class GroupOffer(_Strict):
    capability: str
    text: str


class Groups(_Strict):
    title: str
    intro: str
    capabilities: list[str] = Field(min_length=1)
    what_they_offer: list[GroupOffer]
    empty: str


class CommunityFuture(_Strict):
    title: str
    text: str


class CommunitySpec(_Strict):
    """REDE (D20): rede de apoio sem dados. Conteúdo estático, igual para todas, nada guardado."""

    community_version: str
    title: str
    intro: str
    promises: list[str] = Field(min_length=1)
    own_network: OwnNetwork
    voices: Voices
    groups: Groups
    future: CommunityFuture
    source_ids: list[str] = Field(min_length=1)

    def texts(self) -> list[tuple[str, str]]:
        n = self.own_network
        out = [("rede", t) for t in (self.title, self.intro, *self.promises, self.future.title, self.future.text)]
        out += [("rede.minha", t) for t in (n.title, n.intro, n.from_map, n.empty_map, n.clipboard_note)]
        out += [(f"rede.papel {r.id}", t) for r in n.roles for t in (r.label, r.ask)]
        out += [(f"rede.mensagem {m.id}", t) for m in n.messages for t in (m.title, m.text)]
        out += [("rede.codigo", t) for t in (n.code_word.title, n.code_word.intro, n.code_word.tip, *n.code_word.examples)]
        out += [("rede.reserva", t) for t in (n.backup.label, n.backup.note)]
        out += [("rede.alerta", t) for t in (n.alert.title, n.alert.intro, n.alert.history_note)]
        out += [("rede.horario", t) for t in (n.checkin.title, n.checkin.intro, n.checkin.template, n.checkin.note, *n.checkin.times)]
        out += [("rede.roteiros", t) for t in (n.scripts.title, n.scripts.intro)]
        out += [(f"rede.roteiro {r.id}", t) for r in n.scripts.items for t in (r.label, r.opener, r.ask, r.if_hard)]
        out += [("rede.vozes", t) for t in (self.voices.title, self.voices.intro)]
        out += [(f"rede.voz {v.id}", t) for v in self.voices.items for t in (v.theme, v.text, v.helped)]
        g = self.groups
        out += [("rede.grupos", t) for t in (g.title, g.intro, g.empty, *(o.text for o in g.what_they_offer))]
        return out


class Myth(_Strict):
    id: str
    icon: RightIcon
    myth: str = Field(min_length=10, max_length=160)
    truth: str = Field(min_length=20, max_length=320)
    ref: str
    source_ids: list[str] = Field(min_length=1)


class MythSet(_Strict):
    """Mitos e verdades (D22, inspirado no Bright Sky): cada verdade aponta lei ou estudo da base."""

    myths_version: str
    title: str
    intro: str
    items: list[Myth] = Field(min_length=1)

    def texts(self) -> list[tuple[str, str]]:
        out = [("mitos", self.title), ("mitos", self.intro)]
        # O mito é a frase que a verdade corrige; só a verdade passa pelo léxico de conselhos (o mito é citado, não recomendado).
        out += [(f"mito {m.id}", m.truth) for m in self.items]
        return out


class LegalSet(_Strict):
    legal_version: str
    review_status: str
    semantics: str
    frames: list[LegalFrame]


class PatternSpec(_Strict):
    id: str
    pattern: str
    description: str


class SafetySelfTest(_Strict):
    must_allow: list[str]
    must_block: list[str]


class SafetyPolicy(_Strict):
    policy_version: str
    required_channel_ids: list[str]
    max_top_actions: int = Field(ge=1, le=5)
    negation_window_tokens: int = Field(ge=1, le=8)
    negators: list[str]
    double_negation_markers: list[str] = Field(default_factory=list)
    risky_patterns: list[PatternSpec]
    always_forbidden_patterns: list[PatternSpec]
    self_test: SafetySelfTest


class PrismWeights(_Strict):
    information: float = Field(gt=0)
    needs: float = Field(ge=0)
    burden: float = Field(ge=0)
    effort: float = Field(ge=0)


class PrismPolicy(_Strict):
    policy_version: str
    description: str
    weights: PrismWeights
    potential_factor: float = Field(ge=0, le=2)
    max_questions: int = Field(ge=1)
    first_question_id: str
    stop_when_level: int = Field(ge=2, le=4)
    acknowledge_tiers: list[Tier]
    max_candidates_per_text: int = Field(ge=1, le=30)
    max_free_text_chars: int = Field(ge=100, le=10000)
    # Variáveis de contexto perguntadas na triagem logo após a pergunta de perigo imediato (ex.: vínculo).
    context_questions: list[str] = Field(default_factory=list)
