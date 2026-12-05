"use client";

/**
 * Constelação em anel (estilo diagrama de cordas): cada ponto do que ela contou ocupa um lugar no
 * anel, agrupado pelo eixo (arcos coloridos), e cada conexão (padrão) liga pontos de eixos diferentes
 * por dentro do anel. Mostra o que nenhuma resposta diz sozinha. Passar o dedo ou o cursor numa
 * conexão destaca os pontos que ela junta; a lista abaixo diz o mesmo em texto.
 */

import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import type { ConstellationView, PatternView } from "@/lib/contracts";

const SHORT: Record<string, string> = {
  vinculo: "Quem é",
  acontecimentos: "O que acontece",
  tempo: "Tempo",
  convivencia: "Convivência",
  pessoas: "Pessoas",
  voce: "Você",
  recursos: "Recursos",
  momento: "Seu momento",
};
const AXIS_COLOR = ["#b493e2", "#f19ccd", "#6f80e0", "#d9c7b0", "#9d72d4", "#e077b6", "#4b5fd0", "#cbb2ee"];
const PALETTE = ["#ad3479", "#4b5fd0", "#6b3fae", "#e077b6", "#3f56b5", "#9d72d4", "#6d1240", "#6f80e0"];

function shorten(text: string, size = 24): string {
  return text.length > size ? `${text.slice(0, size - 1)}…` : text;
}

export function Constellation({ view, patterns }: { view: ConstellationView; patterns: PatternView[] }) {
  const [active, setActive] = useState<string | null>(null);
  // Tela estreita: só o anel e as cordas (os rótulos ficariam ilegíveis); os detalhes estão nos cartões abaixo.
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const query = window.matchMedia("(max-width: 560px)");
    const update = () => setNarrow(query.matches);
    update();
    query.addEventListener("change", update);
    return () => query.removeEventListener("change", update);
  }, []);
  const C = 275; // centro
  const R = 134; // raio do anel de pontos

  const layout = useMemo(() => {
    const order = Object.fromEntries(view.axes.map((a, i) => [a.axis_id, i]));
    const nodes = [...view.nodes].sort((a, b) => (order[a.axis_id] ?? 0) - (order[b.axis_id] ?? 0));
    const groups = new Set(nodes.map((n) => n.axis_id)).size;
    const gap = 0.6; // vão entre eixos, em "lugares"
    const slots = Math.max(nodes.length + groups * gap, 1);
    const step = (2 * Math.PI) / slots;
    const positions: Record<string, { angle: number; x: number; y: number }> = {};
    const arcs: { axis: string; from: number; to: number; color: string }[] = [];
    let cursor = -Math.PI / 2 + (gap * step) / 2;
    let current: string | null = null;
    for (const node of nodes) {
      if (node.axis_id !== current) {
        if (current !== null) cursor += gap * step;
        current = node.axis_id;
        arcs.push({ axis: node.axis_id, from: cursor, to: cursor, color: AXIS_COLOR[(order[node.axis_id] ?? 0) % AXIS_COLOR.length] });
      }
      const angle = cursor + step / 2;
      positions[node.id] = { angle, x: C + R * Math.cos(angle), y: C + R * Math.sin(angle) };
      arcs[arcs.length - 1].to = cursor + step;
      cursor += step;
    }
    return { nodes, positions, arcs };
  }, [view]);

  const linked = patterns.filter((p) => p.state === "presente" && view.links.some((l) => l.pattern_id === p.pattern_id));
  const color = (patternId: string) => PALETTE[Math.max(0, linked.findIndex((p) => p.pattern_id === patternId)) % PALETTE.length];
  const highlighted = active ? new Set(view.links.filter((l) => l.pattern_id === active).flatMap((l) => [l.source, l.target])) : null;

  if (!view.nodes.length) {
    return <p className="small muted">Ainda não há pontos suficientes para mostrar conexões. Conte mais em qualquer tema.</p>;
  }

  const arcPath = (from: number, to: number, r: number) => {
    const large = to - from > Math.PI ? 1 : 0;
    return `M ${C + r * Math.cos(from)} ${C + r * Math.sin(from)} A ${r} ${r} 0 ${large} 1 ${C + r * Math.cos(to)} ${C + r * Math.sin(to)}`;
  };

  return (
    <figure className="constellation" aria-label={`${view.nodes.length} pontos e ${view.links.length} conexões entre os temas.`}>
      <svg viewBox={narrow ? `${C - R - 24} ${C - R - 24} ${2 * (R + 24)} ${2 * (R + 24)}` : "0 0 550 550"} role="img" aria-hidden="true">
        <circle cx={C} cy={C} r={R} fill="none" stroke="#efe6f7" strokeWidth="1" />
        {layout.arcs.map((arc) => (
          <path key={arc.axis} d={arcPath(arc.from + 0.02, arc.to - 0.02, R - 10)} fill="none" stroke={arc.color} strokeWidth="8" strokeLinecap="round" />
        ))}
        {view.links.map((link, i) => {
          const a = layout.positions[link.source];
          const b = layout.positions[link.target];
          if (!a || !b) return null;
          const dim = active !== null && active !== link.pattern_id;
          return (
            <motion.path
              key={`${link.pattern_id}-${i}`}
              d={`M ${a.x} ${a.y} Q ${C} ${C} ${b.x} ${b.y}`}
              fill="none"
              stroke={color(link.pattern_id)}
              strokeWidth={active === link.pattern_id ? 3.6 : 2.2}
              strokeOpacity={dim ? 0.12 : 0.8}
              strokeLinecap="round"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ duration: 0.8, delay: 0.05 * i }}
            />
          );
        })}
        {layout.nodes.map((node, i) => {
          const p = layout.positions[node.id];
          const dim = highlighted !== null && !highlighted.has(node.id);
          const right = Math.cos(p.angle) >= 0;
          const deg = (p.angle * 180) / Math.PI;
          const lx = C + (R + 12) * Math.cos(p.angle);
          const ly = C + (R + 12) * Math.sin(p.angle);
          return (
            <motion.g key={node.id} initial={{ opacity: 0 }} animate={{ opacity: dim ? 0.25 : 1 }} transition={{ delay: 0.03 * i }}>
              <circle
                cx={p.x}
                cy={p.y}
                r="6.5"
                fill={node.kind === "falta" ? "#fff" : node.kind === "fator" ? "#ad3479" : "#6b3fae"}
                stroke={node.kind === "falta" ? "#ad3479" : "#fff"}
                strokeWidth={node.kind === "falta" ? 2 : 1.5}
                strokeDasharray={node.kind === "falta" ? "2 2" : undefined}
              />
              {narrow ? (
                <title>{node.label}</title>
              ) : (
                <text
                  x={lx}
                  y={ly}
                  dominantBaseline="middle"
                  textAnchor={right ? "start" : "end"}
                  transform={`rotate(${right ? deg : deg + 180} ${lx} ${ly})`}
                  className="const-label"
                >
                  {shorten(node.label)}
                </text>
              )}
            </motion.g>
          );
        })}
        <circle cx={C} cy={C} r="13" fill="#2b1645" />
        <circle cx={C} cy={C} r="8.5" fill="none" stroke="#f19ccd" strokeDasharray="2 2" />
      </svg>
      <figcaption>
        <ul className="const-axes" aria-label="Eixos">
          {layout.arcs.map((arc) => (
            <li key={arc.axis}>
              <span className="const-axis-swatch" style={{ background: arc.color }} aria-hidden="true" />
              {SHORT[arc.axis] ?? arc.axis}
            </li>
          ))}
        </ul>
        <ul className="const-legend">
          {linked.map((p) => (
            <li key={p.pattern_id}>
              <button
                type="button"
                className={`const-key ${active === p.pattern_id ? "on" : ""}`}
                aria-pressed={active === p.pattern_id}
                onMouseEnter={() => setActive(p.pattern_id)}
                onMouseLeave={() => setActive(null)}
                onFocus={() => setActive(p.pattern_id)}
                onBlur={() => setActive(null)}
                onClick={() => setActive(active === p.pattern_id ? null : p.pattern_id)}
              >
                <span className="swatch" style={{ background: color(p.pattern_id) }} aria-hidden="true" />
                {p.title}
                <span className="small muted"> · liga {p.axes.map((a) => SHORT[a] ?? a).join(", ")}</span>
              </button>
            </li>
          ))}
          <li className="const-note small muted">
            Pontos cheios: o que você contou · pontilhados: o que falta (por exemplo, alguém de confiança).
            {narrow ? " Toque numa conexão para destacar; os detalhes estão nos cartões abaixo." : ""}
          </li>
        </ul>
      </figcaption>
    </figure>
  );
}
