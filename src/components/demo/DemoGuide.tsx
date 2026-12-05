"use client";

/**
 * Abertura do console para a banca: números de impacto, casos prontos na jornada e roteiro de 3 minutos.
 * Os números de cobertura vêm do arquivo público do mapa (mesma conta do painel "Cobertura em Goiás").
 */

import { useEffect, useState } from "react";
import { km, loadGeo } from "@/lib/geo";
import { DEMO_CASES } from "@/lib/demoCases";

const STEPS = [
  ["Jornada", "Abra um caso pronto abaixo (ou converse do zero em “Abrir jornada da mulher”)."],
  ["Resultado", "Nível em palavras e próximo passo. Toque em “Abrir análise completa”."],
  ["Análise", "Abas Agora, Entender (mitos e verdades), Agir (direitos) e Rede de apoio (use “Ver com pessoas de exemplo”)."],
  ["Mapa", "Na tela inicial, “Serviços no mapa”: escolha Cavalcante e veja a DEAM mais próxima a 122 km."],
  ["Cofre", "“Meu cofre” → “Ver exemplo”: diário, plano e, no cofre real, o disfarce “Caderno de Receitas”."],
  ["Gestão", "Aqui no console: Cobertura em Goiás, RODA (simular) e Gestor (ORCHESTRA)."],
];

export function DemoGuide() {
  const [stats, setStats] = useState<{ units: number; noDeam: number; far: number } | null>(null);
  useEffect(() => {
    loadGeo()
      .then((d) => {
        const deam = d.units.filter((u) => u.kind === "deam");
        const withDeam = new Set(deam.map((u) => u.ibge));
        const far = d.municipalities.filter((m) => !withDeam.has(m.ibge) && Math.min(...deam.map((u) => km(m, u))) > 50).length;
        setStats({ units: d.units.length, noDeam: d.municipalities.length - withDeam.size, far });
      })
      .catch(() => setStats(null));
  }, []);
  return (
    <div className="stack">
      <div className="impact-strip">
        <div>
          <strong>{stats ? `${stats.noDeam} de 246` : "…"}</strong>
          <span>municípios de Goiás sem Delegacia da Mulher</span>
        </div>
        <div>
          <strong>{stats ? stats.far : "…"}</strong>
          <span>municípios a mais de 50 km (linha reta) da DEAM mais próxima</span>
        </div>
        <div>
          <strong>{stats ? stats.units : "…"}</strong>
          <span>unidades públicas no mapa, todas de fonte oficial</span>
        </div>
        <div>
          <strong>339</strong>
          <span>testes automatizados, com prova formal das regras</span>
        </div>
      </div>
      <div className="grid-cards">
        <div className="card stack tight">
          <h3 style={{ margin: 0 }}>Casos prontos na jornada da mulher</h3>
          <p className="small muted" style={{ margin: 0 }}>
            A conversa responde sozinha, com respostas fictícias, pelo motor real. Leva poucos segundos.
          </p>
          {DEMO_CASES.map((c) => (
            <a key={c.id} className="btn secondary" href={`/?caso=${c.id}`}>
              <strong>{c.title}</strong>&nbsp;<span className="small muted">· {c.hint}</span>
            </a>
          ))}
        </div>
        <div className="card stack tight">
          <h3 style={{ margin: 0 }}>Roteiro de 3 minutos</h3>
          <ol className="demo-steps">
            {STEPS.map(([t, d]) => (
              <li key={t}>
                <strong>{t}.</strong> {d}
              </li>
            ))}
          </ol>
        </div>
      </div>
    </div>
  );
}
