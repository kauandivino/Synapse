// Espelho dos contratos Pydantic de backend/aegis/contracts (api.py, plan.py, assessment.py, common.py).
// Mantenha os nomes e formatos idênticos: a interface renderiza por `view.kind` e o servidor valida cada entrada por `type`.

export type FactStatus = "confirmed" | "denied" | "unknown" | "refused" | "ambiguous";
export type Sufficiency = "adequada" | "parcial" | "insuficiente";
export type Tier = "critico" | "letalidade" | "violencia" | "agravante" | "vulnerabilidade" | "protecao" | "contextual";
export type AffectSignal = "autolesao" | "medo" | "angustia" | "desesperanca" | "culpa" | "ambivalencia";

// ---------------------------------------------------------------- plano (plan.py)

export interface ServiceView {
  service_id: string;
  name: string;
  type: string;
  scope: string;
  channels: string[];
  phone: string | null;
  whatsapp: string | null;
  address: string | null;
  website: string | null;
  hours: string | null;
  is_24h: boolean;
  covers: string[];
  source_url: string | null;
  verified_at: string | null;
  /** true aberto agora · false fechado agora · null horário não confirmado (ou não calculado). */
  open_now?: boolean | null;
  /** Ex.: "Atende 24 horas", "Aberto agora", "Fechado agora · abre amanhã às 08:00", "Horário não confirmado". */
  opening_note?: string | null;
}

export interface ActionItem {
  action_id: string;
  category: string;
  title: string;
  body: string;
  steps: string[];
  need_id: string | null;
  channel: ServiceView | null;
  services: ServiceView[];
}

export interface UnmetNeed {
  need_id: string;
  label: string;
  fallback_text: string;
}

// ---------------------------------------------------------------- avaliação (assessment.py)

export interface ReasonItem {
  concept_id: string;
  label: string;
  why: string | null;
  tier: Tier;
  fonar_ref: string | null;
  source_ids: string[];
}

export interface PendingItem {
  concept_id: string;
  label: string;
  could_reach_level: number;
}

export interface Counterfactual {
  concept_id: string;
  label: string;
  level_without: number;
  decisive: boolean;
}

// ---------------------------------------------------------------- visões (api.py)

export interface OptionView {
  id: string;
  label: string;
}

export interface HelpChannel {
  id: string;
  label: string;
  phone: string;
  href: string;
  description: string;
  kind: "emergencia" | "orientacao" | "saude" | "apoio";
}

export interface ProgressInfo {
  answered: number;
  /** 1 Segurança · 2 Sua situação · 3 Seu plano */
  step: number;
  step_labels: string[];
}

/** Acolhimento adaptado ao que a mulher escreveu. Nunca altera a avaliação de risco. */
export interface SupportCard {
  kind: string;
  title: string;
  text: string;
  channel_ids: string[];
  note: string;
}

export interface SafetyCheckView {
  kind: "safety_check";
  title: string;
  text: string;
  options: OptionView[];
  privacy_tips: string[];
}

export interface DeviceUnsafeView {
  kind: "device_unsafe";
  title: string;
  text: string;
  tips: string[];
  continue_label: string;
}

export interface QuestionView {
  kind: "question";
  /** Em perguntas de lista de marcação (`mode: "multi"`), é o id do bloco. */
  question_id: string;
  mode: "single" | "multi";
  text: string;
  help: string | null;
  options: OptionView[];
  /** Itens da lista de marcação (só em `mode: "multi"`). */
  items: OptionView[];
  none_label: string | null;
  refuse_label: string | null;
  allow_free_text: boolean;
  free_text_prompt: string;
  intro: string | null;
  acknowledgement: string | null;
  notice: string | null;
  privacy_tips: string[];
  emergency_hint: boolean;
  progress: ProgressInfo;
  can_finish: boolean;
  support: SupportCard | null;
  /** Confirmação final de um ponto em aberto: o que ela escreveu antes, nas palavras dela. */
  context_label?: string | null;
  context_excerpt?: string | null;
}

/**
 * resposta: leitura do texto como resposta à pergunta em tela · explicito/implicito: outros fatos do texto ·
 * conjunto: leitura final de todas as respostas escritas · regra: detector de emergência (sem IA).
 */
export type CandidateKind = "resposta" | "explicito" | "implicito" | "conjunto" | "regra";

export interface CandidateView {
  candidate_id: string;
  concept_id: string;
  label: string;
  status: FactStatus;
  excerpt: string;
  confirmable: boolean;
  kind?: CandidateKind;
  question_text?: string | null;
}

export interface ConfirmView {
  kind: "confirm";
  intro: string;
  candidates: CandidateView[];
  notice: string | null;
  emergency_hint: boolean;
  support: SupportCard | null;
}

export interface FactReview {
  concept_id: string;
  label: string;
  status: FactStatus;
  question_id: string;
  options: OptionView[];
}

export interface LevelBlock {
  level: number | null;
  key: string | null;
  name: string;
  headline: string;
  interpretation: string | null;
}

export interface SourceRef {
  id: string;
  title: string;
  url: string | null;
  verification: string;
}

export interface SummaryItem {
  label: string;
  answer: string;
}

export interface SummarySection {
  title: string;
  items: SummaryItem[];
}

/** Resumo para mostrar no atendimento, organizado pelos blocos do FONAR. Não é gravado nem enviado. */
export interface ProfessionalSummary {
  title: string;
  intro: string;
  level_text: string;
  sections: SummarySection[];
}

export interface ResultView {
  kind: "result";
  level: LevelBlock;
  lower: number;
  upper: number;
  upper_name: string | null;
  sufficiency: Sufficiency;
  sufficiency_text: string;
  summary: string;
  increasing: ReasonItem[];
  protective: ReasonItem[];
  denied_severe: ReasonItem[];
  vulnerabilities: ReasonItem[];
  pending: PendingItem[];
  top_actions: ActionItem[];
  more_actions: ActionItem[];
  services: ServiceView[];
  unmet_needs: UnmetNeed[];
  emergency: boolean;
  can_continue: boolean;
  facts_review: FactReview[];
  disclaimer: string;
  sources: SourceRef[];
  decisive_factors: string[];
  professional_summary: ProfessionalSummary | null;
  support: SupportCard | null;
  progress: ProgressInfo | null;
  /** Painel completo (segunda camada): dados já calculados pelo CORE, SAFEGRAPH e SENTINEL. */
  level_scale?: LevelStep[];
  rules?: RuleNode[];
  counterfactuals?: CounterfactualView[];
  timeline?: TimelinePoint[];
  needs?: NeedView[];
  /** Análise completa em oito eixos (PANORAMA): aprofundamento, conexões, direitos, forças e plano. */
  panorama?: PanoramaView | null;
}

export interface LevelStep {
  level: number;
  name: string;
}

export interface RuleNode {
  rule_id: string;
  level: number;
  title: string;
  explanation: string;
  /** contexto: regra que só vale com um detalhe que ela ainda não contou (ex.: idade). */
  state: "aplicada" | "possivel" | "descartada" | "contexto";
  supporting: string[];
  pending: string[];
  awaiting?: string[];
  scoped?: boolean;
}

export interface CounterfactualView {
  label: string;
  level_without: number;
  decisive: boolean;
}

export interface TimelinePoint {
  turn: number;
  lower: number;
  upper: number;
  level: number | null;
  origin?: "triagem" | "aprofundamento";
  axis_title?: string | null;
}

export interface NeedProvider {
  service_id: string;
  name: string;
  open_now: boolean | null;
}

export interface NeedView {
  need_id: string;
  label: string;
  covered_by: NeedProvider[];
}

// ---------------------------------------------------------------- PANORAMA (análise completa, panorama.py / api.py)

export type ChangeKind =
  | "nivel"
  | "faixa"
  | "nao_se_aplica"
  | "regra"
  | "padrao"
  | "direito"
  | "forma"
  | "acao"
  | "correcao"
  | "equivalencia"
  | "conflito"
  | "nenhuma";

export interface ChangeView {
  title: string;
  axis_id: string;
  lower_before: number;
  lower_after: number;
  upper_before: number;
  upper_after: number;
  level_before: number | null;
  level_after: number | null;
  items: { kind: ChangeKind; text: string }[];
}

export interface AxisStatusView {
  axis_id: string;
  kicker: string;
  title: string;
  section: string;
  answered: number;
  total: number;
  suggested: boolean;
  reasons: string[];
  known: string[];
}

export interface ContextAnswerView {
  variable_id: string;
  values: string[];
  none: boolean;
  refused: boolean;
}

export interface FormView {
  form_id: string;
  title: string;
  law_ref: string;
  definition: string;
  named: string;
  crime_note: string | null;
  behaviors: string[];
  present: boolean;
}

export interface PatternMemberView {
  id: string;
  label: string;
  axis_id: string;
  expected: "confirmed" | "denied";
  status: "confirmed" | "denied" | "unknown";
  matches: boolean;
}

export interface PatternView {
  pattern_id: string;
  title: string;
  tone: "risco" | "cuidado" | "forca";
  state: "presente" | "sinais";
  meaning: string;
  why: string;
  plan_hint: string;
  matched: number;
  min: number;
  members: PatternMemberView[];
  axes: string[];
  source_ids: string[];
}

export interface LegalView {
  frame_id: string;
  title: string;
  law: string;
  summary: string;
  state: "vale" | "pode_valer";
  rights: { right_id: string; text: string; short: string; icon: string; kind: "pedir" | "saber"; ref: string; state: "vale" | "pode_valer" }[];
  source_ids: string[];
}

export interface PersonView {
  pid: string;
  kind: string;
  kind_label: string;
  roles: string[];
  role_labels: string[];
  label: string;
}

export interface ConstellationView {
  axes: { axis_id: string; title: string }[];
  nodes: { id: string; label: string; axis_id: string; kind: "fator" | "contexto" | "falta" }[];
  links: { pattern_id: string; source: string; target: string }[];
}

export interface PanoramaView {
  intro: string;
  story: string[];
  change: ChangeView | null;
  axes: AxisStatusView[];
  answers: ContextAnswerView[];
  facts: Record<string, FactStatus>;
  hidden: string[];
  forms: FormView[];
  patterns: PatternView[];
  legal: LegalView[];
  legal_disclaimer: string;
  strengths: { strength_id: string; label: string; detail: string }[];
  ecomap: { main_label: string | null; main_lives_with: boolean | null; people: PersonView[] };
  constellation: ConstellationView;
  paths: { path: "ficar" | "sair" | "ambos"; title: string; action_ids: string[]; first: boolean }[];
  not_applicable: string[];
  awaiting_note: string | null;
  people_hint: string;
  locked_hint: string;
}

/** Esquema público do aprofundamento (GET /api/panorama/schema): perguntas e opções, sem dados da sessão. */
export interface PanoramaSchema {
  version: string;
  knowledge_hash: string;
  axes: { id: string; order: number; kicker: string; title: string; intro: string; content_warning: string | null; section: string; people: boolean }[];
  variables: {
    id: string;
    axis: string;
    kind: "single" | "multi" | "fact";
    question: string;
    label: string;
    help: string | null;
    none_label: string | null;
    sensitive: boolean;
    max_selected: number | null;
    concept_id: string | null;
    options: { id: string; label: string; refusal: boolean; concept_id: string | null }[];
  }[];
  person_kinds: { id: string; label: string; child: boolean }[];
  person_roles: { id: string; label: string; tone: "ajuda" | "risco" | "machuca" | "neutro" }[];
  max_people: number;
}

export interface ContextAnswerInput {
  variable_id: string;
  values: string[];
  none?: boolean;
  refused?: boolean;
}

export interface PersonInput {
  kind: string;
  roles: string[];
}

export interface EmergencyView {
  kind: "emergency";
  title: string;
  steps: string[];
  resume_label: string;
  can_resume: boolean;
}

export interface FallbackView {
  kind: "fallback";
  title: string;
  text: string;
}

export interface ExpiredView {
  kind: "expired";
  title: string;
  text: string;
}

export type TurnView =
  | SafetyCheckView
  | DeviceUnsafeView
  | QuestionView
  | ConfirmView
  | ResultView
  | EmergencyView
  | FallbackView
  | ExpiredView;

export interface ResponseMeta {
  demo_only: boolean;
  schema_version: string;
  knowledge_version: string;
  knowledge_hash: string;
  safety_status: "allow" | "fallback";
  llm_used: boolean;
  turn: number;
}

export interface TurnResponse {
  state_token: string | null;
  view: TurnView;
  help: HelpChannel[];
  meta: ResponseMeta;
}

// ---------------------------------------------------------------- entradas (TurnInput)

export type BlockChoice = "selecionados" | "nenhuma" | "prefiro_nao";

export type TurnInput =
  | { type: "safety_answer"; answer: "sim" | "nao_sei" | "nao" }
  | { type: "continue_anyway" }
  | { type: "answer"; question_id: string; option_id: string }
  | { type: "skip"; question_id: string }
  /** Lista de marcação: itens marcados = sim; demais = não (choice "selecionados"). */
  | { type: "block_answer"; block_id: string; choice: BlockChoice; selected: string[] }
  | { type: "free_text"; text: string }
  | { type: "confirm"; decisions: { candidate_id: string; accept: boolean }[] }
  | { type: "finish" }
  | { type: "continue_interview" }
  | { type: "correct"; concept_id: string; option_id: string }
  | { type: "emergency" }
  | { type: "resume" }
  /** Aprofundamento de um eixo na análise completa: só ids de opções, nunca texto livre. */
  | { type: "deepen"; axis_id: string; answers: ContextAnswerInput[]; people?: PersonInput[] };

// ---------------------------------------------------------------- REDE (D20): rede de apoio sem dados

export interface CommunityView {
  community_version: string;
  title: string;
  intro: string;
  promises: string[];
  own_network: {
    title: string;
    intro: string;
    from_map: string;
    empty_map: string;
    roles: { id: string; label: string; ask: string }[];
    messages: { id: string; title: string; text: string }[];
    clipboard_note: string;
    code_word: { title: string; intro: string; examples: string[]; tip: string };
    backup: { label: string; note: string };
    alert: { title: string; intro: string; history_note: string };
    checkin: { title: string; intro: string; template: string; times: string[]; note: string };
    scripts: {
      title: string;
      intro: string;
      items: { id: string; kinds: string[]; label: string; opener: string; ask: string; if_hard: string }[];
    };
  };
  voices: { title: string; intro: string; items: { id: string; theme: string; relations: string[]; text: string; helped: string }[] };
  groups: { title: string; intro: string; capabilities: string[]; what_they_offer: { capability: string; text: string }[]; empty: string };
  future: { title: string; text: string };
}

export interface CommunityResponse {
  community: CommunityView;
  services: ServiceView[];
}

// ---------------------------------------------------------------- D22: mitos e verdades

export interface MythsView {
  myths_version: string;
  title: string;
  intro: string;
  items: { id: string; icon: string; myth: string; truth: string; ref: string }[];
}
