"use client";

/**
 * Guarda a chave do cofre só na memória desta aba (D22). Tranca sozinho após 5 minutos sem uso
 * e ao sair da página. O conteúdo decifrado nunca é gravado em claro em lugar nenhum.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { saveVault, type VaultData, type VaultSession } from "@/lib/vault";

const LOCK_AFTER_MS = 5 * 60 * 1000;

interface VaultContext {
  session: VaultSession | null;
  open: (session: VaultSession) => void;
  lock: () => void;
  update: (change: (data: VaultData) => VaultData) => Promise<void>;
}

const Ctx = createContext<VaultContext | null>(null);

export function VaultProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<VaultSession | null>(null);
  const sessionRef = useRef<VaultSession | null>(null);
  sessionRef.current = session;

  const lock = useCallback(() => setSession(null), []);

  useEffect(() => {
    if (!session) return;
    let timer = window.setTimeout(lock, LOCK_AFTER_MS);
    const reset = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(lock, LOCK_AFTER_MS);
    };
    const events: (keyof WindowEventMap)[] = ["pointerdown", "keydown", "touchstart"];
    events.forEach((e) => window.addEventListener(e, reset, { passive: true }));
    window.addEventListener("pagehide", lock);
    return () => {
      window.clearTimeout(timer);
      events.forEach((e) => window.removeEventListener(e, reset));
      window.removeEventListener("pagehide", lock);
    };
  }, [session, lock]);

  const update = useCallback(async (change: (data: VaultData) => VaultData) => {
    const current = sessionRef.current;
    if (!current) throw new Error("cofre_trancado");
    const next = { ...current, data: change(current.data) };
    if (!current.demo) await saveVault(next); // exemplo da banca: só na memória
    sessionRef.current = next;
    setSession(next);
  }, []);

  const value = useMemo(() => ({ session, open: setSession, lock, update }), [session, lock, update]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useVault(): VaultContext {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("VaultProvider ausente");
  return ctx;
}
