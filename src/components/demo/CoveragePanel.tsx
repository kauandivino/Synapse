"use client";

/**
 * Cobertura da rede em Goiás (D22, visx) — visão de gestão para a banca. Calculada no navegador a partir
 * do mesmo arquivo público do mapa (public/geo/go_unidades.json): quantos dos 246 municípios têm cada
 * serviço e a que distância (em linha reta) cada município está da Delegacia da Mulher mais próxima.
 * Distância em linha reta subestima o caminho real: serve para comparar, não para planejar rota.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { Bar } from "@visx/shape";
import { Group } from "@visx/group";
import { scaleBand, scaleLinear } from "@visx/scale";
import { km, loadGeo, type GeoData } from "@/lib/geo";
import { ErrorNote, Table } from "./ui";

const INK = "#5c4d6a";
const MARK = "#6a3fb0";
const MARK_HOVER = "#4f2a8c";
const BINS = [
  { label: "Na cidade", max: 0.001 },
  { label: "até 25 km", max: 25 },
  { label: "25–50 km", max: 50 },
  { label: "50–100 km", max: 100 },
  { label: "100–200 km", max: 200 },
  { label: "mais de 200 km", max: Infinity },
];

interface Row {
  label: string;
  value: number;
  detail: string;
}

/** Largura real do cartão: o texto do gráfico fica no tamanho da página, sem encolher com o SVG. */
function useWidth(): [React.RefObject<HTMLDivElement | null>, number] {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(360);
  useEffect(() => {
    if (!ref.current) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(260, Math.floor(entry.contentRect.width))));
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);
  return [ref, width];
}

function HBars({ rows, max, unit }: { rows: Row[]; max: number; unit: string }) {
  const [hover, setHover] = useState<number | null>(null);
  const [box, width] = useWidth();
  const labelW = Math.min(150, Math.round(width * 0.38));
  const rowH = 30;
  const height = rows.length * rowH + 8;
  const x = scaleLinear({ domain: [0, max], range: [0, width - labelW - 40] });
  const y = scaleBand({ domain: rows.map((r) => r.label), range: [0, rows.length * rowH], padding: 0.28 });
  return (
    <div ref={box} style={{ position: "relative" }}>
      <svg className="cov-chart" width={width} height={height} role="img" aria-label={rows.map((r) => `${r.label}: ${r.value} ${unit}`).join("; ")}>
        <Group top={4}>
          {rows.map((r, i) => {
            const w = Math.max(r.value > 0 ? 4 : 0, x(r.value));
            const top = y(r.label) ?? 0;
            const h = y.bandwidth();
            return (
              <g key={r.label} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
                {/* alvo de hover maior que a barra */}
                <rect x={0} y={top - 4} width={width} height={h + 8} fill="transparent" />
                <text x={labelW - 8} y={top + h / 2} dy="0.35em" textAnchor="end" fontSize={13} fill={INK}>
                  {r.label}
                </text>
                <Bar x={labelW} y={top} width={w} height={h} rx={4} fill={hover === i ? MARK_HOVER : MARK} />
                <text x={labelW + w + 6} y={top + h / 2} dy="0.35em" fontSize={13} fontWeight={700} fill={INK}>
                  {r.value}
                </text>
              </g>
            );
          })}
        </Group>
      </svg>
      {hover !== null && (
        <div className="notice neutral small" style={{ position: "absolute", right: 0, top: -6, pointerEvents: "none", maxWidth: 280 }}>
          <strong>{rows[hover].label}</strong>: {rows[hover].detail}
        </div>
      )}
    </div>
  );
}

export function CoveragePanel() {
  const [data, setData] = useState<GeoData | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    loadGeo()
      .then(setData)
      .catch(() => setError("Não foi possível carregar public/geo/go_unidades.json."));
  }, []);

  const stats = useMemo(() => {
    if (!data) return null;
    const total = data.municipalities.length;
    const byKind = data.kinds.map((k) => {
      const covered = new Set(data.units.filter((u) => u.kind === k.id).map((u) => u.ibge));
      return { label: k.short, value: covered.size, detail: `${covered.size} de ${total} municípios têm ao menos uma unidade` };
    });
    const nearest = (kind: string) =>
      data.municipalities.map((m) => {
        const units = data.units.filter((u) => u.kind === kind);
        if (units.some((u) => u.ibge === m.ibge)) return { m, d: 0 };
        return { m, d: Math.min(...units.map((u) => km(m, u))) };
      });
    const deam = data.units.some((u) => u.kind === "deam") ? nearest("deam") : [];
    const vs = nearest("violencia_sexual");
    const hist = (list: { d: number }[]) =>
      BINS.map((b, i) => {
        const lo = i === 0 ? -1 : BINS[i - 1].max;
        const n = list.filter((x) => x.d > lo && x.d <= b.max).length;
        return { label: b.label, value: n, detail: `${n} municípios` };
      });
    const far = (list: { m: { name: string }; d: number }[], limit: number) =>
      list
        .filter((x) => x.d > limit)
        .sort((a, b) => b.d - a.d)
        .slice(0, 8);
    return { total, byKind, deam, vs, deamHist: deam.length ? hist(deam) : null, vsHist: hist(vs), farDeam: far(deam, 100), farVs: far(vs, 100) };
  }, [data]);

  if (!data || !stats) return <ErrorNote error={error} />;
  const withoutDeam = stats.deam.filter((x) => x.d > 0).length;
  return (
    <div className="stack">
      <div className="card stack">
        <h2>Cobertura da rede em Goiás</h2>
        <p className="muted" style={{ margin: 0 }}>
          {data.units.length} unidades públicas de fontes oficiais (consulta em {data.consulted_at.split("-").reverse().join("/")}), {stats.total}{" "}
          municípios. Distâncias em linha reta, do centro de cada município à unidade mais próxima: o caminho real é maior.
        </p>
        <div className="cov-kpis">
          <div className="cov-kpi">
            <strong>{data.units.length}</strong>
            <span className="small muted">unidades no mapa</span>
          </div>
          {stats.deam.length > 0 && (
            <div className="cov-kpi">
              <strong>{withoutDeam}</strong>
              <span className="small muted">municípios sem Delegacia da Mulher</span>
            </div>
          )}
          <div className="cov-kpi">
            <strong>{stats.vs.filter((x) => x.d > 50).length}</strong>
            <span className="small muted">municípios a mais de 50 km de atendimento à violência sexual</span>
          </div>
        </div>
      </div>
      <div className="cov-grid">
        <div className="card stack tight">
          <h3 style={{ margin: 0 }}>Municípios com o serviço (de {stats.total})</h3>
          <HBars rows={stats.byKind} max={stats.total} unit="municípios" />
        </div>
        {stats.deamHist && (
          <div className="card stack tight">
            <h3 style={{ margin: 0 }}>Distância até a Delegacia da Mulher mais próxima</h3>
            <HBars rows={stats.deamHist} max={Math.max(...stats.deamHist.map((r) => r.value))} unit="municípios" />
          </div>
        )}
        <div className="card stack tight">
          <h3 style={{ margin: 0 }}>Distância até atendimento à violência sexual (saúde)</h3>
          <HBars rows={stats.vsHist} max={Math.max(...stats.vsHist.map((r) => r.value))} unit="municípios" />
        </div>
      </div>
      <details className="card">
        <summary>Tabela: municípios mais distantes (mais de 100 km)</summary>
        <Table
          head={["Município", "Até a DEAM (km)", "Até violência sexual (km)"]}
          rows={[...new Set([...stats.farDeam, ...stats.farVs].map((x) => x.m.name))].map((name) => [
            name,
            String(Math.round(stats.deam.find((x) => x.m.name === name)?.d ?? 0)),
            String(Math.round(stats.vs.find((x) => x.m.name === name)?.d ?? 0)),
          ])}
        />
      </details>
    </div>
  );
}
