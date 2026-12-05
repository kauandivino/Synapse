"use client";

import Link from "next/link";
import { useId, useState } from "react";
import type { HelpChannel } from "@/lib/contracts";
import { CALL_LOG_WARNING, DEMO_BANNER, STATIC_CHANNELS } from "@/lib/channels";
import { scaleLabel, useA11y } from "@/lib/a11y";
import { MosaicStrip } from "@/components/brand/Mosaic";

export function DemoBanner() {
  return (
    <div className="banner" role="note">
      {DEMO_BANNER}
    </div>
  );
}

/** Barra superior: marca neutra, ajustes de leitura, ajuda imediata e saída rápida (sempre visível). */
export function TopBar({ onExit, onEmergency }: { onExit: () => void; onEmergency: () => void }) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  // Com texto grande (≥125%), duas linhas: marca + "Sair rápido" em cima, ajustes e ajuda embaixo.
  const { scaleIndex } = useA11y();
  return (
    <header className="topbar">
      <div className={`topbar-inner ${scaleIndex >= 2 ? "two-rows" : ""}`}>
        <Link className="brand" href="/" aria-label="ROSA, início">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img className="brand-logo" src="/icon.svg" alt="" aria-hidden="true" width={30} height={30} />
          ROSA
        </Link>
        <div className="topbar-tools">
          <button
            type="button"
            className="btn icon"
            aria-expanded={open}
            aria-controls={panelId}
            aria-label="Ajustes de leitura: tamanho do texto e leitura em voz alta"
            onClick={() => setOpen((v) => !v)}
          >
            <span aria-hidden="true" style={{ fontWeight: 800 }}>
              Aa
            </span>
          </button>
          <button type="button" className="btn ghost" onClick={onEmergency}>
            Ajuda agora
          </button>
        </div>
        <button type="button" className="btn exit topbar-exit" onClick={onExit} title="Sai imediatamente para um site comum (tecla Esc)">
          Sair rápido
        </button>
      </div>
      <MosaicStrip />
      {open && <ReadingPanel id={panelId} onClose={() => setOpen(false)} />}
    </header>
  );
}

function ReadingPanel({ id, onClose }: { id: string; onClose: () => void }) {
  const a11y = useA11y();
  return (
    <div className="a11y-panel" id={id} role="region" aria-label="Ajustes de leitura">
      <div className="a11y-panel-inner">
        <div className="a11y-row">
          <strong style={{ color: "var(--navy)" }}>Ajustes de leitura</strong>
          <button type="button" className="btn ghost" onClick={onClose}>
            Fechar ajustes
          </button>
        </div>
        <div className="a11y-row">
          <span className="label">Tamanho do texto</span>
          <span className="row" style={{ gap: "0.4rem" }}>
            <button type="button" className="btn secondary" onClick={a11y.shrink} disabled={!a11y.canShrink} aria-label="Diminuir texto">
              A−
            </button>
            <span className="small muted" aria-live="polite" style={{ minWidth: "3.2rem", textAlign: "center" }}>
              {scaleLabel(a11y.scaleIndex)}
            </span>
            <button type="button" className="btn secondary" onClick={a11y.grow} disabled={!a11y.canGrow} aria-label="Aumentar texto">
              A+
            </button>
          </span>
        </div>
        {a11y.speechSupported && (
          <div className="stack tight">
            <div className="a11y-row">
              <span className="label" id={`${id}-voz`}>
                Leitura em voz alta
              </span>
              <button
                type="button"
                role="switch"
                className="switch"
                aria-checked={a11y.readAloud}
                aria-labelledby={`${id}-voz`}
                onClick={() => a11y.setReadAloud(!a11y.readAloud)}
              >
                <span className="track" aria-hidden="true" />
                <span>{a11y.readAloud ? "Ligada" : "Desligada"}</span>
              </button>
            </div>
            <p className="small muted" style={{ margin: 0 }}>
              Atenção: quem estiver por perto pode ouvir. Se puder, use fone de ouvido. Com a leitura ligada, aparece o botão “Ouvir” em cada tela.
            </p>
          </div>
        )}
        {!a11y.speechSupported && (
          <p className="small muted" style={{ margin: 0 }}>
            Leitura em voz alta indisponível: este aparelho não tem voz em português instalada. Não usamos vozes on-line, que enviariam o texto
            para fora do aparelho.
          </p>
        )}
        <p className="small muted" style={{ margin: 0 }}>
          Esses ajustes não ficam salvos neste aparelho.
        </p>
      </div>
    </div>
  );
}

const HELP_LABEL: Record<HelpChannel["kind"], string> = {
  emergencia: "Emergência",
  orientacao: "Orientação",
  apoio: "Apoio emocional",
  saude: "Saúde",
};

/**
 * Canais fixos no rodapé. Emergência e orientação sempre; o canal de apoio emocional (CVV 188)
 * aparece quando o servidor o inclui (só depois de um sinal de sofrimento intenso).
 */
export function HelpBar({ channels }: { channels?: HelpChannel[] }) {
  const list = channels && channels.length ? channels : STATIC_CHANNELS;
  const emergency = list.find((c) => c.kind === "emergencia") ?? STATIC_CHANNELS[0];
  const guidance = list.find((c) => c.kind === "orientacao") ?? STATIC_CHANNELS[1];
  const support = list.find((c) => c.kind === "apoio");
  const shown = support ? [emergency, support, guidance] : [emergency, guidance];
  return (
    <nav className="helpbar" aria-label="Canais de ajuda">
      <div className="helpbar-inner" style={{ ["--cols" as string]: shown.length }}>
        {shown.map((channel) => (
          <a key={channel.id} className={`help-btn ${channel.kind}`} href={channel.href} aria-label={`${HELP_LABEL[channel.kind]}: ligar ${channel.phone}`}>
            <span className="num">{channel.phone}</span>
            <span className="lbl">{HELP_LABEL[channel.kind]}</span>
          </a>
        ))}
        <div className="helpbar-note">{CALL_LOG_WARNING}</div>
      </div>
    </nav>
  );
}

const DEFAULT_STEPS = ["Segurança", "Sua situação", "Seu plano"];

/** Indicador das três etapas da conversa (rótulos vêm do servidor). */
export function StepIndicator({ step, labels }: { step: number; labels?: string[] }) {
  const names = labels && labels.length === 3 ? labels : DEFAULT_STEPS;
  return (
    <nav aria-label="Etapas">
      <ol className="steps">
        {names.map((name, index) => {
          const n = index + 1;
          const state = n < step ? "done" : n === step ? "current" : "";
          return (
            <li key={name} className={state} aria-current={n === step ? "step" : undefined}>
              <span className="bar" aria-hidden="true" />
              <span>
                <span className="sr-only">{`Etapa ${n} de 3${n < step ? ", concluída" : n === step ? ", atual" : ""}: `}</span>
                {name}
              </span>
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
