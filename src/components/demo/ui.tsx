import type { ReactNode } from "react";

export const LEVEL_NAMES: Record<number, string> = { 1: "Atenção", 2: "Moderado", 3: "Alto", 4: "Crítico / iminente" };

export function LevelBadge({ level }: { level: number | null }) {
  if (level === null) return <span className="badge">Incompleta</span>;
  return (
    <span className={`badge lvl-${level}`} style={{ border: "1px solid currentColor" }}>
      N{level} · {LEVEL_NAMES[level]}
    </span>
  );
}

export function TruthValue({ value }: { value: "T" | "F" | "U" }) {
  const label = { T: "verdadeira", F: "falsa", U: "indeterminada" }[value];
  return (
    <span className={`tv ${value}`} title={label}>
      {value}
    </span>
  );
}

export function Table({ head, rows }: { head: ReactNode[]; rows: ReactNode[][] }) {
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={i}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function Bars({ rows, unit, max }: { rows: { label: string; value: number; alt?: boolean; note?: string }[]; unit: string; max?: number }) {
  const top = max ?? Math.max(1, ...rows.map((r) => r.value));
  return (
    <div className="bars" role="list">
      {rows.map((row) => (
        <div className="bar-row" role="listitem" key={row.label}>
          <span>{row.label}</span>
          <div className="bar-track" aria-hidden="true">
            <div className={`bar-fill ${row.alt ? "alt" : ""}`} style={{ width: `${Math.min(100, (row.value / top) * 100)}%` }} />
          </div>
          <span>
            {row.value.toLocaleString("pt-BR", { maximumFractionDigits: 1 })}
            {unit}
            {row.note ? ` ${row.note}` : ""}
          </span>
        </div>
      ))}
    </div>
  );
}

export function Loading({ what }: { what: string }) {
  return <p className="muted">Carregando {what}…</p>;
}

export function ErrorNote({ error }: { error: string | null }) {
  return error ? <div className="notice alert">{error}</div> : null;
}
