"use client";

/**
 * Cofre neste aparelho (D22). Opcional: só existe se ela criar. Tudo é cifrado no navegador com uma
 * senha que só ela sabe (PBKDF2-SHA-256 → AES-GCM 256) e guardado no IndexedDB com nomes neutros.
 * Nada sai do aparelho; o servidor do AEGIS nunca vê o cofre. A chave vive só na memória da página:
 * recarregar, trancar ou ficar 5 minutos sem mexer apaga a chave, e a senha precisa ser digitada de novo.
 *
 * Limites honestos (docs/decisoes_tecnicas.md, D22): protege contra quem abre o celular e olha;
 * não resiste a perícia com a senha fraca. Esquecer a senha significa perder o conteúdo (não há recuperação).
 */

const DB_NAME = "caderno";
const STORE = "kv";
const ENVELOPE_KEY = "v1";
const PHOTO_PREFIX = "p:";
const ITERATIONS = 600_000;
export const MIN_PASSPHRASE = 8;
export const MAX_PHOTOS = 12;

export interface DiaryEntry {
  id: string;
  when: string; // data e hora do acontecimento, no fuso do aparelho (yyyy-mm-ddThh:mm)
  what: string;
  forms: string[];
  injuries: string;
  witnesses: string;
  care: string;
  photos: string[];
  created_at: string;
  updated_at: string;
}

export interface SavedPlan {
  roles: { role_id: string; primary: string; backup: string }[];
  code_word: string;
  code_word_person: string;
  checkin_person: string;
  notes: string;
  updated_at: string;
}

export interface VaultData {
  version: 1;
  created_at: string;
  diary: DiaryEntry[];
  plan: SavedPlan | null;
}

export interface VaultSession {
  key: CryptoKey;
  data: VaultData;
  /** Exemplo para a banca: só na memória, nunca gravado (ver exampleSession). */
  demo?: true;
}

interface Envelope {
  v: 1;
  salt: string;
  iter: number;
  iv: string;
  ct: string;
}

interface Sealed {
  iv: string;
  ct: string;
}

// ---------------------------------------------------------------- IndexedDB mínimo (sem dependência)

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function tx<T>(mode: IDBTransactionMode, run: (store: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  const db = await openDb();
  try {
    return await new Promise<T>((resolve, reject) => {
      const t = db.transaction(STORE, mode);
      const req = run(t.objectStore(STORE));
      t.oncomplete = () => resolve(req.result);
      t.onerror = () => reject(t.error);
      t.onabort = () => reject(t.error);
    });
  } finally {
    db.close();
  }
}

const idbGet = <T>(key: string) => tx<T | undefined>("readonly", (s) => s.get(key) as IDBRequest<T | undefined>);
const idbPut = (key: string, value: unknown) => tx("readwrite", (s) => s.put(value, key));
const idbDel = (key: string) => tx("readwrite", (s) => s.delete(key));

// ---------------------------------------------------------------- cifra

const enc = new TextEncoder();
const dec = new TextDecoder();

function b64(bytes: ArrayBuffer | Uint8Array): string {
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  let s = "";
  for (let i = 0; i < arr.length; i += 0x8000) s += String.fromCharCode(...arr.subarray(i, i + 0x8000));
  return btoa(s);
}

function unb64(text: string): Uint8Array<ArrayBuffer> {
  const s = atob(text);
  const out = new Uint8Array(new ArrayBuffer(s.length));
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

function random(n: number): Uint8Array<ArrayBuffer> {
  return crypto.getRandomValues(new Uint8Array(new ArrayBuffer(n)));
}

async function deriveKey(passphrase: string, salt: Uint8Array<ArrayBuffer>, iterations: number): Promise<CryptoKey> {
  const material = await crypto.subtle.importKey("raw", enc.encode(passphrase.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt, iterations },
    material,
    { name: "AES-GCM", length: 256 },
    false, // a chave não pode ser exportada
    ["encrypt", "decrypt"],
  );
}

async function seal(key: CryptoKey, plain: Uint8Array<ArrayBuffer>): Promise<Sealed> {
  const iv = random(12);
  const ct = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, plain);
  return { iv: b64(iv), ct: b64(ct) };
}

async function open(key: CryptoKey, sealed: Sealed): Promise<Uint8Array<ArrayBuffer>> {
  const plain = await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64(sealed.iv) }, key, unb64(sealed.ct));
  return new Uint8Array(plain);
}

// ---------------------------------------------------------------- API do cofre

export function vaultSupported(): boolean {
  return typeof window !== "undefined" && "indexedDB" in window && Boolean(window.crypto?.subtle);
}

export async function vaultExists(): Promise<boolean> {
  if (!vaultSupported()) return false;
  try {
    // Só perguntar não pode criar o banco (seria rastro de uso): confere a lista antes de abrir.
    if (typeof indexedDB.databases === "function") {
      const dbs = await indexedDB.databases();
      if (!dbs.some((d) => d.name === DB_NAME)) return false;
    }
    return Boolean(await idbGet<Envelope>(ENVELOPE_KEY));
  } catch {
    return false;
  }
}

function emptyData(): VaultData {
  return { version: 1, created_at: new Date().toISOString(), diary: [], plan: null };
}

let salt: Uint8Array<ArrayBuffer> | null = null;

export async function createVault(passphrase: string): Promise<VaultSession> {
  if (passphrase.length < MIN_PASSPHRASE) throw new Error("senha_curta");
  salt = random(16);
  const key = await deriveKey(passphrase, salt, ITERATIONS);
  const session = { key, data: emptyData() };
  await saveVault(session);
  return session;
}

/** Devolve a sessão ou null se a senha não abre o cofre (sem distinguir motivo). */
export async function unlockVault(passphrase: string): Promise<VaultSession | null> {
  if (!passphrase || passphrase.length < MIN_PASSPHRASE) return null;
  const env = await idbGet<Envelope>(ENVELOPE_KEY);
  if (!env) return null;
  try {
    const s = unb64(env.salt);
    const key = await deriveKey(passphrase, s, env.iter);
    const data = JSON.parse(dec.decode(await open(key, env))) as VaultData;
    salt = s;
    return { key, data: { ...emptyData(), ...data } };
  } catch {
    return null;
  }
}

export async function saveVault(session: VaultSession): Promise<void> {
  if (!salt) {
    const env = await idbGet<Envelope>(ENVELOPE_KEY);
    if (!env) throw new Error("cofre_inexistente");
    salt = unb64(env.salt);
  }
  const sealed = await seal(session.key, enc.encode(JSON.stringify(session.data)));
  const env: Envelope = { v: 1, salt: b64(salt), iter: ITERATIONS, ...sealed };
  await idbPut(ENVELOPE_KEY, env);
}

/** Foto: reduzida (até 1280 px, JPEG) para caber no aparelho, e cifrada com a mesma chave. */
export async function putPhoto(session: VaultSession, file: Blob): Promise<string> {
  const bytes = new Uint8Array(await (await shrinkImage(file)).arrayBuffer());
  const id = b64(random(9)).replace(/[+/=]/g, "x");
  await idbPut(PHOTO_PREFIX + id, await seal(session.key, bytes));
  return id;
}

export async function getPhoto(session: VaultSession, id: string): Promise<Blob | null> {
  const sealed = await idbGet<Sealed>(PHOTO_PREFIX + id);
  if (!sealed) return null;
  try {
    return new Blob([await open(session.key, sealed)], { type: "image/jpeg" });
  } catch {
    return null;
  }
}

export const deletePhoto = (id: string) => idbDel(PHOTO_PREFIX + id);

async function shrinkImage(file: Blob, max = 1280): Promise<Blob> {
  const bitmap = await createImageBitmap(file);
  const scale = Math.min(1, max / Math.max(bitmap.width, bitmap.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  canvas.getContext("2d")!.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  // Redesenhar no canvas também descarta os metadados da foto (EXIF com local e aparelho).
  return new Promise((resolve, reject) => canvas.toBlob((b) => (b ? resolve(b) : reject(new Error("imagem"))), "image/jpeg", 0.72));
}

/** Apaga o banco inteiro do cofre (sem volta). */
export function wipeVault(): Promise<void> {
  salt = null;
  return new Promise((resolve) => {
    if (!vaultSupported()) return resolve();
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = req.onerror = req.onblocked = () => resolve();
  });
}

export function newId(): string {
  return b64(random(9)).replace(/[+/=]/g, "x");
}

/**
 * Cofre de exemplo (fictício) para demonstração: chave e dados só na memória, nada vai para o IndexedDB.
 * Permite mostrar o diário e o plano sem que alguém precise usar o cofre de verdade.
 */
export async function exampleSession(): Promise<VaultSession> {
  const key = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
  const day = (n: number, h: string) => {
    const d = new Date();
    d.setDate(d.getDate() - n);
    return `${d.toISOString().slice(0, 10)}T${h}`;
  };
  const now = new Date().toISOString();
  const entry = (id: string, when: string, what: string, forms: string[], injuries = "", witnesses = "", care = ""): DiaryEntry => ({
    id, when, what, forms, injuries, witnesses, care, photos: [], created_at: now, updated_at: now,
  });
  return {
    key,
    demo: true,
    data: {
      version: 1,
      created_at: now,
      diary: [
        entry("ex1", day(21, "22:10"), "(Exemplo fictício) Ele pegou meu celular, leu minhas mensagens e disse que eu não ia mais falar com minha irmã.", ["psicologica", "digital"]),
        entry("ex2", day(9, "19:40"), "(Exemplo fictício) Discussão por causa do salário. Ele ficou com meu cartão e disse que eu não precisava de dinheiro.", ["patrimonial", "psicologica"], "", "Vizinha do lado ouviu os gritos."),
        entry("ex3", day(2, "23:15"), "(Exemplo fictício) Ele me empurrou contra a parede e apertou meu braço. Disse que da próxima vez seria pior.", ["fisica", "psicologica"], "Roxo no braço esquerdo.", "", "Fui à UPA no dia seguinte."),
      ],
      plan: {
        roles: [
          { role_id: "guardar_documentos", primary: "Minha irmã", backup: "Amiga do trabalho" },
          { role_id: "receber_filhos", primary: "Minha mãe", backup: "" },
          { role_id: "dar_noticia", primary: "Amiga do trabalho", backup: "Minha irmã" },
        ],
        code_word: "Comprou o fermento?",
        code_word_person: "Minha irmã",
        checkin_person: "Amiga do trabalho",
        notes: "(Exemplo fictício) Cópia do RG e da certidão das crianças com minha irmã.",
        updated_at: now,
      },
    },
  };
}
