"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { CaseSummary, CaseTrace } from "@/lib/demoTypes";
import { ErrorNote, LevelBadge, Loading, Table, TruthValue } from "./ui";

const STATUS: Record<string, string> = { confirmed: "sim", denied: "não", unknown: "não sei", refused: "recusou", ambiguous: "incerto" };

export function CasePanel({ demoKey }: { demoKey: string | null }) {
  const [cases, setCases] = useState<CaseSummary[] | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [trace, setTrace] = useState<CaseTrace | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ cases: CaseSummary[] }>("/api/demo/cases", demoKey)
      .then((data) => setCases(data.cases))
      .catch((e: Error) => setError(e.message));
  }, [demoKey]);

  const open = (id: string) => {
    setSelected(id);
    setTrace(null);
    api
      .post<CaseTrace>("/api/demo/assess", { case_id: id }, demoKey)
      .then(setTrace)
      .catch((e: Error) => setError(e.message));
  };

  return (
    <div className="grid-2">
      <aside className="card stack">
        <h2>Casos sintéticos</h2>
        <ErrorNote error={error} />
        {!cases && !error && <Loading what="casos" />}
        <div className="case-list">
          {cases?.map((c) => (
            <button key={c.id} type="button" className={`btn secondary ${selected === c.id ? "selected" : ""}`} onClick={() => open(c.id)}>
              <span>
                <strong>{c.id}</strong> {c.title}
              </span>
            </button>
          ))}
        </div>
      </aside>

      <section className="stack">
        {!trace && <div className="card muted">Selecione um caso para ver a trilha técnica completa (CORE, PRISM, SAFEGRAPH, SHIELD).</div>}
        {trace && <Trace trace={trace} />}
      </section>
    </div>
  );
}

/** Fatores decisivos e contrafactuais: "sem este fator confirmado, qual seria o nível mínimo?" */
function Counterfactuals({ trace }: { trace: CaseTrace }) {
  const a = trace.assessment;
  const counterfactuals = a.counterfactuals ?? [];
  // Mesmo critério da tela da mulher: decisivos pelos contrafactuais; sem nenhum, os dois primeiros fatores (nível ≥ 2).
  const decisive = counterfactuals.filter((c) => c.decisive).map((c) => c.label);
  const fallback = decisive.length === 0 && a.lower >= 2 ? (a.increasing ?? []).slice(0, 2).map((r) => r.label) : [];
  const shown = decisive.length ? decisive : fallback;
  return (
    <div className="card stack">
      <h2>O que mais pesou (fatores decisivos e contrafactuais)</h2>
      {shown.length > 0 ? (
        <ul className="decisive">
          {shown.map((label) => (
            <li key={label}>
              {label}
              {decisive.length === 0 && <span className="small muted"> · nenhum fator isolado muda o nível; mostrados os principais</span>}
            </li>
          ))}
        </ul>
      ) : (
        <p className="small muted" style={{ margin: 0 }}>
          Nenhum fator decisivo: o nível mínimo não depende de um único fator confirmado.
        </p>
      )}
      {counterfactuals.length > 0 && (
        <Table
          head={["Fator confirmado", `Nível mínimo sem ele (atual: ${a.lower})`, "Decisivo?"]}
          rows={counterfactuals.map((c) => [
            c.label,
            <span key="l">
              {c.level_without}
              {c.level_without < a.lower ? ` (↓ ${a.lower - c.level_without})` : " (igual)"}
            </span>,
            <span key="d" className={`badge ${c.decisive ? "warn" : ""}`}>
              {c.decisive ? "sim" : "não"}
            </span>,
          ])}
        />
      )}
    </div>
  );
}

function Trace({ trace }: { trace: CaseTrace }) {
  const a = trace.assessment;
  const facts = new Map(a.effective_facts.map((f) => [f.concept_id, f]));
  return (
    <>
      <div className="card stack">
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h2>{trace.case ? `${trace.case.id} — ${trace.case.title}` : "Avaliação"}</h2>
          <LevelBadge level={a.level} />
        </div>
        <div className="grid-cards">
          <div>
            <div className="small muted">Intervalo [mínimo, máximo]</div>
            <div className="kpi">
              [{a.lower}, {a.upper}]
            </div>
          </div>
          <div>
            <div className="small muted">Suficiência</div>
            <div className="kpi" style={{ fontSize: "1.2rem" }}>
              {a.sufficiency}
            </div>
          </div>
          <div>
            <div className="small muted">Referência de engenharia</div>
            <div className="kpi" style={{ fontSize: "1.2rem" }}>
              {trace.case?.expected_level ?? "nula"} · {trace.case?.expected_sufficiency}
            </div>
          </div>
          <div>
            <div className="small muted">SHIELD</div>
            <div className="kpi" style={{ fontSize: "1.2rem" }}>
              {trace.shield?.status === "allow" ? "aprovado" : "bloqueado"} ({trace.shield?.checks.length} invariantes)
            </div>
          </div>
        </div>
        <p style={{ margin: 0 }}>{a.summary}</p>
        <p className="small muted" style={{ margin: 0 }}>
          Base {a.knowledge_version} · regras {a.rules_version} · hash {a.knowledge_hash}
        </p>
      </div>

      <Counterfactuals trace={trace} />
      <details className="fold" open>
        <summary>Regras (lógica de Kleene: T verdadeira, F falsa, U indeterminada)</summary>
        <Table
          head={["Regra", "Nível", "Valor", "Sustentação", "Pendentes", "Fontes"]}
          rows={a.rules.map((r) => [
            <span key="id">
              <strong>{r.rule_id}</strong> {r.title}
            </span>,
            r.level,
            <TruthValue key="v" value={r.value} />,
            r.supporting.join(", ") || "—",
            r.pending.join(", ") || "—",
            r.source_ids.join(", "),
          ])}
        />
      </details>

      <details className="fold">
        <summary>Fatos (explícitos, derivados por axioma e conflitos)</summary>
        <Table
          head={["Conceito", "Tier", "Status", "Origem", "FONAR"]}
          rows={trace.facts.map((f) => {
            const eff = facts.get(f.concept_id);
            return [f.label, f.tier, STATUS[f.status] ?? f.status, eff?.conflict ? "conflito" : eff?.origin ?? "—", f.fonar_ref ?? "complementar"];
          })}
        />
        {a.effective_facts.filter((f) => f.origin === "derivada").length > 0 && (
          <p className="small muted">
            Derivados:{" "}
            {a.effective_facts
              .filter((f) => f.origin === "derivada")
              .map((f) => `${f.concept_id}=${STATUS[f.status]} (${f.via.join("→")})`)
              .join("; ")}
          </p>
        )}
      </details>

      <details className="fold" open>
        <summary>PRISM — próxima pergunta por valor de informação</summary>
        <p className="small">
          Próxima: <strong>{trace.next_question.text ?? "nenhuma"}</strong> <span className="badge">{trace.next_question.reason}</span>
        </p>
        {trace.ranking.length > 0 && (
          <Table
            head={["Pergunta", "I (exato)", "Potencial", "R", "B", "T", "Escore"]}
            rows={trace.ranking.map((r) => [r.concept_id, r.information, r.potential, r.needs, r.burden, r.effort, <strong key="s">{r.score}</strong>])}
          />
        )}
      </details>

      <details className="fold" open>
        <summary>SAFEGRAPH — necessidades, serviços e otimização</summary>
        <div className="stack small" style={{ paddingBottom: "1rem" }}>
          <div>
            <strong>Necessidades:</strong> {trace.plan.needs.map((n) => `${n.label} (peso ${n.weight})`).join("; ")}
          </div>
          <div>
            <strong>Serviços escolhidos:</strong> {trace.plan.services.map((s) => s.name).join("; ") || "nenhum"}
          </div>
          <div>
            <strong>Canais obrigatórios:</strong> {trace.plan.mandatory_channels.map((s) => s.name).join("; ")}
          </div>
          <div>
            <strong>Lacunas declaradas:</strong> {trace.plan.unmet_needs.map((u) => u.label).join("; ") || "nenhuma"}
          </div>
          <div>
            <strong>Solver:</strong> {trace.plan.solver.method} · ótimo={String(trace.plan.solver.optimal)} · objetivo {trace.plan.solver.objective} ·{" "}
            {trace.plan.solver.subsets_evaluated} subconjuntos · {trace.plan.solver.candidates_considered} serviços elegíveis
          </div>
          <div>
            <strong>Excluídos:</strong> {trace.plan.solver.excluded.map((e) => `${e.service_id} (${e.reason})`).join("; ") || "nenhum"}
          </div>
          <div>
            <strong>Ações prioritárias:</strong> {trace.plan.top_actions.map((a) => a.title).join(" · ")}
          </div>
        </div>
      </details>

      <details className="fold">
        <summary>SHIELD — invariantes verificadas nesta resposta</summary>
        <Table
          head={["Invariante", "Resultado", "Código"]}
          rows={(trace.shield?.checks ?? []).map((c) => [
            c.invariant_id,
            <span key="r" className={`badge ${c.passed ? "ok" : "bad"}`}>
              {c.passed ? "passou" : "falhou"}
            </span>,
            c.reason_code ?? "—",
          ])}
        />
      </details>
    </>
  );
}
