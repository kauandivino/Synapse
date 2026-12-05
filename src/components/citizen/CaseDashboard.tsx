"use client";

/**
 * Análise completa do caso — segunda camada da tela final, aberta só se ela quiser.
 *
 * A triagem deu o parecer rápido. Aqui ela vê o panorama inteiro e pode **contar mais** em oito eixos
 * (PANORAMA): cada detalhe é recalculado pelo mesmo motor (CORE), e o painel mostra o que mudou.
 * Narrativa primeiro, gráficos como apoio; nada é inferido no navegador, nada é salvo e nenhum número
 * de "probabilidade" aparece (o SHIELD proíbe falsa precisão).
 * Gráficos com Recharts e SVG próprio; animações com Motion, desligadas quando o sistema pede menos movimento.
 */

import { useEffect, useState, type ReactNode } from "react";
import { animate, AnimatePresence, motion, MotionConfig, useMotionValue, useReducedMotion, useTransform } from "motion/react";
import { Tabs } from "radix-ui";
import { MythCards } from "./Mitos";
import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ActionItem, ContextAnswerInput, HelpChannel, PersonInput, ResultView, RuleNode, TimelinePoint, TurnInput } from "@/lib/contracts";
import { telHref } from "@/lib/channels";
import { levelLine } from "@/lib/level";
import { Icon } from "@/components/shared/Icon";
import { ServiceCard } from "@/components/shared/ServiceCard";
import { TileCorner } from "@/components/brand/Mosaic";
import { SupportCard } from "./SupportCard";
import { FocusHeading } from "./Views";
import { Constellation } from "./panorama/Constellation";
import { DeepenSheet } from "./panorama/DeepenSheet";
import { Ecomap } from "./panorama/Ecomap";
import { AxesHub, ChangeBanner, FormsMap, PatternCards, RightsSection, StoryCard, StrengthsSection } from "./panorama/Sections";
import { usePanoramaSchema } from "./panorama/usePanoramaSchema";
import { RedeDeApoio } from "./rede/RedeDeApoio";

export type SendOptions = { keepScroll?: boolean };
type Send = (input: TurnInput, options?: SendOptions) => void;

const DEFAULT_SCALE = [
  { level: 1, name: "Atenção" },
  { level: 2, name: "Moderado" },
  { level: 3, name: "Alto" },
  { level: 4, name: "Crítico / iminente" },
];

// Cores em hexadecimal (atributos SVG dos gráficos não leem variáveis CSS de forma confiável).
const LEVEL: Record<number, string> = { 1: "#3f56b5", 2: "#6b3fae", 3: "#ad3479", 4: "#6d1240" };
const INK = "#2b1645";
const MUTED = "#ece4f3";

const STATUS = {
  confirmed: { label: "Sim", color: "#6a3fb0" },
  denied: { label: "Não", color: "#2b1645" },
  unknown: { label: "Não sei", color: "#f19ccd" },
  refused: { label: "Prefiro não responder", color: "#9aa9f2" },
  ambiguous: { label: "Incerto", color: "#cbb2ee" },
} as const;

export type TabId = "agora" | "entender" | "agir" | "rede" | "contar";

/** Abas pelo que ela quer saber (D20), não pela lógica do sistema. */
const TABS: { id: TabId; label: string; hint: string; icon: string; invite: string }[] = [
  { id: "agora", label: "Agora", hint: "onde você está", icon: "agora", invite: "" },
  { id: "entender", label: "Entender", hint: "o que acontece", icon: "entender", invite: "O que você vive, quem está à volta e por que este nível." },
  { id: "agir", label: "Agir", hint: "plano e direitos", icon: "agir", invite: "Passos para ficar mais segura ou se afastar, e o que a lei garante." },
  { id: "rede", label: "Rede de apoio", hint: "você não está só", icon: "rede", invite: "Quem pode estar do seu lado e lugares que acompanham você." },
  { id: "contar", label: "Contar mais", hint: "acrescentar detalhes", icon: "contar", invite: "Conte mais, se quiser, para a orientação ficar mais precisa." },
];

const lvlVar = (n: number) => `var(--lvl${Math.min(Math.max(n, 1), 4)})`;

function Section({
  id,
  title,
  kicker,
  children,
  more,
}: {
  id: string;
  title: string;
  kicker: string;
  children: ReactNode;
  more?: { label?: string; onClick: () => void; disabled?: boolean };
}) {
  return (
    <motion.section
      id={id}
      className="dash-section stack"
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
    >
      <div className="section-head">
        <div>
          <span className="kicker">{kicker}</span>
          <h2>{title}</h2>
        </div>
        {more && (
          <button type="button" className="btn ghost more-btn" onClick={more.onClick} disabled={more.disabled}>
            {more.label ?? "Contar mais sobre isso"} →
          </button>
        )}
      </div>
      {children}
    </motion.section>
  );
}

// ---------------------------------------------------------------- nível

/** Semicírculo dos 4 níveis: alcançado (cheio), possível (hachurado), fora (claro); ponteiro animado. */
function LevelGauge({ view }: { view: ResultView }) {
  const scale = view.level_scale?.length ? view.level_scale : DEFAULT_SCALE;
  const current = view.level.level ?? view.lower;
  const cx = 160;
  const cy = 150;
  const r = 118;
  const width = 34;
  const point = (a: number, rad: number) => `${cx + rad * Math.cos(a)} ${cy - rad * Math.sin(a)}`;
  const arc = (from: number, to: number) => {
    const a0 = Math.PI - (from / 4) * Math.PI;
    const a1 = Math.PI - (to / 4) * Math.PI;
    return `M ${point(a0, r)} A ${r} ${r} 0 0 1 ${point(a1, r)} L ${point(a1, r - width)} A ${r - width} ${r - width} 0 0 0 ${point(a0, r - width)} Z`;
  };
  // Ponteiro: anima o ângulo (180° = esquerda) e calcula a ponta — sem depender de origem de transformação.
  const target = 180 - ((current - 0.5) / 4) * 180;
  const reduce = useReducedMotion();
  const angle = useMotionValue(reduce ? target : 180);
  useEffect(() => {
    if (reduce) {
      angle.set(target);
      return;
    }
    const controls = animate(angle, target, { type: "spring", stiffness: 60, damping: 12, delay: 0.3 });
    return () => controls.stop();
  }, [angle, target, reduce]);
  const needle = r - 12;
  const tipX = useTransform(angle, (a) => cx + needle * Math.cos((a * Math.PI) / 180));
  const tipY = useTransform(angle, (a) => cy - needle * Math.sin((a * Math.PI) / 180));
  const open = view.upper > view.lower;
  return (
    <figure className="gauge2" aria-label={`Nível ${current} de 4${open ? `, podendo chegar a ${view.upper}` : ""}`}>
      <svg viewBox="0 0 320 178">
        <defs>
          {scale.map((s) => (
            <pattern key={s.level} id={`g-hatch-${s.level}`} width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
              <rect width="7" height="7" fill="#fff" />
              <line x1="0" y1="0" x2="0" y2="7" stroke={LEVEL[s.level]} strokeWidth="3" />
            </pattern>
          ))}
        </defs>
        {scale.map((s, i) => {
          const state = s.level <= view.lower ? "reached" : s.level <= view.upper ? "possible" : "out";
          const fill = state === "reached" ? LEVEL[s.level] : state === "possible" ? `url(#g-hatch-${s.level})` : MUTED;
          return (
            <motion.path
              key={s.level}
              d={arc(i + 0.04, i + 0.96)}
              fill={fill}
              stroke={state === "possible" ? LEVEL[s.level] : "none"}
              strokeWidth="2"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ delay: 0.08 * i, duration: 0.35 }}
            />
          );
        })}
        <motion.line x1={cx} y1={cy} x2={tipX} y2={tipY} stroke={INK} strokeWidth="4" strokeLinecap="round" />
        <circle cx={cx} cy={cy} r="10" fill={INK} />
        {scale.map((s, i) => {
          const a = Math.PI - ((i + 0.5) / 4) * Math.PI;
          return (
            <text key={s.level} x={cx + (r + 14) * Math.cos(a)} y={cy - (r + 14) * Math.sin(a) + 4} textAnchor="middle" className="gauge-tick">
              {s.level}
            </text>
          );
        })}
      </svg>
      <figcaption>
        <strong className="gauge-level" style={{ color: LEVEL[current] }}>
          {levelLine(current, view.level.name)}
        </strong>
        <span className="small muted">
          {open
            ? `Pode ir do nível ${view.lower} ao ${view.upper}: a parte hachurada depende das respostas que faltaram.`
            : "Avaliação concluída com as suas respostas."}
        </span>
      </figcaption>
    </figure>
  );
}

function RuleRow({ rule, index }: { rule: RuleNode; index: number }) {
  const facts = rule.state === "aplicada" ? rule.supporting : rule.state === "contexto" ? rule.awaiting ?? [] : rule.pending;
  return (
    <motion.li
      className={`flow-row ${rule.state}`}
      style={{ ["--c" as string]: lvlVar(rule.level) }}
      initial={{ opacity: 0, x: -14 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ delay: 0.08 * index, duration: 0.35 }}
    >
      <div className="flow-facts">
        {facts.length ? (
          facts.map((fact) => (
            <span key={fact} className={`chip ${rule.state === "aplicada" ? "" : "dashed"}`}>
              {fact}
            </span>
          ))
        ) : (
          <span className="chip dashed">combinação de respostas</span>
        )}
      </div>
      <div className="flow-arrow" aria-hidden="true">
        →
      </div>
      <div className="flow-rule">
        <span className="lvl-pill">nível {rule.level}</span>
        <strong>{rule.title}</strong>
        <span className="small muted">
          {rule.state === "aplicada"
            ? rule.explanation
            : rule.state === "contexto"
              ? "Só vale se você contar estes detalhes; até lá, não muda o nível."
              : "Pode se aplicar, dependendo das respostas em aberto."}
        </span>
      </div>
    </motion.li>
  );
}

function WhyLevel({ view }: { view: ResultView }) {
  const rules = view.rules ?? [];
  const applied = rules.filter((r) => r.state === "aplicada");
  const current = view.level.level ?? view.lower;
  return (
    <div className="stack">
      <p className="small muted" style={{ margin: 0 }}>
        À esquerda, o que você contou; à direita, o que isso significa para a sua segurança.
      </p>
      {applied.length > 0 ? (
        <ol className="flow">
          {applied.map((rule, i) => (
            <RuleRow key={rule.rule_id} rule={rule} index={i} />
          ))}
        </ol>
      ) : (
        <div className="notice neutral small">{view.summary}</div>
      )}
      <motion.div
        className="flow-result"
        style={{ ["--c" as string]: lvlVar(current) }}
        initial={{ opacity: 0, scale: 0.97 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ delay: 0.1 * applied.length, duration: 0.35 }}
      >
        <span>Resultado</span>
        <strong>{levelLine(current, view.level.name)}</strong>
      </motion.div>
    </div>
  );
}

/** Área técnica (D20): o que serve a profissionais e à auditoria, fora da tela principal dela. */
function TechArea({ view }: { view: ResultView }) {
  const rules = view.rules ?? [];
  const possible = rules.filter((r) => r.state === "possivel" && r.level > view.lower);
  const context = rules.filter((r) => r.state === "contexto");
  const discarded = rules.filter((r) => r.state === "descartada");
  return (
    <div className="stack" style={{ padding: "0.8rem 0" }}>
      <p className="small muted" style={{ margin: 0 }}>
        A orientação usa as regras do Formulário Nacional de Avaliação de Risco (FONAR) e, para situações específicas, regras de contexto com
        fonte, ainda em revisão especializada. Esta parte existe para quem atende e para quem audita o sistema.
      </p>
      {view.panorama?.awaiting_note && <div className="notice neutral small">{view.panorama.awaiting_note}</div>}
      {possible.length > 0 && (
        <>
          <h3>Regras que ainda podem se aplicar</h3>
          <ol className="flow">
            {possible.map((rule, i) => (
              <RuleRow key={rule.rule_id} rule={rule} index={i} />
            ))}
          </ol>
        </>
      )}
      {context.length > 0 && (
        <details className="fold">
          <summary>
            {context.length === 1 ? "1 regra depende" : `${context.length} regras dependem`} de detalhes que você ainda não contou
          </summary>
          <ol className="flow" style={{ paddingBottom: "0.8rem" }}>
            {context.map((rule, i) => (
              <RuleRow key={rule.rule_id} rule={rule} index={i} />
            ))}
          </ol>
        </details>
      )}
      {discarded.length > 0 && (
        <details className="fold">
          <summary>
            {discarded.length === 1 ? "1 regra não se aplica" : `${discarded.length} regras não se aplicam`} pelas suas respostas
          </summary>
          <ul className="list-plain small" style={{ paddingBottom: "0.8rem" }}>
            {discarded.map((rule) => (
              <li key={rule.rule_id}>
                <span className="lvl-pill" style={{ ["--c" as string]: lvlVar(rule.level) }}>
                  nível {rule.level}
                </span>{" "}
                {rule.title}
              </li>
            ))}
          </ul>
        </details>
      )}
      <WhatIf view={view} />
      <Timeline points={view.timeline ?? []} />
      <p className="small muted" style={{ margin: 0 }}>
        {view.sufficiency_text}
      </p>
      <Coverage view={view} />
      <h3>Fontes e limites</h3>
      <Sources view={view} />
    </div>
  );
}

function MiniScale({ from, to, dashed }: { from: number; to: number; dashed?: boolean }) {
  return (
    <span className="mini-scale" aria-hidden="true">
      {[1, 2, 3, 4].map((n) => (
        <span
          key={n}
          className={`mini-dot ${n === to ? "to" : ""} ${n === from ? "from" : ""} ${dashed && n === to ? "dashed" : ""}`}
          style={{ ["--c" as string]: lvlVar(n) }}
        >
          {n}
        </span>
      ))}
    </span>
  );
}

function WhatIf({ view }: { view: ResultView }) {
  const current = view.level.level ?? view.lower;
  const counterfactuals = (view.counterfactuals ?? []).filter((c) => c.level_without !== current || c.decisive);
  if (!counterfactuals.length && !view.pending.length) return null;
  return (
    <div className="stack tight">
      <h3>E se…</h3>
      <p className="small muted" style={{ margin: 0 }}>
        Calculados pelas mesmas regras, para entender o peso de cada resposta. Não são previsões.
      </p>
      {counterfactuals.length > 0 && (
        <ul className="whatif">
          {counterfactuals.map((c) => (
            <li key={c.label}>
              <MiniScale from={current} to={c.level_without} />
              <span>
                Sem <strong>{c.label}</strong>, o nível mínimo seria {c.level_without}.{c.decisive && <span className="badge">decisivo</span>}
              </span>
            </li>
          ))}
        </ul>
      )}
      {view.pending.length > 0 && (
        <ul className="whatif">
          {view.pending.map((p) => (
            <li key={p.concept_id}>
              <MiniScale from={current} to={p.could_reach_level} dashed />
              <span>
                Se <strong>{p.label}</strong> for “sim”, pode chegar ao nível {p.could_reach_level}.
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

type TimelineRow = { step: string; band: [number, number]; level: number; origin: string; axis: string | null };

function TimelineTip({ active, payload }: { active?: boolean; payload?: readonly { payload?: TimelineRow }[] }) {
  const point = payload?.[0]?.payload;
  if (!active || !point) return null;
  return (
    <div className="chart-tip">
      <strong>Nível mínimo {point.level}</strong>
      <span>
        faixa possível {point.band[0]}–{point.band[1]}
      </span>
      {point.origin === "aprofundamento" && point.axis && <span>depois de contar mais: {point.axis}</span>}
    </div>
  );
}

function Timeline({ points }: { points: TimelinePoint[] }) {
  if (points.length < 2) return null;
  // Cada ponto é uma mudança; o estado vale até a próxima. "agora" repete o último para ele aparecer no degrau.
  let deepen = 0;
  const rows: TimelineRow[] = points.map((p, i) => {
    const fromDeepening = p.origin === "aprofundamento";
    if (fromDeepening) deepen += 1;
    return {
      step: i === 0 ? "início" : fromDeepening ? `+${deepen} detalhe` : `${i}ª mudança`,
      band: [p.lower, p.upper],
      level: p.level ?? p.lower,
      origin: p.origin ?? "triagem",
      axis: p.axis_title ?? null,
    };
  });
  const last = points[points.length - 1];
  const data: TimelineRow[] = [...rows, { ...rows[rows.length - 1], step: "agora" }];
  return (
    <div className="stack tight">
      <h3>Como a avaliação evoluiu</h3>
      <figure
        className="timeline2"
        aria-label={`O nível mínimo foi de ${points[0].lower} a ${last.lower}; a faixa possível terminou entre ${last.lower} e ${last.upper}.`}
      >
        <ResponsiveContainer width="100%" height={220}>
          <ComposedChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 0 }}>
            <CartesianGrid stroke="#ece4f3" vertical={false} />
            <XAxis dataKey="step" tickLine={false} axisLine={false} tick={{ fill: "#5c4d6a", fontSize: 11 }} />
            <YAxis domain={[1, 4]} ticks={[1, 2, 3, 4]} tickLine={false} axisLine={false} tick={{ fill: "#5c4d6a", fontSize: 11 }} />
            <Tooltip content={(props) => <TimelineTip active={props.active} payload={props.payload as readonly { payload?: TimelineRow }[]} />} />
            <Area type="stepAfter" dataKey="band" fill="#f7bddd" fillOpacity={0.7} stroke="#e077b6" strokeDasharray="4 3" animationDuration={800} />
            <Line
              type="stepAfter"
              dataKey="level"
              stroke={INK}
              strokeWidth={2.5}
              dot={(props: { cx?: number; cy?: number; index?: number; payload?: TimelineRow }) =>
                props.index === data.length - 1 || props.cx === undefined || props.cy === undefined ? (
                  <g key={`d${props.index}`} />
                ) : (
                  <circle
                    key={`d${props.index}`}
                    cx={props.cx}
                    cy={props.cy}
                    r={props.payload?.origin === "aprofundamento" ? 6 : 4.5}
                    fill={props.payload?.origin === "aprofundamento" ? "#4b5fd0" : "#ad3479"}
                    stroke="#fff"
                    strokeWidth={2}
                  />
                )
              }
              activeDot={{ r: 6 }}
              animationDuration={900}
            />
          </ComposedChart>
        </ResponsiveContainer>
        <figcaption className="small muted">
          A faixa rosa é o que ainda podia acontecer a cada momento; a linha, o nível mínimo garantido. Pontos azuis marcam o que você acrescentou na
          análise.
        </figcaption>
      </figure>
    </div>
  );
}

// ---------------------------------------------------------------- plano

function Coverage({ view }: { view: ResultView }) {
  const needs = view.needs ?? [];
  if (!needs.length) return null;
  const covered = needs.filter((n) => n.covered_by.length > 0).length;
  return (
    <details className="fold">
      <summary>
        Suas necessidades e quem atende ({covered} de {needs.length})
      </summary>
      <ul className="coverage" style={{ paddingBottom: "0.8rem" }}>
        {needs.map((need) => (
          <li key={need.need_id} className={need.covered_by.length ? "ok" : "gap"}>
            <span className="cov-need">{need.label}</span>
            <span className="cov-services">
              {need.covered_by.length ? (
                need.covered_by.map((provider) => {
                  const state = provider.open_now === true ? "aberto" : provider.open_now === false ? "fechado" : "horário não confirmado";
                  return (
                    <span key={provider.service_id} className={`chip ${provider.open_now === true ? "open" : ""}`}>
                      {provider.name} · {state}
                    </span>
                  );
                })
              ) : (
                <span className="chip dashed">sem serviço verificado no catálogo</span>
              )}
            </span>
          </li>
        ))}
      </ul>
    </details>
  );
}

/** Ação como item de lista de marcar: título, ligar e marcar à vista; o "como fazer" fica recolhido. */
function PlanItem({ action, done, onToggle }: { action: ActionItem; done: boolean; onToggle: () => void }) {
  const urgent = action.channel?.service_id === "svc_190";
  const tel = action.channel?.phone ? telHref(action.channel.phone) : null;
  return (
    <li className={`plan-item ${done ? "done" : ""} ${urgent ? "urgent" : ""}`}>
      <label className="plan-check">
        <input type="checkbox" checked={done} onChange={onToggle} />
        <span>{action.title}</span>
      </label>
      {action.channel && tel && (
        <a className={`btn ${urgent ? "danger" : "secondary"}`} href={tel}>
          Ligar {action.channel.phone}
        </a>
      )}
      <details className="plan-more">
        <summary className="small">Como fazer</summary>
        <div className="stack tight" style={{ paddingTop: "0.4rem" }}>
          {action.body && <p className="small" style={{ margin: 0 }}>{action.body}</p>}
          {action.steps.length > 0 && (
            <ol className="small" style={{ margin: 0, paddingLeft: "1.2rem" }}>
              {action.steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          )}
          {action.channel && !tel && <ServiceCard service={action.channel} />}
          {action.services.map((service) => (
            <ServiceCard key={service.service_id} service={service} />
          ))}
        </div>
      </details>
    </li>
  );
}

function Plan({ view, done, onToggle }: { view: ResultView; done: Record<string, boolean>; onToggle: (id: string) => void }) {
  const actions = [...view.top_actions, ...view.more_actions];
  const byId = Object.fromEntries(actions.map((a) => [a.action_id, a]));
  const paths = view.panorama?.paths ?? [];
  const [path, setPath] = useState<string>(() => paths.find((p) => p.first)?.path ?? paths[0]?.path ?? "todos");
  const shown = paths.length ? (paths.find((p) => p.path === path)?.action_ids ?? []).map((id) => byId[id]).filter(Boolean) : actions;
  const doneCount = actions.filter((a) => done[a.action_id]).length;
  return (
    <>
      <div className="plan-progress" aria-live="polite">
        <div className="track" aria-hidden="true">
          <motion.div className="fill" animate={{ width: `${actions.length ? (doneCount / actions.length) * 100 : 0}%` }} transition={{ duration: 0.4 }} />
        </div>
        <span>
          {doneCount} de {actions.length} feitos
        </span>
      </div>
      {paths.length > 1 && (
        <div className="path-tabs" role="tablist" aria-label="Caminhos do plano">
          {paths.map((p) => (
            <button
              key={p.path}
              type="button"
              role="tab"
              aria-selected={path === p.path}
              className={`path-tab ${path === p.path ? "on" : ""}`}
              onClick={() => setPath(p.path)}
            >
              {p.title}
              <span className="path-count">{p.action_ids.length}</span>
            </button>
          ))}
        </div>
      )}
      <p className="small muted" style={{ margin: 0 }}>
        Marque o que já fez; as marcações somem quando você sair. Ficar ou se afastar é decisão sua: os dois caminhos têm passos de proteção.
      </p>
      <ol className="plan-list">
        {shown.map((action) => (
          <PlanItem key={action.action_id} action={action} done={Boolean(done[action.action_id])} onToggle={() => onToggle(action.action_id)} />
        ))}
      </ol>
      {view.unmet_needs.length > 0 && <div className="notice neutral small">{view.unmet_needs[0].fallback_text}</div>}
      {view.services.length > 0 && (
        <details className="fold">
          <summary>Todos os serviços indicados ({view.services.length})</summary>
          <div className="stack tight" style={{ paddingBottom: "1rem" }}>
            {view.services.map((service) => (
              <ServiceCard key={service.service_id} service={service} />
            ))}
          </div>
        </details>
      )}
    </>
  );
}

// ---------------------------------------------------------------- respostas e fontes

function Answers({ view, send, busy }: { view: ResultView; send: Send; busy: boolean }) {
  return (
    <>
      <p className="small muted" style={{ margin: 0 }}>
        Toque na resposta para corrigir; o resultado é recalculado na hora.
      </p>
      <ul className="answers">
        {view.facts_review.map((fact) => {
          const status = STATUS[fact.status as keyof typeof STATUS];
          return (
            <li key={fact.concept_id}>
              <span className="swatch" style={{ background: status?.color }} aria-hidden="true" />
              <span className="answer-label">{fact.label}</span>
              <details className="answer-fix">
                <summary>{status?.label ?? fact.status}</summary>
                <div className="row" style={{ gap: "0.4rem", padding: "0.4rem 0" }}>
                  {fact.options
                    .filter((option) => option.label !== status?.label)
                    .map((option) => (
                      <button
                        key={option.id}
                        type="button"
                        className="btn secondary"
                        disabled={busy}
                        onClick={() => send({ type: "correct", concept_id: fact.concept_id, option_id: option.id }, { keepScroll: true })}
                      >
                        {option.label}
                      </button>
                    ))}
                </div>
              </details>
            </li>
          );
        })}
      </ul>
    </>
  );
}

function Sources({ view }: { view: ResultView }) {
  return (
    <>
      <p className="small" style={{ margin: 0 }}>
        {view.disclaimer}
      </p>
      <ul className="list-plain small">
        {view.sources.map((source) => (
          <li key={source.id}>
            {source.url ? (
              <a href={source.url} target="_blank" rel="noopener noreferrer">
                {source.title}
              </a>
            ) : (
              source.title
            )}{" "}
            <span className={`badge ${source.verification === "verificado" ? "ok" : "warn"}`}>{source.verification}</span>
          </li>
        ))}
      </ul>
    </>
  );
}

// ---------------------------------------------------------------- painel

export function CaseDashboard({
  view,
  help,
  send,
  busy,
  done,
  onToggle,
  onBack,
  onSummary,
  initialTab = "agora",
}: {
  view: ResultView;
  help: HelpChannel[];
  send: Send;
  busy: boolean;
  done: Record<string, boolean>;
  onToggle: (id: string) => void;
  onBack: () => void;
  onSummary: (() => void) | null;
  initialTab?: TabId;
}) {
  const panorama = view.panorama ?? null;
  const { schema, failed } = usePanoramaSchema();
  const [openAxis, setOpenAxis] = useState<string | null>(null);
  const [dismissed, setDismissed] = useState<object | null>(null);
  const change = panorama?.change ?? null;

  const [tab, setTab] = useState<TabId>(initialTab);
  const choose = (next: TabId) => {
    setTab(next);
    document.querySelector(".dash-tabs")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  useEffect(() => {
    if (change) document.querySelector(".dash-tabs")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [change]);
  const canDeepen = Boolean(panorama && schema) && !busy;
  const open = (axisId: string) => canDeepen && setOpenAxis(axisId);
  const more = (axisId: string, label?: string) => (panorama ? { onClick: () => open(axisId), disabled: !canDeepen, label } : undefined);
  const save = (axisId: string) => (answers: ContextAnswerInput[], people?: PersonInput[]) => {
    setOpenAxis(null);
    send({ type: "deepen", axis_id: axisId, answers, ...(people ? { people } : {}) }, { keepScroll: true });
  };
  const suggested = panorama?.axes.find((a) => a.suggested)?.axis_id ?? "acontecimentos";
  const tabs = TABS.filter((t) => t.id !== "contar" || panorama);
  const first = view.top_actions[0] ?? null;

  return (
    <MotionConfig reducedMotion="user">
      <div className="stack screen dash">
        <header className="dash-hero">
          <TileCorner className="dash-hero-ornament" />
          <div className="row between dash-hero-actions">
            <button type="button" className="btn hero-secondary" onClick={onBack}>
              ← Voltar ao resumo
            </button>
            {onSummary && (
              <button type="button" className="btn hero-primary" onClick={onSummary}>
                Levar para o atendimento
              </button>
            )}
          </div>
          <span className="kicker">Análise completa</span>
          <FocusHeading className="display">
            Seu caso, <em>com calma</em>
          </FocusHeading>
          <p className="hero-sub">Nada fica salvo. Se alguém se aproximar, use “Sair rápido”.</p>
        </header>

        {view.emergency && (
          <div className="card danger stack tight" role="alert">
            <strong>Se você estiver em perigo agora, ligue 190. Não tente enfrentar essa pessoa.</strong>
            <a className="btn danger block" href="tel:190">
              Ligar 190 — Polícia Militar
            </a>
          </div>
        )}
        {view.support && <SupportCard card={view.support} help={help} />}

        {/* Radix Tabs (D22): setas do teclado movem o foco; Enter ou espaço abre a aba. */}
        <Tabs.Root value={tab} onValueChange={(v) => choose(v as TabId)} activationMode="manual">
        <Tabs.List className="dash-tabs" aria-label="Partes da análise">
          {tabs.map((t) => (
            <Tabs.Trigger key={t.id} value={t.id} className={`dash-tab ${tab === t.id ? "on" : ""}`}>
              <Icon name={t.icon} size={22} className="dash-tab-icon" />
              <span className="dash-tab-label">{t.label}</span>
              <span className="dash-tab-hint">{t.hint}</span>
            </Tabs.Trigger>
          ))}
        </Tabs.List>

        {change && dismissed !== change && <ChangeBanner change={change} onDismiss={() => setDismissed(change)} />}
        {busy && (
          <p className="small muted" role="status">
            Recalculando com o que você contou…
          </p>
        )}

        <AnimatePresence mode="wait">
          <Tabs.Content key={tab} value={tab} forceMount asChild>
          <motion.div
            className="stack"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.25 }}
          >
            {tab === "agora" && (
              <>
                <Section id="d-resumo" kicker="Em poucas palavras" title="Onde você está agora">
                  <div className="dash-grid">
                    <LevelGauge view={view} />
                    {panorama ? <StoryCard panorama={panorama} busy={busy} /> : <p className="small">{view.summary}</p>}
                  </div>
                </Section>
                {first && (
                  <Section id="d-proximo" kicker="Um passo de cada vez" title="Seu próximo passo">
                    <PlanItem action={first} done={Boolean(done[first.action_id])} onToggle={() => onToggle(first.action_id)} />
                  </Section>
                )}
                <div className="next-grid">
                  {tabs
                    .filter((t) => t.id !== "agora")
                    .map((t) => (
                      <button key={t.id} type="button" className="next-tile" onClick={() => choose(t.id)}>
                        <Icon name={t.icon} size={24} className="dash-tab-icon" />
                        <strong>{t.label}</strong>
                        <span className="small muted">{t.invite}</span>
                      </button>
                    ))}
                </div>
              </>
            )}

            {tab === "entender" && (
              <>
                {panorama && (
                  <Section id="d-acontece" kicker="O que está acontecendo" title="O que você vive tem nome" more={more("acontecimentos")}>
                    <FormsMap forms={panorama.forms} />
                  </Section>
                )}
                <Section id="d-nivel" kicker="Quão sério é" title="Por que este nível" more={more(suggested)}>
                  <WhyLevel view={view} />
                </Section>
                {panorama && (
                  <Section id="d-pessoas" kicker="Quem está à sua volta" title="Seu mapa de pessoas" more={more("pessoas", "Montar ou mudar o mapa")}>
                    <Ecomap mainLabel={panorama.ecomap.main_label} mainLivesWith={panorama.ecomap.main_lives_with} people={panorama.ecomap.people} />
                    {panorama.not_applicable.length > 0 && (
                      <p className="small muted" style={{ margin: 0 }}>
                        Pelo que você contou sobre essa pessoa, não se aplicam: {panorama.not_applicable.join(", ").toLowerCase()}.
                      </p>
                    )}
                  </Section>
                )}
                {panorama && (
                  <Section id="d-conexoes" kicker="Como as coisas se conectam" title="O que as respostas dizem juntas" more={more(suggested)}>
                    <Constellation view={panorama.constellation} patterns={panorama.patterns} />
                    <PatternCards patterns={panorama.patterns} />
                  </Section>
                )}
                <Section id="d-mitos" kicker="Dizem por aí" title="Ideias que confundem">
                  <MythCards />
                </Section>
                {panorama && (
                  <Section id="d-voce" kicker="Você" title="O que você tem a seu favor" more={more("recursos")}>
                    <StrengthsSection strengths={panorama.strengths} onOpen={() => open("recursos")} />
                    {view.vulnerabilities.length > 0 && (
                      <div className="stack tight">
                        <h3>Considerado no seu plano</h3>
                        <div className="pattern-members">
                          {view.vulnerabilities.map((v) => (
                            <span key={v.concept_id} className="chip">
                              {v.label}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </Section>
                )}
              </>
            )}

            {tab === "agir" && (
              <>
                <Section id="d-plano" kicker="Próximos passos" title="Seu plano" more={more("momento", "Dizer o que você quer agora")}>
                  <Plan view={view} done={done} onToggle={onToggle} />
                </Section>
                {panorama && panorama.legal.length > 0 && (
                  <Section id="d-direitos" kicker="Seus direitos" title="O que a lei garante no seu caso" more={more("vinculo")}>
                    <RightsSection legal={panorama.legal} disclaimer={panorama.legal_disclaimer} />
                  </Section>
                )}
              </>
            )}

            {tab === "rede" && <RedeDeApoio panorama={panorama} onOpenPeople={panorama ? () => open("pessoas") : null} />}

            {tab === "contar" && panorama && (
              <>
                <Section id="d-contar" kicker="Contar mais" title="Quer acrescentar detalhes?">
                  <p className="small muted" style={{ margin: 0 }}>
                    Escolha um tema. Cada detalhe é levado em conta na hora e mostramos o que mudou. Tudo é opcional.
                  </p>
                  {failed && <div className="notice neutral small">Não foi possível carregar as perguntas agora. Tente de novo em instantes.</div>}
                  <AxesHub axes={panorama.axes} onOpen={open} disabled={!canDeepen} />
                </Section>
                {view.facts_review.length > 0 && (
                  <details className="dash-section fold answers-fold">
                    <summary>Ver e corrigir minhas respostas ({view.facts_review.length})</summary>
                    <div className="stack tight" style={{ paddingTop: "0.6rem" }}>
                      <Answers view={view} send={send} busy={busy} />
                    </div>
                  </details>
                )}
              </>
            )}
          </motion.div>
          </Tabs.Content>
        </AnimatePresence>
        </Tabs.Root>

        <details className="tech-area">
          <summary>Como isso funciona (para profissionais)</summary>
          <TechArea view={view} />
        </details>

        <button type="button" className="btn secondary block" onClick={onBack}>
          ← Voltar ao resumo
        </button>
      </div>
      {openAxis && schema && panorama && (
        <DeepenSheet axisId={openAxis} schema={schema} panorama={panorama} busy={busy} onSave={save(openAxis)} onClose={() => setOpenAxis(null)} />
      )}
    </MotionConfig>
  );
}
