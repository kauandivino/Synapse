"use client";

/**
 * Tela de falha segura (D20): nunca mostra mensagem técnica. Sempre oferece 190, 180 e "Sair rápido",
 * e um jeito de tentar de novo. Usada por error.tsx, global-error.tsx e not-found.tsx.
 */

import { quickExit, useEscapeToExit } from "@/lib/safety";

export function SafeFallback({ title, text, onRetry }: { title: string; text: string; onRetry?: () => void }) {
  useEscapeToExit(() => undefined); // Esc continua sendo a saída rápida também aqui
  return (
    <main className="shell safe-fallback" role="alert">
      <div className="stack">
        <div className="row between" style={{ alignItems: "center" }}>
          <strong className="brand-word">AEGIS</strong>
          <button type="button" className="btn exit" onClick={() => quickExit()}>
            Sair rápido
          </button>
        </div>
        <h1 style={{ margin: 0 }}>{title}</h1>
        <p style={{ margin: 0 }}>{text}</p>
        <div className="stack tight">
          <a className="btn danger block" href="tel:190">
            Em perigo agora: ligar 190
          </a>
          <a className="btn secondary block" href="tel:180">
            Orientação: ligar 180 (24 horas, gratuito)
          </a>
        </div>
        <div className="row" style={{ gap: "0.5rem" }}>
          {onRetry && (
            <button type="button" className="btn primary" onClick={onRetry}>
              Tentar de novo
            </button>
          )}
          <a className="btn ghost" href="/">
            Voltar ao início
          </a>
        </div>
        <p className="small muted" style={{ margin: 0 }}>
          Nada do que você respondeu foi salvo.
        </p>
      </div>
    </main>
  );
}
