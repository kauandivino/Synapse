"use client";

/**
 * Tela final em duas camadas.
 *
 * 1. **Resumo discreto (padrão):** o nível nos termos do edital, o que mais pesou em uma linha, as ações
 *    imediatas e os canais. Curto, sem alarme, para quem pode estar sendo vigiada.
 * 2. **Análise completa (opcional):** painel visual com rastreabilidade (``CaseDashboard``), aberto só
 *    se ela quiser, com aviso para abrir em lugar seguro.
 */

import dynamic from "next/dynamic";
import { useState, useTransition } from "react";
import type { TabId } from "./CaseDashboard";
import type { ActionItem, HelpChannel, ResultView, TurnInput } from "@/lib/contracts";
import { telHref } from "@/lib/channels";
import { levelWords } from "@/lib/level";
import { SpeakButton } from "@/lib/a11y";
import { ServiceCard } from "@/components/shared/ServiceCard";
import { TileCorner } from "@/components/brand/Mosaic";
import { StepIndicator } from "./Chrome";
import { ProfessionalSummaryScreen } from "./ProfessionalSummary";
import { SupportCard } from "./SupportCard";
import { FocusHeading } from "./Views";

// Painel com gráficos: código carregado só quando ela abre a análise (não pesa na primeira tela).
const CaseDashboard = dynamic(() => import("./CaseDashboard").then((m) => m.CaseDashboard));

function LevelCard({ view }: { view: ResultView }) {
  const level = view.level.level;
  const css = level ? `lvl-${level}` : "lvl-none";
  return (
    <section className={`level-card ${css}`} aria-labelledby="nivel-titulo">
      <TileCorner className="level-ornament" />
      <div className="row between" style={{ gap: "0.3rem" }}>
        <span className="label">Orientação de risco</span>
        {level && <span className="of">Nível {level} de 4</span>}
      </div>
      <div className="name" id="nivel-titulo">
        {level ? levelWords(view.level.name) : view.level.name}
      </div>
      <div className="scale" aria-hidden="true">
        {[1, 2, 3, 4].map((n) => (
          <span key={n} className={n <= view.lower ? "on" : n <= view.upper ? "maybe" : ""} />
        ))}
      </div>
      <p>{view.level.headline}</p>
      {view.upper_name && view.upper > view.lower && (
        <p className="small">Com as respostas que faltaram, pode chegar ao nível {view.upper} ({view.upper_name}).</p>
      )}
    </section>
  );
}

/** Ação na primeira camada: título e o botão de ligar à vista; o resto dobrado. */
function QuickAction({ action }: { action: ActionItem }) {
  const urgent = action.channel?.service_id === "svc_190";
  const tel = action.channel ? telHref(action.channel.phone) : null;
  const details = action.body || action.steps.length > 0 || action.services.length > 0;
  return (
    <article className={`quick-action ${urgent ? "urgent" : ""}`}>
      <div className="row between" style={{ alignItems: "center" }}>
        <strong>{action.title}</strong>
        {action.channel && tel && (
          <a className={`btn ${urgent ? "danger" : "secondary"}`} href={tel}>
            Ligar {action.channel.phone}
          </a>
        )}
      </div>
      {details && (
        <details>
          <summary className="small">Como fazer</summary>
          <div className="stack tight" style={{ paddingTop: "0.4rem" }}>
            {action.body && <p className="small" style={{ margin: 0 }}>{action.body}</p>}
            {action.steps.length > 0 && (
              <ol className="small">
                {action.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
            )}
            {action.services.slice(0, 2).map((service) => (
              <ServiceCard key={service.service_id} service={service} />
            ))}
          </div>
        </details>
      )}
    </article>
  );
}

export function ResultScreen({
  view,
  help,
  send,
  busy,
}: {
  view: ResultView;
  help: HelpChannel[];
  send: (input: TurnInput, options?: { keepScroll?: boolean }) => void;
  busy: boolean;
}) {
  const [layer, setLayer] = useState<"resumo" | "painel" | "atendimento">("resumo");
  const [opening, startOpening] = useTransition();
  const [tab, setTab] = useState<TabId>("agora");
  // Plano interativo: as marcações existem só na memória desta tela.
  const [done, setDone] = useState<Record<string, boolean>>({});
  const toggle = (id: string) => setDone((current) => ({ ...current, [id]: !current[id] }));
  const goTo = (next: typeof layer) => {
    setLayer(next);
    window.scrollTo({ top: 0 });
  };

  if (layer === "atendimento" && view.professional_summary) {
    return <ProfessionalSummaryScreen summary={view.professional_summary} onBack={() => goTo("painel")} />;
  }
  if (layer === "painel") {
    return (
      <CaseDashboard
        view={view}
        help={help}
        send={send}
        busy={busy}
        done={done}
        onToggle={toggle}
        onBack={() => goTo("resumo")}
        onSummary={view.professional_summary ? () => goTo("atendimento") : null}
        initialTab={tab}
      />
    );
  }

  const spoken = [
    view.level.level ? `Nível ${view.level.level} de 4: ${view.level.name}.` : view.level.name,
    view.level.headline,
    view.decisive_factors.length ? `O que mais pesou: ${view.decisive_factors.join("; ")}.` : "",
    `O que fazer agora: ${view.top_actions.map((a) => a.title).join(". ")}.`,
  ].join(" ");

  return (
    <div className="stack screen">
      <StepIndicator step={view.progress?.step ?? 3} labels={view.progress?.step_labels} />
      {view.emergency && (
        <div className="card danger stack tight" role="alert">
          <strong>Se você estiver em perigo agora, ligue 190. Não tente enfrentar essa pessoa.</strong>
          <a className="btn danger block" href="tel:190">
            Ligar 190 — Polícia Militar
          </a>
        </div>
      )}
      {view.support && <SupportCard card={view.support} help={help} />}

      <FocusHeading>Seu resultado</FocusHeading>
      <LevelCard view={view} />
      {view.decisive_factors.length > 0 && (
        <p className="small" style={{ margin: 0 }}>
          <strong>O que mais pesou:</strong> {view.decisive_factors.join(" · ")}
        </p>
      )}
      <SpeakButton id="resultado" text={spoken} label="Ouvir o resultado" />

      {view.top_actions.length > 0 && (
        <section className="stack tight" aria-labelledby="agora">
          <h2 id="agora" style={{ margin: 0 }}>
            O que fazer agora
          </h2>
          {view.top_actions.map((action) => (
            <QuickAction key={action.action_id} action={action} />
          ))}
        </section>
      )}

      <section className="card soft stack tight dash-invite" aria-labelledby="analise">
        <TileCorner className="invite-ornament" />
        <h2 id="analise" style={{ margin: 0 }}>
          Quer entender tudo <em>com calma?</em>
        </h2>
        <p className="small" style={{ margin: 0 }}>
          A análise completa mostra, com calma, o que está acontecendo, seu plano, seus direitos e quem pode estar do seu lado. Você também
          pode contar mais detalhes. Abra quando estiver em um lugar seguro, sem ninguém olhando. Nada fica salvo.
        </p>
        <button
          type="button"
          className="btn primary"
          disabled={opening}
          onClick={() =>
            startOpening(() => {
              setTab("agora");
              goTo("painel");
            })
          }
        >
          {opening ? "Abrindo…" : "Abrir análise completa"}
        </button>
        <button
          type="button"
          className="btn ghost"
          disabled={opening}
          onClick={() =>
            startOpening(() => {
              setTab("rede");
              goTo("painel");
            })
          }
        >
          Você não está sozinha: ver rede de apoio →
        </button>
      </section>

      {view.can_continue && (
        <button type="button" className="btn secondary block" disabled={busy} onClick={() => send({ type: "continue_interview" })}>
          Responder às perguntas que faltaram
        </button>
      )}
    </div>
  );
}
