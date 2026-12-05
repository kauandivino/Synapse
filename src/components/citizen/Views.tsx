"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type {
  ConfirmView as ConfirmViewData,
  DeviceUnsafeView as DeviceUnsafeData,
  EmergencyView as EmergencyData,
  HelpChannel,
  ProgressInfo,
  QuestionView as QuestionData,
  SafetyCheckView as SafetyCheckData,
  TurnInput,
} from "@/lib/contracts";
import { STATIC_CHANNELS, STATIC_EMERGENCY_STEPS } from "@/lib/channels";
import { SpeakButton } from "@/lib/a11y";
import { MosaicArt } from "@/components/brand/Mosaic";
import { StepIndicator } from "./Chrome";
import { SupportCard } from "./SupportCard";
import { MythCards } from "./Mitos";
import { Icon } from "@/components/shared/Icon";
import { Sheet } from "@/components/shared/Overlays";

type Send = (input: TurnInput) => void;

/** Título que recebe foco a cada nova tela (leitores de tela anunciam a mudança). */
export function FocusHeading({
  children,
  level = 1,
  id,
  className,
}: {
  children: React.ReactNode;
  level?: 1 | 2;
  id?: string;
  className?: string;
}) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    ref.current?.focus({ preventScroll: true });
  }, [children]);
  const Tag = level === 1 ? "h1" : "h2";
  return (
    <Tag ref={ref} tabIndex={-1} id={id} className={className}>
      {children}
    </Tag>
  );
}

function Tips({ tips }: { tips: string[] }) {
  if (!tips.length) return null;
  return (
    <details className="fold">
      <summary>Dicas de privacidade</summary>
      <ul className="list-plain small" style={{ paddingBottom: "0.9rem" }}>
        {tips.map((tip) => (
          <li key={tip}>{tip}</li>
        ))}
      </ul>
    </details>
  );
}

export function EmergencyHint() {
  return (
    <div className="card danger stack tight" role="alert">
      <strong>Se você estiver em perigo agora, ligue 190.</strong>
      <a className="btn danger block" href="tel:190">
        Ligar 190 — Polícia Militar
      </a>
    </div>
  );
}

// ---------------------------------------------------------------- início

export function HomeScreen({ onStart, onEmergency, busy }: { onStart: () => void; onEmergency: () => void; busy: boolean }) {
  const steps = [
    ["Segurança", "Primeiro, conferimos se é seguro usar este aparelho agora."],
    ["Sua situação", "Perguntas curtas, uma de cada vez. Dá para pular qualquer uma ou escrever do seu jeito."],
    ["Seu plano", "Uma orientação e os próximos passos, com serviços que podem ajudar."],
  ];
  return (
    <div className="stack screen home">
      <section className="hero">
        <div className="hero-copy">
          <span className="kicker">Espaço sigiloso de apoio</span>
          <FocusHeading className="display">
            Como <em>podemos</em> ajudar?
          </FocusHeading>
          <p className="hero-sub">Você decide o que contar e pode parar quando quiser. Nada fica salvo neste aparelho sem você pedir.</p>
          <div className="hero-actions">
            <button type="button" className="btn hero-primary" onClick={onStart} disabled={busy}>
              {busy ? "Abrindo…" : "Quero conversar"}
            </button>
            <Link className="btn hero-secondary" href="/ajuda">
              Canais e serviços de ajuda
            </Link>
          </div>
        </div>
        <MosaicArt className="hero-art" />
      </section>

      <ol className="how-tiles" aria-label="Como funciona">
        {steps.map(([title, text], index) => (
          <li key={title} className={`how-tile t${index + 1}`}>
            <span className="how-num" aria-hidden="true">
              0{index + 1}
            </span>
            <strong>{title}</strong>
            <span>{text}</span>
          </li>
        ))}
      </ol>

      <HomeTools />

      <button type="button" className="btn danger block" onClick={onEmergency}>
        Estou em perigo agora
      </button>
      <p className="small muted" style={{ margin: 0 }}>
        Para sair na hora, toque em “Sair rápido” ou aperte Esc. Ferramenta de apoio à orientação, não de previsão: não substitui profissionais,
        o formulário oficial (FONAR) nem decisões judiciais.
      </p>
    </div>
  );
}

/** Ferramentas que não exigem conversa (D22): mapa de serviços, cofre no aparelho e mitos e verdades. */
function HomeTools() {
  const [myths, setMyths] = useState(false);
  return (
    <section aria-labelledby="home-tools" className="stack tight">
      <h2 id="home-tools" className="home-tools-title">
        Sem precisar conversar
      </h2>
      <div className="home-tools">
        <Link href="/mapa" className="tool-card">
          <Icon name="casa" size={26} />
          <strong>Serviços no mapa</strong>
          <span className="small">Delegacia da Mulher, CREAS, Defensoria, saúde e urgência em Goiás.</span>
        </Link>
        <button type="button" className="tool-card" onClick={() => setMyths(true)}>
          <Icon name="alerta" size={26} />
          <strong>Será que é violência?</strong>
          <span className="small">Ideias comuns que confundem e o que diz a lei.</span>
        </button>
        <Link href="/cofre" className="tool-card">
          <Icon name="cadeado" size={26} />
          <strong>Meu cofre</strong>
          <span className="small">Anotar o que acontece e guardar seu plano, com senha, só neste celular.</span>
        </Link>
      </div>
      <Sheet open={myths} onOpenChange={setMyths} title="Será que é violência?">
        <MythCards />
      </Sheet>
    </section>
  );
}

// ---------------------------------------------------------------- emergência (local e do servidor)

export function EmergencyScreen({
  view,
  onResume,
  resumeLabel,
}: {
  view?: EmergencyData;
  onResume?: () => void;
  resumeLabel?: string;
}) {
  const steps = view?.steps ?? STATIC_EMERGENCY_STEPS;
  const title = view?.title ?? "Sua segurança vem primeiro";
  return (
    <div className="stack screen">
      <div className="card danger stack">
        <FocusHeading>{title}</FocusHeading>
        <a className="btn danger block" href="tel:190" style={{ fontSize: "1.15rem", minHeight: 56 }}>
          Ligar 190 — Polícia Militar
        </a>
        <ol className="list-plain">
          {steps.map((step) => (
            <li key={step}>{step}</li>
          ))}
        </ol>
        <SpeakButton id="emergencia" text={`${title}. Ligue 190. ${steps.join(" ")}`} />
        <div className="options">
          {STATIC_CHANNELS.filter((c) => c.kind !== "emergencia").map((channel) => (
            <a key={channel.id} className="btn secondary block" href={channel.href}>
              {channel.label}
            </a>
          ))}
        </div>
      </div>
      {onResume && (
        <button type="button" className="btn secondary block" onClick={onResume}>
          {view?.resume_label ?? resumeLabel ?? "Voltar"}
        </button>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- segurança do dispositivo

export function SafetyCheckScreen({ view, send, busy }: { view: SafetyCheckData; send: Send; busy: boolean }) {
  return (
    <div className="stack screen">
      <StepIndicator step={1} />
      <div className="card stack question-card">
        <FocusHeading>{view.title}</FocusHeading>
        <p style={{ margin: 0 }}>{view.text}</p>
        <SpeakButton id="seguranca" text={`${view.title}. ${view.text}`} />
        <div className="options" role="group" aria-label="Respostas">
          {view.options.map((option) => (
            <button
              key={option.id}
              type="button"
              className="btn secondary block"
              disabled={busy}
              onClick={() => send({ type: "safety_answer", answer: option.id as "sim" | "nao_sei" | "nao" })}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>
      <Tips tips={view.privacy_tips} />
      <p className="small muted" style={{ margin: 0 }}>
        Você pode encerrar a qualquer momento pelo botão “Sair rápido” ou pela tecla Esc.
      </p>
    </div>
  );
}

export function DeviceUnsafeScreen({ view, send, busy, onExit }: { view: DeviceUnsafeData; send: Send; busy: boolean; onExit: () => void }) {
  return (
    <div className="stack screen">
      <StepIndicator step={1} />
      <div className="card stack">
        <FocusHeading>{view.title}</FocusHeading>
        <p style={{ margin: 0 }}>{view.text}</p>
        {view.tips.length > 0 && (
          <ul className="list-plain">
            {view.tips.map((tip) => (
              <li key={tip}>{tip}</li>
            ))}
          </ul>
        )}
        <button type="button" className="btn primary block" onClick={onExit}>
          Sair agora
        </button>
        <button type="button" className="btn ghost" disabled={busy} onClick={() => send({ type: "continue_anyway" })}>
          {view.continue_label}
        </button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- pergunta + lista de marcação + texto livre

function FreeText({ prompt, busy, onSend, onCancel }: { prompt: string; busy: boolean; onSend: (text: string) => void; onCancel: () => void }) {
  const [text, setText] = useState("");
  const limit = 2000;
  const ref = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    ref.current?.focus();
  }, []);
  return (
    <form
      className="stack tight"
      onSubmit={(event) => {
        event.preventDefault();
        if (text.trim()) onSend(text.trim());
      }}
    >
      <label htmlFor="relato">{prompt}</label>
      <textarea
        id="relato"
        ref={ref}
        value={text}
        maxLength={limit}
        onChange={(event) => setText(event.target.value)}
        autoComplete="off"
        autoCorrect="off"
        spellCheck={false}
        aria-describedby="relato-nota"
      />
      <div id="relato-nota" className="small muted">
        {text.length}/{limit} · O texto não fica salvo. Evite nomes, endereços e telefones. Você vai confirmar o que eu entendi antes de qualquer
        coisa contar.
      </div>
      <div className="row">
        <button type="submit" className="btn primary" disabled={busy || !text.trim()}>
          {busy ? "Lendo com cuidado…" : "Enviar"}
        </button>
        <button type="button" className="btn secondary" onClick={onCancel}>
          Voltar às opções
        </button>
      </div>
    </form>
  );
}

function BlockChecklist({ view, send, busy }: { view: QuestionData; send: Send; busy: boolean }) {
  const [selected, setSelected] = useState<string[]>([]);
  const toggle = (id: string) => setSelected((current) => (current.includes(id) ? current.filter((x) => x !== id) : [...current, id]));
  const answer = (choice: "selecionados" | "nenhuma" | "prefiro_nao") =>
    send({ type: "block_answer", block_id: view.question_id, choice, selected: choice === "selecionados" ? selected : [] });
  return (
    <div className="stack tight">
      <fieldset className="checklist">
        <legend className="sr-only">{view.text}</legend>
        {view.items.map((item) => {
          const on = selected.includes(item.id);
          return (
            <label key={item.id} className={`check ${on ? "on" : ""}`}>
              <input type="checkbox" checked={on} onChange={() => toggle(item.id)} disabled={busy} />
              <span className="text">{item.label}</span>
            </label>
          );
        })}
      </fieldset>
      <div aria-live="polite" className="small muted">
        {selected.length === 0 ? "Nenhuma marcada ainda." : `${selected.length} marcada${selected.length > 1 ? "s" : ""}.`}
      </div>
      <button type="button" className="btn primary block" disabled={busy || selected.length === 0} onClick={() => answer("selecionados")}>
        Continuar com as marcadas
      </button>
      <button type="button" className="btn secondary block" disabled={busy || selected.length > 0} onClick={() => answer("nenhuma")}>
        {view.none_label ?? "Nenhuma dessas"}
      </button>
      <button type="button" className="btn ghost quiet" disabled={busy} onClick={() => answer("prefiro_nao")}>
        {view.refuse_label ?? "Prefiro não responder"}
      </button>
    </div>
  );
}

export function QuestionScreen({ view, help, send, busy }: { view: QuestionData; help: HelpChannel[]; send: Send; busy: boolean }) {
  const [writing, setWriting] = useState(false);
  const block = view.mode === "multi";

  // Cada resposta do servidor é uma nova visão: o formulário de texto livre fecha (o texto já foi processado).
  useEffect(() => {
    setWriting(false);
  }, [view]);

  const spoken = block
    ? `${view.text} ${view.help ?? ""} Opções: ${view.items.map((i) => i.label).join("; ")}.`
    : `${view.text} ${view.help ?? ""} Opções: ${view.options.map((o) => o.label).join("; ")}.`;

  return (
    <div className="stack screen" key={view.question_id}>
      <StepIndicator step={view.progress.step} labels={view.progress.step_labels} />
      {view.support && <SupportCard card={view.support} help={help} />}
      {view.intro && <p className="muted" style={{ margin: 0 }}>{view.intro}</p>}
      {view.acknowledgement && (
        <div className="notice" aria-live="polite">
          {view.acknowledgement}
        </div>
      )}
      {view.notice && (
        <div className="notice neutral" aria-live="polite">
          {view.notice}
        </div>
      )}
      {view.emergency_hint && <EmergencyHint />}

      <div className="card stack question-card">
        {view.context_excerpt && (
          <div className="excerpt">
            {view.context_label ?? "Você escreveu:"} “{view.context_excerpt}”
          </div>
        )}
        <FocusHeading level={2}>{view.text}</FocusHeading>
        {view.help && (
          <p className="small muted" style={{ margin: 0 }}>
            {view.help}
          </p>
        )}
        <SpeakButton id={`q-${view.question_id}`} text={spoken} />
        {!writing && block && <BlockChecklist view={view} send={send} busy={busy} />}
        {!writing && !block && (
          <div className="options" role="group" aria-label="Respostas">
            {view.options.map((option) => (
              <button
                key={option.id}
                type="button"
                className={`btn secondary block ${option.id === "prefiro_nao" ? "quiet" : ""}`}
                disabled={busy}
                onClick={() => send({ type: "answer", question_id: view.question_id, option_id: option.id })}
              >
                {option.label}
              </button>
            ))}
          </div>
        )}

        {view.allow_free_text && !writing && (
          <button type="button" className="btn ghost" onClick={() => setWriting(true)}>
            Prefiro contar com minhas palavras
          </button>
        )}
        {writing && (
          <FreeText prompt={view.free_text_prompt} busy={busy} onSend={(text) => send({ type: "free_text", text })} onCancel={() => setWriting(false)} />
        )}
      </div>

      <Tips tips={view.privacy_tips} />

      <div className="question-footer">
        <span className="progress">
          {view.progress.answered === 0 ? "Nenhuma resposta ainda" : `${view.progress.answered} resposta${view.progress.answered > 1 ? "s" : ""}`}
        </span>
        <span className="row" style={{ gap: "0.25rem" }}>
          {!block && (
            <button type="button" className="btn ghost" disabled={busy} onClick={() => send({ type: "skip", question_id: view.question_id })}>
              Pular
            </button>
          )}
          {view.can_finish && (
            <button type="button" className="btn ghost" disabled={busy} onClick={() => send({ type: "finish" })}>
              Ver resultado agora
            </button>
          )}
        </span>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- confirmação de candidatos do texto livre

export function ConfirmScreen({
  view,
  help,
  progress,
  send,
  busy,
}: {
  view: ConfirmViewData;
  help: HelpChannel[];
  progress: ProgressInfo | null;
  send: Send;
  busy: boolean;
}) {
  const [decisions, setDecisions] = useState<Record<string, boolean>>({});
  const confirmable = view.candidates.filter((c) => c.confirmable);
  const uncertain = view.candidates.filter((c) => !c.confirmable);
  const pending = confirmable.filter((c) => decisions[c.candidate_id] === undefined).length;

  return (
    <div className="stack screen">
      <StepIndicator step={progress?.step ?? 2} labels={progress?.step_labels} />
      {view.support && <SupportCard card={view.support} help={help} />}
      {view.emergency_hint && <EmergencyHint />}
      <div className="card stack">
        <FocusHeading level={2}>{view.intro}</FocusHeading>
        {confirmable.map((candidate) => {
          const decision = decisions[candidate.candidate_id];
          return (
            <div key={candidate.candidate_id} className="service candidate">
              <CandidateHeader candidate={candidate} />
              {candidate.excerpt && <div className="excerpt">Você escreveu: “{candidate.excerpt}”</div>}
              <div className="row" role="group" aria-label={`Confirmar: ${candidate.label}`}>
                <button
                  type="button"
                  className={`btn secondary ${decision === true ? "selected" : ""}`}
                  aria-pressed={decision === true}
                  onClick={() => setDecisions({ ...decisions, [candidate.candidate_id]: true })}
                >
                  Está certo
                </button>
                <button
                  type="button"
                  className={`btn secondary ${decision === false ? "selected" : ""}`}
                  aria-pressed={decision === false}
                  onClick={() => setDecisions({ ...decisions, [candidate.candidate_id]: false })}
                >
                  Não é isso
                </button>
              </div>
            </div>
          );
        })}
        {uncertain.length === 0 && view.notice && <div className="notice neutral small">{view.notice}</div>}
        {uncertain.length > 0 && (
          <div className="notice neutral small">
            {view.notice}
            <ul className="list-plain" style={{ marginTop: "0.3rem" }}>
              {uncertain.map((c) => (
                <li key={c.candidate_id}>{c.label}</li>
              ))}
            </ul>
          </div>
        )}
        <p className="small muted" style={{ margin: 0 }}>
          Só conta o que você confirmar. {pending > 0 ? `Faltam ${pending} para revisar — se deixar sem marcar, não será considerado.` : ""}
        </p>
        <button
          type="button"
          className="btn primary block"
          disabled={busy}
          onClick={() =>
            send({
              type: "confirm",
              decisions: confirmable.map((c) => ({ candidate_id: c.candidate_id, accept: decisions[c.candidate_id] === true })),
            })
          }
        >
          Continuar
        </button>
      </div>
    </div>
  );
}

/** Cabeçalho de cada item a confirmar, conforme a origem: resposta à pergunta, fato dito, fato que parece implícito. */
function CandidateHeader({ candidate }: { candidate: ConfirmViewData["candidates"][number] }) {
  const yes = candidate.status !== "denied";
  if (candidate.kind === "resposta") {
    return (
      <div className="stack tight">
        <span className="small muted">{candidate.question_text}</span>
        <div>
          <span className="badge">Sua resposta</span> <strong>{yes ? "Sim" : "Não"}</strong>
        </div>
      </div>
    );
  }
  const implied = candidate.kind === "implicito" || candidate.kind === "conjunto";
  return (
    <div>
      <span className="badge">{implied ? "Parece que SIM" : yes ? "Entendi que SIM" : "Entendi que NÃO"}</span> <strong>{candidate.label}</strong>
    </div>
  );
}

// ---------------------------------------------------------------- mensagens simples

export function MessageScreen({ title, text, action, onAction }: { title: string; text: string; action: string; onAction: () => void }) {
  return (
    <div className="card stack screen">
      <FocusHeading>{title}</FocusHeading>
      <p style={{ margin: 0 }}>{text}</p>
      <button type="button" className="btn primary block" onClick={onAction}>
        {action}
      </button>
    </div>
  );
}
