"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ErrorNote, Loading, Table } from "./ui";

interface Knowledge {
  knowledge_version: string;
  rules_version: string;
  knowledge_hash: string;
  status: string;
  rules: { id: string; level: number; title: string; rationale: string; concepts: string[]; source_ids: string[] }[];
  concepts: { id: string; label: string; tier: string; fonar_ref: string | null; complementary: boolean }[];
  sources: { id: string; title: string; url: string | null; verification: string; verification_note: string | null }[];
  services: { service_id: string; name: string; verification_status: string; verification_note: string | null }[];
  exclusions: { item: string; reason: string }[];
}

export function KnowledgePanel({ demoKey }: { demoKey: string | null }) {
  const [kb, setKb] = useState<Knowledge | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<Knowledge>("/api/demo/knowledge", demoKey)
      .then(setKb)
      .catch((e: Error) => setError(e.message));
  }, [demoKey]);

  if (error) return <ErrorNote error={error} />;
  if (!kb) return <Loading what="base de conhecimento" />;

  const rulesByConcept = new Map<string, string[]>();
  kb.rules.forEach((r) => r.concepts.forEach((c) => rulesByConcept.set(c, [...(rulesByConcept.get(c) ?? []), r.id])));

  return (
    <div className="stack">
      <div className="card">
        <h2>Base de conhecimento versionada</h2>
        <p className="small muted" style={{ margin: 0 }}>
          Versão {kb.knowledge_version} · regras {kb.rules_version} · hash {kb.knowledge_hash} · status: {kb.status}
        </p>
      </div>

      <details className="fold" open>
        <summary>Mapa FONAR → conceito → regra (requisito R02)</summary>
        <Table
          head={["Item do FONAR", "Conceito", "Tier", "Regras"]}
          rows={kb.concepts.map((c) => [
            c.fonar_ref ?? <span key="c" className="badge warn">complementar</span>,
            c.label,
            c.tier,
            (rulesByConcept.get(c.id) ?? []).join(", ") || "—",
          ])}
        />
      </details>

      <details className="fold">
        <summary>Regras experimentais e justificativas</summary>
        <Table
          head={["Regra", "Nível", "Justificativa", "Fontes"]}
          rows={kb.rules.map((r) => [
            <strong key="i">
              {r.id} {r.title}
            </strong>,
            r.level,
            r.rationale,
            r.source_ids.join(", "),
          ])}
        />
      </details>

      <details className="fold">
        <summary>Fontes e situação de verificação</summary>
        <Table
          head={["Fonte", "Verificação", "Nota"]}
          rows={kb.sources.map((s) => [
            s.url ? (
              <a key="a" href={s.url} target="_blank" rel="noopener noreferrer">
                {s.id} — {s.title}
              </a>
            ) : (
              `${s.id} — ${s.title}`
            ),
            <span key="v" className={`badge ${s.verification === "verificado" ? "ok" : "warn"}`}>
              {s.verification}
            </span>,
            s.verification_note ?? "",
          ])}
        />
      </details>

      <details className="fold">
        <summary>Catálogo de serviços (curadoria)</summary>
        <Table
          head={["Serviço", "Situação", "Nota"]}
          rows={kb.services.map((s) => [
            s.name,
            <span key="v" className={`badge ${s.verification_status === "verificado" ? "ok" : "warn"}`}>
              {s.verification_status}
            </span>,
            s.verification_note ?? "",
          ])}
        />
      </details>

      <details className="fold">
        <summary>Exclusões deliberadas (minimização de dados)</summary>
        <ul>
          {kb.exclusions.map((e) => (
            <li key={e.item}>
              <strong>{e.item}:</strong> {e.reason}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}
