"use client";

/**
 * Ecomapa (Hartman, 1978): ela no centro e as pessoas à volta, com as convenções do serviço social —
 * linha cheia e grossa para quem ajuda, linha em zigue-zague para quem causa mal, tracejada para quem
 * também corre risco. Só tipo e papel: nenhum nome. Uma lista acessível acompanha o desenho.
 */

import { motion } from "motion/react";
import type { PersonView } from "@/lib/contracts";

const COLOR = {
  ajuda: "#4b5fd0",
  machuca: "#ad3479",
  risco: "#e077b6",
  neutro: "#9d72d4",
  ink: "#2b1645",
};

type Tone = keyof typeof COLOR;

function toneOf(roles: string[]): Tone {
  if (roles.includes("machuca")) return "machuca";
  if (roles.includes("em_risco")) return "risco";
  if (roles.includes("ajuda")) return "ajuda";
  return "neutro";
}

/** Zigue-zague entre dois pontos (convenção do ecomapa para relação de conflito). */
function zigzag(x1: number, y1: number, x2: number, y2: number, step = 9, amp = 5): string {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const length = Math.hypot(dx, dy);
  const n = Math.max(2, Math.floor(length / step));
  const ux = dx / length;
  const uy = dy / length;
  const points = [`${x1},${y1}`];
  for (let i = 1; i < n; i += 1) {
    const side = i % 2 === 0 ? -1 : 1;
    points.push(`${x1 + ux * (length * i) / n - uy * amp * side},${y1 + uy * (length * i) / n + ux * amp * side}`);
  }
  points.push(`${x2},${y2}`);
  return points.join(" ");
}

function shorten(text: string, size = 16): string {
  return text.length > size ? `${text.slice(0, size - 1)}…` : text;
}

export function Ecomap({
  mainLabel,
  mainLivesWith,
  people,
}: {
  mainLabel: string | null;
  mainLivesWith: boolean | null;
  people: PersonView[];
}) {
  const cx = 200;
  const cy = 190;
  const center = 34;
  const nodes = [
    ...(mainLabel ? [{ id: "main", label: shorten(mainLabel, 26), tone: "machuca" as Tone, lives: mainLivesWith === true, main: true }] : []),
    ...people.map((p) => ({ id: p.pid, label: shorten(p.kind_label, 22), tone: toneOf(p.roles), lives: p.roles.includes("convive"), main: false })),
  ];
  const radius = nodes.length > 6 ? 148 : 132;
  const placed = nodes.map((node, i) => {
    const angle = -Math.PI / 2 + (i * 2 * Math.PI) / Math.max(nodes.length, 1) + (nodes.length === 1 ? Math.PI / 4 : 0);
    return { ...node, x: cx + radius * Math.cos(angle), y: cy + radius * Math.sin(angle) };
  });
  const description = [
    mainLabel ? `Quem causa mal: ${mainLabel}${mainLivesWith ? ", mora com você" : ""}.` : "",
    ...people.map((p) => `${p.label}: ${p.role_labels.join(", ")}.`),
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <figure className="ecomap" aria-label={description || "Mapa ainda vazio"}>
      <svg viewBox="0 0 400 380" role="img" aria-hidden="true">
        <defs>
          <pattern id="eco-dots" width="6" height="6" patternUnits="userSpaceOnUse">
            <circle cx="3" cy="3" r="0.9" fill="#cbb2ee" />
          </pattern>
        </defs>
        <circle cx={cx} cy={cy} r={radius + 24} fill="url(#eco-dots)" opacity="0.55" />
        <circle cx={cx} cy={cy} r={radius} fill="none" stroke="#e2d3f6" strokeDasharray="2 6" />
        {placed.map((node, i) => {
          const angle = Math.atan2(node.y - cy, node.x - cx);
          const sx = cx + (center + 4) * Math.cos(angle);
          const sy = cy + (center + 4) * Math.sin(angle);
          const ex = node.x - 26 * Math.cos(angle);
          const ey = node.y - 26 * Math.sin(angle);
          const color = COLOR[node.tone];
          // Linhas tracejadas só aparecem com fade: animar o "desenho" sobrescreveria o tracejado.
          const dashed = node.tone === "risco" || node.tone === "neutro";
          const common = dashed
            ? { initial: { opacity: 0 }, animate: { opacity: 1 }, transition: { delay: 0.1 * i, duration: 0.6 } }
            : { initial: { pathLength: 0, opacity: 0 }, animate: { pathLength: 1, opacity: 1 }, transition: { delay: 0.1 * i, duration: 0.6 } };
          if (node.tone === "machuca") {
            return <motion.polyline key={`l-${node.id}`} points={zigzag(sx, sy, ex, ey)} fill="none" stroke={color} strokeWidth="2.6" strokeLinejoin="round" {...common} />;
          }
          return (
            <motion.line
              key={`l-${node.id}`}
              x1={sx}
              y1={sy}
              x2={ex}
              y2={ey}
              stroke={color}
              strokeWidth={node.tone === "ajuda" ? 5 : 2.4}
              strokeDasharray={node.tone === "risco" ? "6 5" : node.tone === "neutro" ? "2 4" : undefined}
              strokeLinecap="round"
              {...common}
            />
          );
        })}
        <circle cx={cx} cy={cy} r={center} fill={COLOR.ink} />
        <circle cx={cx} cy={cy} r={center - 6} fill="none" stroke="#f19ccd" strokeWidth="1.5" strokeDasharray="3 3" />
        <text x={cx} y={cy + 6} textAnchor="middle" className="eco-center">
          VOCÊ
        </text>
        {placed.map((node, i) => (
          <motion.g key={node.id} initial={{ opacity: 0, scale: 0.6 }} animate={{ opacity: 1, scale: 1 }} transition={{ delay: 0.12 * i + 0.2 }}>
            {node.lives && <circle cx={node.x} cy={node.y} r="29" fill="none" stroke={COLOR[node.tone]} strokeWidth="1.5" />}
            <circle cx={node.x} cy={node.y} r="23" fill={node.tone === "machuca" ? "#fdebf5" : node.tone === "ajuda" ? "#e9ecfb" : node.tone === "risco" ? "#fdebf5" : "#f3ecfb"} stroke={COLOR[node.tone]} strokeWidth="2.2" />
            <text x={node.x} y={node.y + 5} textAnchor="middle" className="eco-glyph" fill={COLOR[node.tone]}>
              {node.main ? "!" : node.tone === "ajuda" ? "+" : node.tone === "risco" ? "~" : "·"}
            </text>
            <text x={node.x} y={node.y < cy - 20 ? node.y - 33 : node.y + 42} textAnchor="middle" className="eco-label">
              {node.label}
            </text>
          </motion.g>
        ))}
      </svg>
      <figcaption>
        <ul className="eco-legend">
          <li>
            <svg width="34" height="10" aria-hidden="true">
              <line x1="2" y1="5" x2="32" y2="5" stroke={COLOR.ajuda} strokeWidth="4" strokeLinecap="round" />
            </svg>
            ajuda você
          </li>
          <li>
            <svg width="34" height="10" aria-hidden="true">
              <polyline points={zigzag(2, 5, 32, 5, 6, 3)} fill="none" stroke={COLOR.machuca} strokeWidth="2" />
            </svg>
            causa mal
          </li>
          <li>
            <svg width="34" height="10" aria-hidden="true">
              <line x1="2" y1="5" x2="32" y2="5" stroke={COLOR.risco} strokeWidth="2.4" strokeDasharray="6 5" />
            </svg>
            também corre risco
          </li>
          <li>
            <svg width="16" height="16" aria-hidden="true">
              <circle cx="8" cy="8" r="6" fill="none" stroke={COLOR.neutro} strokeWidth="1.5" />
            </svg>
            anel: mora com você
          </li>
        </ul>
      </figcaption>
    </figure>
  );
}
