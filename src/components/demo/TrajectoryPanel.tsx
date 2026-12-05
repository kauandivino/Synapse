"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { TrajectoryRun } from "@/lib/demoTypes";
import { ErrorNote, LevelBadge, Loading } from "./ui";

export function TrajectoryPanel({ demoKey }: { demoKey: string | null }) {
  const [list, setList] = useState<{ id: string; title: string; description: string }[] | null>(null);
  const [run, setRun] = useState<TrajectoryRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<{ trajectories: { id: string; title: string; description: string }[] }>("/api/demo/trajectories", demoKey)
      .then((data) => setList(data.trajectories))
      .catch((e: Error) => setError(e.message));
  }, [demoKey]);

  const open = (id: string) =>
    api
      .get<TrajectoryRun>(`/api/demo/trajectories/${id}`, demoKey)
      .then(setRun)
      .catch((e: Error) => setError(e.message));

  return (
    <div className="grid-2">
      <aside className="card stack">
        <h2>Trajetórias sintéticas</h2>
        <p className="small muted">
          SENTINEL: estado da sessão por eventos (S<sub>t+1</sub> = T(S<sub>t</sub>, evento)). ORCHESTRA: ciclo de encaminhamento simulado.
        </p>
        <ErrorNote error={error} />
        {!list && !error && <Loading what="trajetórias" />}
        {list?.map((t) => (
          <button key={t.id} type="button" className={`btn secondary ${run?.id === t.id ? "selected" : ""}`} onClick={() => open(t.id)}>
            {t.id} — {t.title}
          </button>
        ))}
      </aside>
      <section className="stack">
        {!run && <div className="card muted">Escolha uma trajetória.</div>}
        {run && (
          <div className="card stack">
            <h2>{run.title}</h2>
            <p className="muted">{run.description}</p>
            <span className={`badge ${run.all_invariants_hold ? "ok" : "bad"}`}>
              {run.all_invariants_hold ? "Invariante mantida: encaminhamento nunca reduz o nível" : "Invariante violada"}
            </span>
            <div className="timeline">
              {run.steps.map((step) => (
                <div key={step.label} className="stack" style={{ gap: "0.3rem" }}>
                  <div className="row">
                    <strong>{step.label}</strong> <LevelBadge level={step.level} />
                    <span className="small muted">
                      [{step.lower}, {step.upper}] · {step.sufficiency} · {step.decisive_rules.join(", ") || "sem regra disparada"}
                    </span>
                  </div>
                  {step.narrative && <div className="small">{step.narrative}</div>}
                  {step.notes.map((note) => (
                    <div key={note} className="small muted">
                      • {note}
                    </div>
                  ))}
                  {step.referrals.length > 0 && (
                    <div className="small">
                      {step.referrals.map((r) => (
                        <div key={r.referral_id}>
                          <span className="badge">{r.status}</span> {r.referral_id}: {r.service_name}
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="small">
                    <strong>Ações:</strong> {step.top_actions.join(" · ")}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
