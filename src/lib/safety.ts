"use client";

import { useEffect, useRef } from "react";

// Destino neutro da saída rápida: uma busca comum, sem relação com o tema.
export const NEUTRAL_URL = "https://www.google.com/search?q=previs%C3%A3o+do+tempo";

/** Saída rápida: apaga o estado em memória e substitui a página no histórico. */
export function quickExit(clear?: () => void): void {
  try {
    clear?.();
    window.history.replaceState(null, "", "/");
  } finally {
    window.location.replace(NEUTRAL_URL);
  }
}

/** Tecla Esc aciona a saída rápida em qualquer tela. */
export function useEscapeToExit(clear: () => void): void {
  const clearRef = useRef(clear);
  clearRef.current = clear;
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") quickExit(clearRef.current);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
}

/** Apaga a sessão após inatividade (padrão: 15 minutos, como no servidor). */
export function useInactivityTimeout(onTimeout: () => void, active: boolean, timeoutMs = 15 * 60 * 1000): void {
  const callback = useRef(onTimeout);
  callback.current = onTimeout;
  useEffect(() => {
    if (!active) return;
    let timer = window.setTimeout(() => callback.current(), timeoutMs);
    const reset = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => callback.current(), timeoutMs);
    };
    const events: (keyof WindowEventMap)[] = ["pointerdown", "keydown", "touchstart"];
    events.forEach((name) => window.addEventListener(name, reset, { passive: true }));
    return () => {
      window.clearTimeout(timer);
      events.forEach((name) => window.removeEventListener(name, reset));
    };
  }, [active, timeoutMs]);
}
