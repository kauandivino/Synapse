"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { CasePanel } from "./CasePanel";
import { ExtractionPanel } from "./ExtractionPanel";
import { KnowledgePanel } from "./KnowledgePanel";
import { LabPanel } from "./LabPanel";
import { ManagerPanel } from "./ManagerPanel";
import { RodaPanel } from "./RodaPanel";
import { CoveragePanel } from "./CoveragePanel";
import { DemoGuide } from "./DemoGuide";
import { TrajectoryPanel } from "./TrajectoryPanel";

const TABS = [
  { id: "caso", label: "Caso técnico (profissional)" },
  { id: "extracao", label: "Extração (PRISM)" },
  { id: "trajetorias", label: "Trajetórias (SENTINEL)" },
  { id: "gestor", label: "Gestor (ORCHESTRA)" },
  { id: "laboratorio", label: "Laboratório (SYNTHSAFE)" },
  { id: "roda", label: "Rede de apoio, fase 2 (RODA)" },
  { id: "cobertura", label: "Cobertura em Goiás (mapa)" },
  { id: "conhecimento", label: "Base de conhecimento" },
] as const;

type TabId = (typeof TABS)[number]["id"];

interface Health {
  demo_enabled: boolean;
  demo_requires_code: boolean;
  llm_configured: boolean;
  knowledge_version: string;
}

/** Console demonstrativo para a banca: somente dados sintéticos, isolado da jornada da mulher. */
export function DemoConsole() {
  const [health, setHealth] = useState<Health | null>(null);
  const [demoKey, setDemoKey] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [tab, setTab] = useState<TabId>("caso");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<Health>("/api/health")
      .then(setHealth)
      .catch(() => setError("API indisponível. Inicie o backend (uvicorn) ou verifique o deploy."));
  }, []);

  const needsCode = health?.demo_requires_code && !demoKey;

  return (
    <>
      <div className="banner">Modo demonstrativo · somente casos sintéticos · não exibe dados de sessões reais</div>
      <header className="topbar wide">
        <div className="topbar-inner">
          <span className="brand">AEGIS · console técnico</span>
          <a className="btn ghost" href="/">
            Abrir jornada da mulher
          </a>
        </div>
      </header>
      <main className="shell wide stack">
        {error && <div className="notice alert">{error}</div>}
        {health && !health.demo_enabled && <div className="notice alert">Modo demonstrativo desativado neste ambiente.</div>}
        {needsCode && (
          <form
            className="card stack"
            style={{ maxWidth: 420 }}
            onSubmit={(e) => {
              e.preventDefault();
              setDemoKey(draft.trim() || null);
            }}
          >
            <h1>Acesso restrito à banca</h1>
            <label htmlFor="codigo">Código de acesso</label>
            <input id="codigo" type="password" value={draft} onChange={(e) => setDraft(e.target.value)} autoComplete="off" />
            <button type="submit" className="btn primary">
              Entrar
            </button>
          </form>
        )}
        {health?.demo_enabled && !needsCode && (
          <>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <h1 style={{ margin: 0 }}>Trilha técnica do AEGIS</h1>
              <span className="small muted">
                base {health.knowledge_version} · LLM {health.llm_configured ? "configurado (Groq · gpt-oss)" : "desativado (fluxo por botões)"}
              </span>
            </div>
            <DemoGuide />
            <nav className="tabs" aria-label="Painéis">
              {TABS.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  className={`btn secondary ${tab === t.id ? "selected" : ""}`}
                  aria-current={tab === t.id ? "page" : undefined}
                  onClick={() => setTab(t.id)}
                >
                  {t.label}
                </button>
              ))}
            </nav>
            {tab === "caso" && <CasePanel demoKey={demoKey} />}
            {tab === "extracao" && <ExtractionPanel demoKey={demoKey} />}
            {tab === "trajetorias" && <TrajectoryPanel demoKey={demoKey} />}
            {tab === "gestor" && <ManagerPanel demoKey={demoKey} />}
            {tab === "laboratorio" && <LabPanel demoKey={demoKey} />}
            {tab === "roda" && <RodaPanel demoKey={demoKey} />}
            {tab === "cobertura" && <CoveragePanel />}
            {tab === "conhecimento" && <KnowledgePanel demoKey={demoKey} />}
          </>
        )}
      </main>
    </>
  );
}
