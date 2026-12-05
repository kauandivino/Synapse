"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { SimulationResult } from "@/lib/demoTypes";
import { Bars, ErrorNote, Table } from "./ui";

const SCENARIOS = ["fifo", "prioridade", "prioridade_mais_capacidade"];

export function ManagerPanel({ demoKey }: { demoKey: string | null }) {
  const [results, setResults] = useState<SimulationResult[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async () => {
    setBusy(true);
    setError(null);
    try {
      const data = await api.post<{ results: SimulationResult[] }>(
        "/api/manager/simulate",
        { scenario_ids: SCENARIOS, replications: 20 },
        demoKey,
        60_000,
      );
      setResults(data.results);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="stack">
      <div className="card stack">
        <h2>Gêmeo digital demonstrativo da rede (ORCHESTRA)</h2>
        <p className="muted">
          Simulação de eventos discretos (SimPy) com três instituições fictícias, filas e tempos de atendimento. Compara atender por ordem
          de chegada com priorizar pela estratificação do AEGIS. Somente indicadores agregados; nenhum dado individual.
        </p>
        <button type="button" className="btn primary" onClick={run} disabled={busy}>
          {busy ? "Simulando 3 cenários × 20 replicações…" : "Simular cenários"}
        </button>
        <ErrorNote error={error} />
      </div>

      {results && (
        <>
          <div className="grid-cards">
            {["4", "3"].map((level) => (
              <div className="card stack" key={level}>
                <h3>Nível {level}: tempo médio até a conclusão (h)</h3>
                <Bars
                  unit=" h"
                  rows={results.map((r, i) => ({
                    label: r.rotulo,
                    value: r.por_nivel[level].tempo_ate_conclusao_h.media,
                    alt: i === 0,
                    note: `±${r.por_nivel[level].tempo_ate_conclusao_h.ic95}`,
                  }))}
                />
                <h3>Concluídos dentro do prazo ({results[0].por_nivel[level].prazo_h} h)</h3>
                <Bars
                  unit="%"
                  max={100}
                  rows={results.map((r, i) => ({ label: r.rotulo, value: r.por_nivel[level].dentro_do_prazo_pct.media, alt: i === 0 }))}
                />
              </div>
            ))}
          </div>
          <div className="card stack">
            <h3>Utilização e espera por instituição</h3>
            <Table
              head={["Cenário", "Instituição", "Capacidade", "Utilização", "Espera média"]}
              rows={results.flatMap((r) =>
                Object.values(r.por_instituicao).map((inst) => [
                  r.rotulo,
                  inst.rotulo,
                  inst.capacidade,
                  `${inst.utilizacao_pct.media}%`,
                  `${inst.espera_media_h.media} h (±${inst.espera_media_h.ic95})`,
                ]),
              )}
            />
            <p className="small muted">
              {results[0].aviso} Média de {results[0].replicacoes} replicações com IC 95%, horizonte de {results[0].horizonte_dias} dias.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
