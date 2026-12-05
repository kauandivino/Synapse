"use client";

/**
 * Preferências deste aparelho (D22), todas opcionais e desligadas por padrão:
 *  - disfarce: o endereço abre como “Caderno de Receitas”; a senha do cofre, digitada na busca, abre o AEGIS;
 *  - sem internet: um service worker guarda os arquivos do site (nunca respostas da conversa).
 * As chaves no navegador têm nomes neutros. “Apagar tudo deste aparelho” remove cofre, chaves, caches e o worker.
 */

import { useSyncExternalStore } from "react";
import { wipeVault } from "./vault";
import { DISGUISE_KEY, DISGUISE_TITLE } from "./disguiseBoot";

export { DISGUISE_TITLE };

const OFFLINE_KEY = "caderno.off";
const EVENT = "caderno-change";

function read(key: string): boolean {
  try {
    return window.localStorage.getItem(key) === "1";
  } catch {
    return false;
  }
}

function write(key: string, on: boolean): void {
  try {
    if (on) window.localStorage.setItem(key, "1");
    else window.localStorage.removeItem(key);
  } catch {
    /* navegação privada sem armazenamento: a preferência simplesmente não persiste */
  }
  window.dispatchEvent(new Event(EVENT));
}

function subscribe(callback: () => void): () => void {
  window.addEventListener(EVENT, callback);
  window.addEventListener("storage", callback);
  return () => {
    window.removeEventListener(EVENT, callback);
    window.removeEventListener("storage", callback);
  };
}

export function useDeviceFlag(which: "disguise" | "offline"): boolean {
  const key = which === "disguise" ? DISGUISE_KEY : OFFLINE_KEY;
  return useSyncExternalStore(subscribe, () => read(key), () => false);
}

export const isDisguised = () => read(DISGUISE_KEY);

export function setDisguise(on: boolean): void {
  write(DISGUISE_KEY, on);
}

/** Título, ícone e manifesto neutros enquanto o disfarce está na tela (também vale para instalar na tela inicial). */
export function applyChrome(disguised: boolean): void {
  document.documentElement.classList.toggle("dz", disguised);
  if (disguised) document.title = DISGUISE_TITLE;
  else if (document.title === DISGUISE_TITLE) document.title = "AEGIS";
  const icon = disguised ? "/caderno.svg" : "/icon.svg";
  document.querySelectorAll<HTMLLinkElement>('link[rel~="icon"]').forEach((l) => (l.href = icon));
  document.querySelectorAll<HTMLLinkElement>('link[rel="manifest"]').forEach((l) => (l.href = disguised ? "/caderno.webmanifest" : "/manifest.webmanifest"));
  document.querySelectorAll<HTMLMetaElement>('meta[name="theme-color"]').forEach((m) => (m.content = disguised ? "#f4efe6" : "#2b1645"));
}

// ---------------------------------------------------------------- sem internet (service worker opcional)

export const offlineSupported = () => typeof navigator !== "undefined" && "serviceWorker" in navigator && window.isSecureContext;

export async function setOffline(on: boolean): Promise<boolean> {
  if (!offlineSupported()) return false;
  if (on) {
    try {
      await navigator.serviceWorker.register("/sw.js", { scope: "/" });
      write(OFFLINE_KEY, true);
      return true;
    } catch {
      return false;
    }
  }
  await removeOffline();
  write(OFFLINE_KEY, false);
  return true;
}

async function removeOffline(): Promise<void> {
  try {
    const regs = (await navigator.serviceWorker?.getRegistrations?.()) ?? [];
    await Promise.all(regs.map((r) => r.unregister()));
  } catch {
    /* ignora */
  }
  try {
    const keys = await caches.keys();
    await Promise.all(keys.map((k) => caches.delete(k)));
  } catch {
    /* ignora */
  }
}

/** Apaga tudo o que o AEGIS deixou neste navegador: cofre, fotos, preferências, cópia sem internet. */
export async function wipeDevice(): Promise<void> {
  await wipeVault();
  await removeOffline();
  try {
    window.localStorage.removeItem(DISGUISE_KEY);
    window.localStorage.removeItem(OFFLINE_KEY);
    window.sessionStorage.clear();
  } catch {
    /* ignora */
  }
  window.dispatchEvent(new Event(EVENT));
  applyChrome(false);
}
