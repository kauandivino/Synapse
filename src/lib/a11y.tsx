"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

/**
 * Preferências de leitura: tamanho do texto e leitura em voz alta.
 * Vivem só na memória da página (nada em localStorage, sessionStorage ou cookies):
 * ao fechar ou recarregar, voltam ao padrão.
 */

const SCALES = [100, 112.5, 125, 137.5, 150] as const;

interface A11yState {
  scaleIndex: number;
  canGrow: boolean;
  canShrink: boolean;
  grow: () => void;
  shrink: () => void;
  readAloud: boolean;
  setReadAloud: (on: boolean) => void;
  speechSupported: boolean;
  speakingId: string | null;
  speak: (id: string, text: string) => void;
  stop: () => void;
}

const A11yContext = createContext<A11yState | null>(null);

/**
 * Só vozes do próprio aparelho (`localService`): as vozes "on-line" de alguns navegadores enviam o
 * texto lido (inclusive o resultado e o plano) a um servidor externo para sintetizar a fala.
 */
function localPortugueseVoice(): SpeechSynthesisVoice | null {
  const voices = window.speechSynthesis.getVoices().filter((v) => v.localService);
  return (
    voices.find((v) => v.lang?.toLowerCase().replace("_", "-") === "pt-br") ??
    voices.find((v) => v.lang?.toLowerCase().startsWith("pt")) ??
    null
  );
}

export function A11yProvider({ children }: { children: React.ReactNode }) {
  const [scaleIndex, setScaleIndex] = useState(0);
  const [readAloud, setReadAloudState] = useState(false);
  const [speakingId, setSpeakingId] = useState<string | null>(null);
  const [speechSupported, setSpeechSupported] = useState(false);

  // As vozes carregam de forma assíncrona; a leitura só é oferecida se houver voz local em português.
  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    const update = () => setSpeechSupported(localPortugueseVoice() !== null);
    update();
    window.speechSynthesis.addEventListener("voiceschanged", update);
    return () => window.speechSynthesis.removeEventListener("voiceschanged", update);
  }, []);

  // O tamanho do texto escala a raiz (todas as medidas em rem acompanham).
  useEffect(() => {
    const root = document.documentElement;
    root.style.fontSize = scaleIndex === 0 ? "" : `${SCALES[scaleIndex]}%`;
    return () => {
      root.style.fontSize = "";
    };
  }, [scaleIndex]);

  const stop = useCallback(() => {
    if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
    setSpeakingId(null);
  }, []);

  const speak = useCallback(
    (id: string, text: string) => {
      if (!("speechSynthesis" in window) || !text.trim()) return;
      const voice = localPortugueseVoice();
      if (!voice) return; // nunca cair numa voz on-line
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = voice.lang || "pt-BR";
      utterance.rate = 0.95;
      utterance.voice = voice;
      utterance.onend = () => setSpeakingId((current) => (current === id ? null : current));
      utterance.onerror = () => setSpeakingId((current) => (current === id ? null : current));
      setSpeakingId(id);
      window.speechSynthesis.speak(utterance);
    },
    [],
  );

  const setReadAloud = useCallback(
    (on: boolean) => {
      setReadAloudState(on);
      if (!on) stop();
    },
    [stop],
  );

  // Nunca continuar falando depois que a página some (saída rápida, troca de rota).
  useEffect(() => stop, [stop]);

  const value = useMemo<A11yState>(
    () => ({
      scaleIndex,
      canGrow: scaleIndex < SCALES.length - 1,
      canShrink: scaleIndex > 0,
      grow: () => setScaleIndex((i) => Math.min(SCALES.length - 1, i + 1)),
      shrink: () => setScaleIndex((i) => Math.max(0, i - 1)),
      readAloud,
      setReadAloud,
      speechSupported,
      speakingId,
      speak,
      stop,
    }),
    [scaleIndex, readAloud, setReadAloud, speechSupported, speakingId, speak, stop],
  );

  return <A11yContext.Provider value={value}>{children}</A11yContext.Provider>;
}

export function useA11y(): A11yState {
  const context = useContext(A11yContext);
  if (!context) throw new Error("useA11y precisa de <A11yProvider>");
  return context;
}

/** Percentual atual do texto, para exibir no controle. */
export function scaleLabel(index: number): string {
  return `${SCALES[index].toLocaleString("pt-BR")}%`;
}

/**
 * Botão "Ouvir" — só aparece quando a leitura em voz alta foi ligada pela usuária.
 * `id` identifica o trecho para alternar entre ouvir e parar.
 */
export function SpeakButton({ id, text, label = "Ouvir" }: { id: string; text: string; label?: string }) {
  const { readAloud, speechSupported, speakingId, speak, stop } = useA11y();
  if (!readAloud || !speechSupported) return null;
  const speaking = speakingId === id;
  return (
    <button
      type="button"
      className="btn ghost speak"
      aria-pressed={speaking}
      onClick={() => (speaking ? stop() : speak(id, text))}
    >
      <SpeakerIcon />
      {speaking ? "Parar leitura" : label}
    </button>
  );
}

function SpeakerIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M3 10v4a1 1 0 0 0 1 1h3l4.3 3.6A1 1 0 0 0 13 18V6a1 1 0 0 0-1.7-.7L7 9H4a1 1 0 0 0-1 1Zm13.5 2a4.5 4.5 0 0 0-2.5-4v8a4.5 4.5 0 0 0 2.5-4Zm-2.5-8.8v2.1a7 7 0 0 1 0 13.4v2.1a9 9 0 0 0 0-17.6Z"
      />
    </svg>
  );
}
