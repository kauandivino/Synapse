// Tipos das respostas do modo demonstrativo (dados sintéticos).

import type { ActionItem, Counterfactual, FactStatus, ReasonItem, ServiceView } from "./contracts";

export interface CaseSummary {
  id: string;
  title: string;
  group: string;
  expected_level: number | null;
  tags: string[];
}

export interface RuleTrace {
  rule_id: string;
  level: number;
  title: string;
  explanation: string;
  value: "T" | "F" | "U";
  supporting: string[];
  pending: string[];
  source_ids: string[];
}

export interface EffectiveFact {
  concept_id: string;
  status: FactStatus;
  origin: "explicita" | "derivada";
  via: string[];
  conflict: boolean;
}

export interface Assessment {
  level: number | null;
  lower: number;
  upper: number;
  sufficiency: string;
  emergency: boolean;
  decisive_rules: RuleTrace[];
  rules: RuleTrace[];
  effective_facts: EffectiveFact[];
  conflicts: string[];
  increasing?: ReasonItem[];
  protective?: ReasonItem[];
  counterfactuals?: Counterfactual[];
  summary: string;
  knowledge_version: string;
  rules_version: string;
  knowledge_hash: string;
}

export interface Plan {
  level_used: number;
  needs: { need_id: string; label: string; weight: number; mandatory_channel_id: string | null }[];
  top_actions: ActionItem[];
  more_actions: ActionItem[];
  services: ServiceView[];
  mandatory_channels: ServiceView[];
  unmet_needs: { need_id: string; label: string }[];
  solver: {
    method: string;
    optimal: boolean;
    objective: number;
    candidates_considered: number;
    subsets_evaluated: number;
    max_services: number;
    excluded: { service_id: string; reason: string }[];
  };
}

export interface ScoreRow {
  question_id: string;
  concept_id: string;
  information: number;
  potential: number;
  needs: number;
  burden: number;
  effort: number;
  score: number;
}

export interface CaseTrace {
  case: { id: string; title: string; expected_level: number | null; expected_sufficiency: string } | null;
  facts: { concept_id: string; label: string; tier: string; status: FactStatus; fonar_ref: string | null }[];
  assessment: Assessment;
  plan: Plan;
  next_question: { question_id: string | null; text: string | null; reason: string };
  ranking: ScoreRow[];
  shield: { status: string; reason_codes: string[]; checks: { invariant_id: string; passed: boolean; reason_code: string | null }[] } | null;
  view_kind: string;
}

export type AffectSource = "lexico" | "modelo" | "ambos" | "llm" | "lexico+llm" | "modelo+llm" | "ambos+llm";

export interface AffectTrace {
  signals?: string[];
  sources?: Record<string, AffectSource | string>;
  scores?: Record<string, number>;
  llm_evidence?: { signal: string; evidence: string }[];
}

export interface ExtractionTrace {
  llm_available: boolean;
  llm_used: boolean;
  model: string | null;
  latency_ms: number | null;
  error: string | null;
  scrubbed_text: string;
  scrub_counts: Record<string, number>;
  emergency_signals: string[];
  candidates: {
    candidate_id: string;
    concept_id: string;
    status: FactStatus;
    excerpt: string;
    label: string;
    /** llm · modelo_local · ambos */
    origin?: string | null;
  }[];
  rejected: { concept_id: string | null; reason: string }[];
  extraction_mode?: "hibrido" | "llm" | "local" | string;
  local_used?: boolean;
  local_model?: string | null;
  affect?: AffectTrace | null;
}

export interface TrajectoryStep {
  label: string;
  narrative: string | null;
  notes: string[];
  level: number | null;
  level_name: string;
  lower: number;
  upper: number;
  sufficiency: string;
  decisive_rules: string[];
  summary: string;
  top_actions: string[];
  services: { id: string; name: string; covers: string[] }[];
  unmet_needs: string[];
  referrals: { referral_id: string; need_id: string; service_name: string; status: string; history: [string, string][] }[];
  invariant_referral_does_not_reduce_level: boolean;
}

export interface TrajectoryRun {
  id: string;
  title: string;
  description: string;
  steps: TrajectoryStep[];
  all_invariants_hold: boolean;
}

export interface MeanCi {
  media: number;
  ic95: number;
}

export interface SimulationResult {
  cenario: string;
  rotulo: string;
  descricao: string;
  replicacoes: number;
  horizonte_dias: number;
  por_nivel: Record<string, { tempo_ate_conclusao_h: MeanCi; p90_h: MeanCi; dentro_do_prazo_pct: MeanCi; prazo_h: number }>;
  por_instituicao: Record<string, { rotulo: string; capacidade: number; espera_media_h: MeanCi; utilizacao_pct: MeanCi }>;
  pendentes_ao_final: MeanCi;
  aviso: string;
}
