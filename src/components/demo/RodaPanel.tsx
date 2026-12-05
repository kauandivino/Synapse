"use client";

/**
 * RODA (D21) — laboratório da fase 2 da rede de apoio, só para a banca e só com dados fictícios.
 * Três papéis lado a lado: o serviço que convida, a participante e a mediadora. Mostra as garantias
 * de docs/rede_apoio.md funcionando: convite de uso único, apelido, sala fechada sem mediação, filtro
 * de saída, retenção por crise, apagar tudo.
 */

import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ErrorNote, Table } from "./ui";

interface RodaView {
  mediator_online: boolean;
  feed: { mid: string; pseudonym: string; text: string; minutes_ago: number; flagged: boolean }[];
  queue: { mid: string; pseudonym: string; text: string; reasons: string[]; support: string[]; minutes_ago: number }[];
  alerts: { pseudonym: string; reasons: string[]; mid: string }[];
  participants: number;
  invites_open: number;
  counters: { publicadas: number; retidas: number; bloqueadas: number; sala_fechada: number; por_motivo: Record<string, number> };
  services: { service_id: string; name: string }[];
  policy: { message_ttl_min: number; max_participants: number; stored: string };
}

interface PostResult {
  outcome: "publicada" | "retida" | "bloqueada" | "sala_fechada";
  reasons: string[];
  reason_texts: string[];
  support: string[];
  suggestion: string | null;
}

const OUTCOME: Record<PostResult["outcome"], string> = {
  publicada: "Publicada",
  retida: "Retida para a mediadora",
  bloqueada: "Bloqueada (não publicada, não guardada)",
  sala_fechada: "Sala fechada (sem mediadora)",
};

export function RodaPanel({ demoKey }: { demoKey: string | null }) {
  const [view, setView] = useState<RodaView | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [service, setService] = useState("");
  const [invite, setInvite] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [me, setMe] = useState<{ token: string; pseudonym: string } | null>(null);
  const [text, setText] = useState("");
  const [last, setLast] = useState<PostResult | null>(null);
  const [simulation, setSimulation] = useState<(PostResult & { pseudonym: string; text: string })[] | null>(null);

  const call = useCallback(
    async <T,>(fn: () => Promise<T>): Promise<T | null> => {
      setError(null);
      try {
        return await fn();
      } catch (e) {
        setError((e as Error).message);
        return null;
      }
    },
    [],
  );
  const refresh = useCallback(async () => {
    const data = await call(() => api.get<RodaView>("/api/demo/roda", demoKey));
    if (data) {
      setView(data);
      setService((s) => s || data.services[0]?.service_id || "");
    }
  }, [call, demoKey]);
  useEffect(() => {
    void refresh();
  }, [refresh]);

  const post = <T,>(path: string, body: unknown) => call(() => api.post<T>(path, body, demoKey));

  if (!view) return <ErrorNote error={error} />;

  return (
    <div className="stack">
      <div className="card stack">
        <h2>Rede de apoio, fase 2: roda fechada com mediação (laboratório)</h2>
        <p className="muted">
          Simulação com dados fictícios, fora da jornada da mulher. Mostra as garantias que um grupo real precisaria ter antes de existir, com
          uma organização parceira como responsável pelos dados (docs/rede_apoio.md). {view.policy.stored} Mensagens expiram em{" "}
          {view.policy.message_ttl_min} min; até {view.policy.max_participants} participantes.
        </p>
        <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn primary"
            onClick={async () => {
              const data = await post<{ results: (PostResult & { pseudonym: string; text: string })[] }>("/api/demo/roda/simular", {});
              if (data) setSimulation(data.results);
              await refresh();
            }}
          >
            Simular duas participantes fictícias
          </button>
          <button
            type="button"
            className="btn secondary"
            onClick={async () => {
              const data = await post<RodaView>("/api/demo/roda/reiniciar", {});
              if (data) setView(data);
              setMe(null);
              setInvite(null);
              setLast(null);
              setSimulation(null);
            }}
          >
            Reiniciar laboratório
          </button>
        </div>
        <ErrorNote error={error} />
        {simulation && (
          <Table
            head={["Participante", "Mensagem fictícia", "Desfecho", "Motivo"]}
            rows={simulation.map((r) => [r.pseudonym, r.text, OUTCOME[r.outcome], r.reasons.join(", ") || "—"])}
          />
        )}
      </div>

      <div className="grid-cards">
        <div className="card stack">
          <h3>1. Serviço convida</h3>
          <p className="small muted">Só serviços verificados com acompanhamento. O servidor guarda apenas o hash do código.</p>
          <select value={service} onChange={(e) => setService(e.target.value)} aria-label="Serviço que convida">
            {view.services.map((s) => (
              <option key={s.service_id} value={s.service_id}>
                {s.name}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="btn secondary"
            onClick={async () => {
              const data = await post<{ code: string; expires_in_h: number }>("/api/demo/roda/convite", { service_id: service });
              if (data) {
                setInvite(`${data.code} (vale ${data.expires_in_h} h, uso único)`);
                setCode(data.code);
              }
              await refresh();
            }}
          >
            Emitir convite
          </button>
          {invite && <code className="roda-code">{invite}</code>}
          <span className="small muted">Convites abertos: {view.invites_open}</span>
        </div>

        <div className="card stack">
          <h3>2. Participante</h3>
          {!me ? (
            <>
              <input value={code} onChange={(e) => setCode(e.target.value)} placeholder="Código do convite" aria-label="Código do convite" />
              <button
                type="button"
                className="btn secondary"
                onClick={async () => {
                  const data = await post<{ token: string; pseudonym: string }>("/api/demo/roda/entrar", { code });
                  if (data) setMe(data);
                  await refresh();
                }}
              >
                Entrar na roda
              </button>
            </>
          ) : (
            <>
              <p className="small" style={{ margin: 0 }}>
                Você é <strong>{me.pseudonym}</strong> (apelido gerado pelo sistema).
              </p>
              <textarea value={text} onChange={(e) => setText(e.target.value)} rows={3} maxLength={600} aria-label="Mensagem" />
              <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
                <button
                  type="button"
                  className="btn primary"
                  onClick={async () => {
                    const data = await post<PostResult>("/api/demo/roda/mensagem", { token: me.token, text });
                    if (data) {
                      setLast(data);
                      if (data.outcome !== "bloqueada") setText("");
                    }
                    await refresh();
                  }}
                >
                  Enviar
                </button>
                <button
                  type="button"
                  className="btn ghost"
                  onClick={async () => {
                    await post("/api/demo/roda/sair", { token: me.token });
                    setMe(null);
                    setLast(null);
                    await refresh();
                  }}
                >
                  Apagar tudo e sair
                </button>
              </div>
              {last && (
                <div className={`notice ${last.outcome === "publicada" ? "neutral" : "alert"} small`}>
                  <strong>{OUTCOME[last.outcome]}.</strong> {last.reason_texts.join(" ")}
                  {last.suggestion && (
                    <div style={{ marginTop: "0.4rem" }}>
                      Sugestão sem identificadores: <em>{last.suggestion}</em>{" "}
                      <button type="button" className="btn ghost small-btn" onClick={() => setText(last.suggestion ?? "")}>
                        Usar sugestão
                      </button>
                    </div>
                  )}
                  {last.support.length > 0 && <div>Canais: {last.support.join(" · ")}</div>}
                </div>
              )}
            </>
          )}
        </div>

        <div className="card stack">
          <h3>3. Mediadora</h3>
          <label className="row" style={{ gap: "0.5rem", alignItems: "center" }}>
            <input
              type="checkbox"
              checked={view.mediator_online}
              onChange={async (e) => {
                const data = await post<RodaView>("/api/demo/roda/mediadora", { online: e.target.checked });
                if (data) setView(data);
              }}
            />
            Mediadora presente (sem ela, a roda não publica nada)
          </label>
          {view.alerts.length > 0 && (
            <div className="notice alert small">
              {view.alerts.map((a) => (
                <div key={a.mid}>
                  Atenção a <strong>{a.pseudonym}</strong>: {a.reasons.join(", ")}
                </div>
              ))}
            </div>
          )}
          <strong className="small">Fila de revisão ({view.queue.length})</strong>
          {view.queue.map((m) => (
            <div key={m.mid} className="roda-msg held">
              <span className="small muted">
                {m.pseudonym} · {m.reasons.join(", ")}
              </span>
              <p>{m.text}</p>
              <div className="row" style={{ gap: "0.4rem" }}>
                <button type="button" className="btn secondary small-btn" onClick={async () => setView(await post<RodaView>("/api/demo/roda/moderar", { message_id: m.mid, approve: true }) ?? view)}>
                  Publicar
                </button>
                <button type="button" className="btn ghost small-btn" onClick={async () => setView(await post<RodaView>("/api/demo/roda/moderar", { message_id: m.mid, approve: false }) ?? view)}>
                  Remover
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="card stack">
        <div className="row between">
          <h3>Roda ({view.participants} participantes)</h3>
          <span className="small muted">
            publicadas {view.counters.publicadas} · retidas {view.counters.retidas} · bloqueadas {view.counters.bloqueadas} · sala fechada{" "}
            {view.counters.sala_fechada}
          </span>
        </div>
        {view.feed.length === 0 && <p className="small muted">Nenhuma mensagem publicada.</p>}
        {view.feed.map((m) => (
          <div key={m.mid} className={`roda-msg ${m.flagged ? "flagged" : ""}`}>
            <span className="small muted">
              {m.pseudonym} · há {m.minutes_ago} min{m.flagged ? " · com alerta de cuidado" : ""}
            </span>
            <p>{m.text}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
