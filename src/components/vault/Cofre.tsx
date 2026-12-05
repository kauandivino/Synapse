"use client";

/**
 * Meu cofre (D22): diário de acontecimentos com fotos, plano de rede salvo e proteção do aparelho.
 * Tudo cifrado no próprio celular (src/lib/vault.ts); o servidor do AEGIS nunca recebe nada daqui.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import Link from "next/link";
import { Tabs } from "radix-ui";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { CommunityView } from "@/lib/contracts";
import { offlineSupported, setDisguise, setOffline, useDeviceFlag, wipeDevice } from "@/lib/device";
import {
  createVault,
  deletePhoto,
  exampleSession,
  getPhoto,
  MAX_PHOTOS,
  MIN_PASSPHRASE,
  newId,
  putPhoto,
  unlockVault,
  vaultExists,
  vaultSupported,
  type DiaryEntry,
  type SavedPlan,
  type VaultSession,
} from "@/lib/vault";
import { Icon } from "@/components/shared/Icon";
import { ConfirmDialog } from "@/components/shared/Overlays";
import { SendButtons } from "@/components/citizen/rede/RedeDeApoio";
import { useVault } from "./VaultProvider";

export const FORMS: { id: string; label: string }[] = [
  { id: "fisica", label: "Física" },
  { id: "psicologica", label: "Psicológica" },
  { id: "sexual", label: "Sexual" },
  { id: "patrimonial", label: "Patrimonial" },
  { id: "moral", label: "Moral" },
  { id: "digital", label: "Pelo celular ou internet" },
  { id: "vicaria", label: "Usando os filhos" },
];

function localNow(): string {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
}

function formatWhen(when: string): string {
  const [date, time] = when.split("T");
  return `${date.split("-").reverse().join("/")}${time ? ` às ${time}` : ""}`;
}

// ---------------------------------------------------------------- criar e abrir

function CreateVault({ onCreated }: { onCreated: (s: VaultSession) => void }) {
  const [pass, setPass] = useState("");
  const [again, setAgain] = useState("");
  const [disguise, setDisguiseChoice] = useState(false);
  const [offline, setOfflineChoice] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const submit = async () => {
    if (pass.length < MIN_PASSPHRASE) return setError(`A senha precisa ter pelo menos ${MIN_PASSPHRASE} caracteres. Uma frase curta é mais fácil de lembrar.`);
    if (pass !== again) return setError("As duas senhas não estão iguais.");
    setBusy(true);
    setError(null);
    try {
      const session = await createVault(pass);
      if (disguise) setDisguise(true);
      if (offline) await setOffline(true);
      setPass("");
      setAgain("");
      onCreated(session);
      toast("Cofre criado. Ele tranca sozinho depois de 5 minutos sem uso.");
    } catch {
      setError("Não foi possível criar o cofre neste navegador.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <div className="stack">
      <section className="card stack">
        <span className="kicker">Opcional · só neste aparelho</span>
        <h1 style={{ margin: 0 }}>Meu cofre</h1>
        <p style={{ margin: 0 }}>
          Um lugar protegido por senha para anotar o que acontece, guardar fotos e salvar seu plano de rede. Tudo fica cifrado neste celular. O AEGIS
          não recebe nem vê nada.
        </p>
        <ul className="vault-facts">
          <li>
            <Icon name="cadeado" size={18} /> Sem a senha, o conteúdo não pode ser lido.
          </li>
          <li>
            <Icon name="relogio" size={18} /> Tranca sozinho depois de 5 minutos sem uso.
          </li>
          <li>
            <Icon name="alerta" size={18} /> Se esquecer a senha, não há como recuperar. Só dá para apagar e começar de novo.
          </li>
          <li>
            <Icon name="celular" size={18} /> Se alguém puder obrigar você a abrir o celular, pense se é seguro ter o cofre. Você pode apagar tudo com um toque.
          </li>
        </ul>
      </section>
      <section className="card stack">
        <h2 style={{ margin: 0 }}>Criar o cofre</h2>
        <label className="stack tight">
          <span className="label">Senha (uma frase só sua, como “bolo da vó 1987”)</span>
          <input type="password" value={pass} onChange={(e) => setPass(e.target.value)} autoComplete="new-password" />
        </label>
        <label className="stack tight">
          <span className="label">Repita a senha</span>
          <input type="password" value={again} onChange={(e) => setAgain(e.target.value)} autoComplete="new-password" />
        </label>
        <label className="check-row">
          <input type="checkbox" checked={disguise} onChange={(e) => setDisguiseChoice(e.target.checked)} />
          <span>
            <strong>Ligar o disfarce.</strong> Este endereço passa a abrir como “Caderno de Receitas”. Para entrar, digite sua senha na busca de
            receitas.
          </span>
        </label>
        {offlineSupported() && (
          <label className="check-row">
            <input type="checkbox" checked={offline} onChange={(e) => setOfflineChoice(e.target.checked)} />
            <span>
              <strong>Funcionar sem internet.</strong> Guarda uma cópia do site para abrir o cofre, o mapa e os canais de ajuda mesmo sem conexão.
            </span>
          </label>
        )}
        {error && (
          <div className="notice alert small" role="alert">
            {error}
          </div>
        )}
        <button type="button" className="btn primary" onClick={submit} disabled={busy}>
          {busy ? "Criando…" : "Criar meu cofre"}
        </button>
      </section>
      <ExampleButton onOpen={onCreated} />
    </div>
  );
}

/** Demonstração: abre um cofre fictício só na memória, para mostrar diário e plano sem uso real. */
function ExampleButton({ onOpen }: { onOpen: (s: VaultSession) => void }) {
  return (
    <div className="notice neutral small row between" style={{ alignItems: "center", gap: "0.6rem" }}>
      <span>Quer ver como fica antes de criar? Abra um cofre de exemplo, com dados fictícios. Nada é guardado.</span>
      <button type="button" className="btn secondary small-btn" onClick={() => void exampleSession().then(onOpen)}>
        Ver exemplo
      </button>
    </div>
  );
}

function UnlockVault({ onOpen, onWiped }: { onOpen: (s: VaultSession) => void; onWiped: () => void }) {
  const [pass, setPass] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const [confirm, setConfirm] = useState(false);
  const fails = useRef(0);
  const submit = async () => {
    setBusy(true);
    setError(false);
    // Espera crescente depois de várias tentativas erradas (atrapalha quem tenta adivinhar na tela).
    if (fails.current >= 3) await new Promise((r) => setTimeout(r, Math.min(30_000, 1000 * 2 ** (fails.current - 3))));
    const session = await unlockVault(pass);
    setBusy(false);
    if (session) {
      fails.current = 0;
      setPass("");
      onOpen(session);
    } else {
      fails.current += 1;
      setError(true);
    }
  };
  return (
    <section className="card stack" style={{ maxWidth: 520 }}>
      <h1 style={{ margin: 0 }}>
        <Icon name="cadeado" size={26} /> Meu cofre
      </h1>
      <form
        className="stack tight"
        onSubmit={(e) => {
          e.preventDefault();
          void submit();
        }}
      >
        <label className="stack tight">
          <span className="label">Senha</span>
          <input type="password" value={pass} onChange={(e) => setPass(e.target.value)} autoComplete="current-password" autoFocus />
        </label>
        {error && (
          <div className="notice alert small" role="alert">
            Senha não confere.
          </div>
        )}
        <button type="submit" className="btn primary" disabled={busy || !pass}>
          {busy ? "Abrindo…" : "Abrir"}
        </button>
      </form>
      <button type="button" className="btn ghost small-btn" onClick={() => setConfirm(true)}>
        Esqueci a senha
      </button>
      <ExampleButton onOpen={onOpen} />
      <ConfirmDialog
        open={confirm}
        onOpenChange={setConfirm}
        title="Apagar o cofre?"
        confirmLabel="Apagar tudo deste aparelho"
        tone="danger"
        onConfirm={async () => {
          await wipeDevice();
          onWiped();
          toast("Tudo apagado deste aparelho.");
        }}
      >
        <p>Sem a senha, ninguém consegue abrir o cofre, nem o AEGIS. A única saída é apagar tudo e criar um novo, se quiser.</p>
      </ConfirmDialog>
    </section>
  );
}

// ---------------------------------------------------------------- diário

function VaultPhoto({ session, id, onRemove }: { session: VaultSession; id: string; onRemove?: () => void }) {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let alive = true;
    let made: string | null = null;
    void getPhoto(session, id).then((blob) => {
      if (!alive || !blob) return;
      made = URL.createObjectURL(blob);
      setUrl(made);
    });
    return () => {
      alive = false;
      if (made) URL.revokeObjectURL(made);
    };
  }, [session, id]);
  return (
    <span className="vault-photo">
      {url ? <img src={url} alt="Foto do registro" /> : <span className="small muted">…</span>}
      {onRemove && (
        <button type="button" className="btn ghost small-btn" onClick={onRemove} aria-label="Tirar esta foto do registro">
          <Icon name="limpar" size={14} />
        </button>
      )}
    </span>
  );
}

function EntryForm({
  session,
  initial,
  totalPhotos,
  onSave,
  onCancel,
}: {
  session: VaultSession;
  initial: DiaryEntry | null;
  totalPhotos: number;
  onSave: (entry: DiaryEntry) => Promise<void>;
  onCancel: () => void;
}) {
  const [entry, setEntry] = useState<DiaryEntry>(
    () =>
      initial ?? {
        id: newId(),
        when: localNow(),
        what: "",
        forms: [],
        injuries: "",
        witnesses: "",
        care: "",
        photos: [],
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
  );
  const [busy, setBusy] = useState(false);
  const set = <K extends keyof DiaryEntry>(k: K, v: DiaryEntry[K]) => setEntry((e) => ({ ...e, [k]: v }));
  const room = MAX_PHOTOS - totalPhotos - (entry.photos.length - (initial?.photos.length ?? 0));

  const addPhotos = async (files: FileList | null) => {
    if (!files?.length) return;
    const list = Array.from(files).slice(0, Math.max(0, room));
    if (list.length < files.length) toast(`O cofre guarda até ${MAX_PHOTOS} fotos.`);
    setBusy(true);
    try {
      const ids: string[] = [];
      for (const f of list) ids.push(await putPhoto(session, f));
      setEntry((e) => ({ ...e, photos: [...e.photos, ...ids] }));
    } catch {
      toast("Não foi possível guardar a foto.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="card stack diary-form">
      <h3 style={{ margin: 0 }}>{initial ? "Editar registro" : "Novo registro"}</h3>
      <label className="stack tight">
        <span className="label">Quando aconteceu</span>
        <input type="datetime-local" value={entry.when} max={localNow()} onChange={(e) => set("when", e.target.value)} />
      </label>
      <label className="stack tight">
        <span className="label">O que aconteceu</span>
        <textarea rows={4} maxLength={2000} value={entry.what} onChange={(e) => set("what", e.target.value)} placeholder="Escreva do seu jeito. Datas, palavras ditas, ameaças." />
      </label>
      <div className="stack tight">
        <span className="label">Que tipo de violência (pode marcar mais de uma)</span>
        <div className="pattern-members">
          {FORMS.map((f) => {
            const on = entry.forms.includes(f.id);
            return (
              <button
                key={f.id}
                type="button"
                className={`chip-toggle ${on ? "on" : ""}`}
                aria-pressed={on}
                onClick={() => set("forms", on ? entry.forms.filter((x) => x !== f.id) : [...entry.forms, f.id])}
              >
                <Icon name={f.id} size={15} /> {f.label}
              </button>
            );
          })}
        </div>
      </div>
      <label className="stack tight">
        <span className="label">Machucados ou marcas</span>
        <textarea rows={2} maxLength={800} value={entry.injuries} onChange={(e) => set("injuries", e.target.value)} />
      </label>
      <label className="stack tight">
        <span className="label">Quem viu ou ouviu (se for seguro anotar)</span>
        <textarea rows={2} maxLength={600} value={entry.witnesses} onChange={(e) => set("witnesses", e.target.value)} />
      </label>
      <label className="stack tight">
        <span className="label">Procurei atendimento? Onde?</span>
        <input maxLength={300} value={entry.care} onChange={(e) => set("care", e.target.value)} />
      </label>
      <div className="stack tight">
        <span className="label">Fotos (cifradas no cofre)</span>
        <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap" }}>
          {entry.photos.map((id) => (
            <VaultPhoto key={id} session={session} id={id} onRemove={() => set("photos", entry.photos.filter((p) => p !== id))} />
          ))}
        </div>
        {session.demo ? (
          <span className="small muted">No exemplo, fotos ficam desligadas (nada é guardado).</span>
        ) : room > 0 ? (
          <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap" }}>
            <label className="btn secondary small-btn">
              Tirar foto
              <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => void addPhotos(e.target.files)} />
            </label>
            <label className="btn secondary small-btn">
              Escolher da galeria
              <input type="file" accept="image/*" multiple hidden onChange={(e) => void addPhotos(e.target.files)} />
            </label>
          </div>
        ) : (
          <span className="small muted">Limite de {MAX_PHOTOS} fotos no cofre.</span>
        )}
        <span className="small muted">
          A foto é reduzida e cifrada aqui, sem a localização gravada pela câmera. Fotos escolhidas da galeria continuam na galeria: apague de lá se
          precisar. Em geral, as tiradas pelo botão “Tirar foto” não vão para a galeria, mas confira no seu celular.
        </span>
      </div>
      <div className="row" style={{ gap: "0.5rem" }}>
        <button
          type="button"
          className="btn primary"
          disabled={busy || (!entry.what.trim() && !entry.photos.length && !entry.injuries.trim())}
          onClick={async () => {
            setBusy(true);
            await onSave({ ...entry, updated_at: new Date().toISOString() });
            setBusy(false);
          }}
        >
          {busy ? "Guardando…" : "Guardar no cofre"}
        </button>
        <button type="button" className="btn ghost" onClick={onCancel}>
          Cancelar
        </button>
      </div>
    </div>
  );
}

function DiaryPrint({ session, entries }: { session: VaultSession; entries: DiaryEntry[] }) {
  return createPortal(
    <div className="diary-print" aria-hidden="true">
      <h1>Registro pessoal de acontecimentos</h1>
      <p>
        Anotações feitas pela própria pessoa, para ajudar a lembrar datas e detalhes no atendimento. Não é boletim de ocorrência nem documento
        oficial. AEGIS · protótipo de pesquisa.
      </p>
      {entries.map((e) => (
        <section key={e.id}>
          <h2>{formatWhen(e.when)}</h2>
          {e.forms.length > 0 && <p>Tipo: {e.forms.map((f) => FORMS.find((x) => x.id === f)?.label ?? f).join(", ")}</p>}
          {e.what && <p>{e.what}</p>}
          {e.injuries && <p>Machucados ou marcas: {e.injuries}</p>}
          {e.witnesses && <p>Quem viu ou ouviu: {e.witnesses}</p>}
          {e.care && <p>Atendimento: {e.care}</p>}
          <div className="diary-print-photos">
            {e.photos.map((id) => (
              <VaultPhoto key={id} session={session} id={id} />
            ))}
          </div>
        </section>
      ))}
    </div>,
    document.body,
  );
}

function Diary({ session }: { session: VaultSession }) {
  const { update } = useVault();
  const [editing, setEditing] = useState<DiaryEntry | "new" | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<DiaryEntry | null>(null);
  const [confirmPrint, setConfirmPrint] = useState(false);
  const [printing, setPrinting] = useState(false);
  const entries = useMemo(() => [...session.data.diary].sort((a, b) => b.when.localeCompare(a.when)), [session.data.diary]);
  const totalPhotos = entries.reduce((n, e) => n + e.photos.length, 0);

  useEffect(() => {
    if (!printing) return;
    document.body.classList.add("printing-diary");
    const done = () => {
      document.body.classList.remove("printing-diary");
      setPrinting(false);
    };
    window.addEventListener("afterprint", done);
    // Dá tempo de as fotos decifradas aparecerem antes de abrir a impressão.
    const t = window.setTimeout(() => window.print(), 600);
    return () => {
      window.clearTimeout(t);
      window.removeEventListener("afterprint", done);
      document.body.classList.remove("printing-diary");
    };
  }, [printing]);

  const save = async (entry: DiaryEntry) => {
    const before = session.data.diary.find((e) => e.id === entry.id);
    const dropped = before ? before.photos.filter((p) => !entry.photos.includes(p)) : [];
    await update((d) => ({ ...d, diary: before ? d.diary.map((e) => (e.id === entry.id ? entry : e)) : [...d.diary, entry] }));
    await Promise.all(dropped.map(deletePhoto));
    setEditing(null);
    toast("Registro guardado no cofre.");
  };

  return (
    <div className="stack">
      <div className="notice neutral small">
        Anotar o que acontece, com data, pode ajudar você a lembrar e a mostrar no atendimento, se quiser. A autoridade decide o que usar. Não é
        boletim de ocorrência.
      </div>
      {editing ? (
        <EntryForm
          session={session}
          initial={editing === "new" ? null : editing}
          totalPhotos={totalPhotos}
          onSave={save}
          onCancel={() => setEditing(null)}
        />
      ) : (
        <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
          <button type="button" className="btn primary" onClick={() => setEditing("new")}>
            + Novo registro
          </button>
          {entries.length > 0 && (
            <button type="button" className="btn secondary" onClick={() => setConfirmPrint(true)}>
              <Icon name="imprimir" size={16} /> Levar para o atendimento
            </button>
          )}
        </div>
      )}
      {entries.length === 0 && !editing && <p className="small muted">Nenhum registro ainda.</p>}
      <ol className="diary-list">
        {entries.map((e) => (
          <li key={e.id} className={`diary-item ${open === e.id ? "open" : ""}`}>
            <button type="button" className="diary-head" aria-expanded={open === e.id} onClick={() => setOpen(open === e.id ? null : e.id)}>
              <span className="diary-date">{formatWhen(e.when)}</span>
              <span className="diary-forms" aria-label={e.forms.map((f) => FORMS.find((x) => x.id === f)?.label).join(", ")}>
                {e.forms.map((f) => (
                  <Icon key={f} name={f} size={16} />
                ))}
              </span>
              <span className="diary-snip">{e.what || e.injuries || "(sem texto)"}</span>
              {e.photos.length > 0 && <span className="small muted">{e.photos.length} foto(s)</span>}
            </button>
            {open === e.id && (
              <div className="diary-body stack tight">
                {e.what && <p>{e.what}</p>}
                {e.injuries && (
                  <p>
                    <span className="small muted">Machucados ou marcas: </span>
                    {e.injuries}
                  </p>
                )}
                {e.witnesses && (
                  <p>
                    <span className="small muted">Quem viu ou ouviu: </span>
                    {e.witnesses}
                  </p>
                )}
                {e.care && (
                  <p>
                    <span className="small muted">Atendimento: </span>
                    {e.care}
                  </p>
                )}
                <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap" }}>
                  {e.photos.map((id) => (
                    <VaultPhoto key={id} session={session} id={id} />
                  ))}
                </div>
                <div className="row" style={{ gap: "0.4rem" }}>
                  <button type="button" className="btn secondary small-btn" onClick={() => setEditing(e)}>
                    Editar
                  </button>
                  <button type="button" className="btn ghost small-btn" onClick={() => setConfirmDelete(e)}>
                    Apagar
                  </button>
                </div>
              </div>
            )}
          </li>
        ))}
      </ol>
      <ConfirmDialog
        open={confirmDelete !== null}
        onOpenChange={(o) => !o && setConfirmDelete(null)}
        title="Apagar este registro?"
        confirmLabel="Apagar registro"
        tone="danger"
        onConfirm={async () => {
          const target = confirmDelete;
          if (!target) return;
          await update((d) => ({ ...d, diary: d.diary.filter((x) => x.id !== target.id) }));
          await Promise.all(target.photos.map(deletePhoto));
          toast("Registro apagado.");
        }}
      >
        <p>O registro e as fotos dele saem do cofre. Não dá para desfazer.</p>
      </ConfirmDialog>
      <ConfirmDialog
        open={confirmPrint}
        onOpenChange={setConfirmPrint}
        title="Imprimir ou salvar em PDF?"
        confirmLabel="Continuar"
        onConfirm={() => setPrinting(true)}
      >
        <p>
          O papel ou o PDF ficam fora do cofre, sem senha. Guarde em lugar seguro ou entregue direto no atendimento. Se salvar no celular, o arquivo
          pode aparecer em “Downloads”.
        </p>
      </ConfirmDialog>
      {printing && <DiaryPrint session={session} entries={entries} />}
    </div>
  );
}

// ---------------------------------------------------------------- plano salvo

function PlanEditor({ session }: { session: VaultSession }) {
  const { update } = useVault();
  const [roles, setRoles] = useState<CommunityView["own_network"]["roles"] | null>(null);
  const [plan, setPlan] = useState<SavedPlan>(
    () =>
      session.data.plan ?? { roles: [], code_word: "", code_word_person: "", checkin_person: "", notes: "", updated_at: new Date().toISOString() },
  );
  useEffect(() => {
    api
      .rede()
      .then((d) => setRoles(d.community.own_network.roles))
      .catch(() => setRoles([]));
  }, []);
  const ids = [...new Set([...(roles ?? []).map((r) => r.id), ...plan.roles.map((r) => r.role_id)])];
  const labelOf = (id: string) => roles?.find((r) => r.id === id)?.label ?? id.replace(/_/g, " ");
  const roleOf = (id: string) => plan.roles.find((r) => r.role_id === id) ?? { role_id: id, primary: "", backup: "" };
  const setRole = (id: string, slot: "primary" | "backup", value: string) =>
    setPlan((p) => ({ ...p, roles: [...p.roles.filter((r) => r.role_id !== id), { ...roleOf(id), [slot]: value.slice(0, 60) }] }));
  const codeMsg = plan.code_word.trim()
    ? `Lembra do nosso combinado? Se eu te mandar “${plan.code_word.trim()}”, quer dizer que preciso de ajuda agora.`
    : null;

  return (
    <div className="stack">
      <p className="small muted" style={{ margin: 0 }}>
        Escreva como quiser, por exemplo “minha irmã” ou “vizinha do 3”. Fica só no cofre deste aparelho.
      </p>
      <div className="plan-grid">
        {ids.map((id) => (
          <div key={id} className="plan-row">
            <strong>{labelOf(id)}</strong>
            <input aria-label={`${labelOf(id)}: quem`} placeholder="Quem" value={roleOf(id).primary} onChange={(e) => setRole(id, "primary", e.target.value)} />
            <input
              aria-label={`${labelOf(id)}: se essa pessoa não puder`}
              placeholder="Se essa pessoa não puder"
              value={roleOf(id).backup}
              onChange={(e) => setRole(id, "backup", e.target.value)}
            />
          </div>
        ))}
      </div>
      <div className="plan-grid">
        <label className="stack tight">
          <span className="label">Palavra-código</span>
          <input value={plan.code_word} maxLength={60} onChange={(e) => setPlan((p) => ({ ...p, code_word: e.target.value }))} />
        </label>
        <label className="stack tight">
          <span className="label">Quem sabe a palavra</span>
          <input value={plan.code_word_person} maxLength={60} onChange={(e) => setPlan((p) => ({ ...p, code_word_person: e.target.value }))} />
        </label>
        <label className="stack tight">
          <span className="label">Com quem combino horário de dar notícia</span>
          <input value={plan.checkin_person} maxLength={60} onChange={(e) => setPlan((p) => ({ ...p, checkin_person: e.target.value }))} />
        </label>
      </div>
      {codeMsg && (
        <div className="msg-bubble">
          <span className="small muted">Lembrar o combinado</span>
          <p>{codeMsg}</p>
          <div className="row" style={{ gap: "0.35rem" }}>
            <SendButtons text={codeMsg} />
          </div>
        </div>
      )}
      <label className="stack tight">
        <span className="label">Anotações (documentos, rotas, telefones que já sabe de cor)</span>
        <textarea rows={4} maxLength={1500} value={plan.notes} onChange={(e) => setPlan((p) => ({ ...p, notes: e.target.value }))} />
      </label>
      <button
        type="button"
        className="btn primary"
        onClick={() =>
          update((d) => ({ ...d, plan: { ...plan, updated_at: new Date().toISOString() } }))
            .then(() => toast("Plano guardado no cofre."))
            .catch(() => toast("O cofre trancou. Abra de novo para guardar."))
        }
      >
        Guardar plano
      </button>
    </div>
  );
}

// ---------------------------------------------------------------- proteção do aparelho

function Protection({ onWiped }: { onWiped: () => void }) {
  const disguised = useDeviceFlag("disguise");
  const offline = useDeviceFlag("offline");
  const { lock, session } = useVault();
  const [confirmWipe, setConfirmWipe] = useState(false);
  if (session?.demo) {
    return (
      <div className="stack">
        <div className="notice neutral">
          No cofre de verdade, aqui ficam: o <strong>disfarce “Caderno de Receitas”</strong> (o site abre como receitas e a senha digitada na
          busca abre o AEGIS), a <strong>cópia sem internet</strong> e o botão <strong>Apagar tudo deste aparelho</strong>. No exemplo eles
          ficam desligados, porque não há senha nem nada guardado.
        </div>
        <button type="button" className="btn secondary" onClick={lock}>
          Sair do exemplo
        </button>
      </div>
    );
  }
  return (
    <div className="stack">
      <div className="card stack tight">
        <label className="check-row">
          <input
            type="checkbox"
            checked={disguised}
            onChange={(e) => {
              setDisguise(e.target.checked);
              toast(e.target.checked ? "Disfarce ligado. Ao trancar, aparece o Caderno de Receitas." : "Disfarce desligado.");
            }}
          />
          <span>
            <strong>Disfarce “Caderno de Receitas”.</strong> Com o cofre trancado, este endereço abre como um caderno de receitas. Para entrar, digite
            sua senha na busca e toque em Buscar. Se instalar na tela inicial com o disfarce ligado, o nome e o ícone também ficam de receitas.
          </span>
        </label>
        <p className="small muted" style={{ margin: 0 }}>
          Com o disfarce, os botões de ajuda não aparecem na primeira tela. Em perigo, ligue 190 direto do telefone.
        </p>
      </div>
      {offlineSupported() && (
        <div className="card stack tight">
          <label className="check-row">
            <input
              type="checkbox"
              checked={offline}
              onChange={async (e) => {
                const ok = await setOffline(e.target.checked);
                toast(ok ? (e.target.checked ? "Cópia sem internet ativada." : "Cópia sem internet removida.") : "Este navegador não permitiu.");
              }}
            />
            <span>
              <strong>Funcionar sem internet.</strong> Guarda neste aparelho uma cópia do site (cofre, mapa, canais de ajuda). A conversa continua
              precisando de internet e nunca fica guardada.
            </span>
          </label>
        </div>
      )}
      <div className="row" style={{ gap: "0.5rem", flexWrap: "wrap" }}>
        <button type="button" className="btn secondary" onClick={lock}>
          <Icon name="cadeado" size={16} /> Trancar agora
        </button>
        <button type="button" className="btn danger" onClick={() => setConfirmWipe(true)}>
          Apagar tudo deste aparelho
        </button>
      </div>
      <ConfirmDialog
        open={confirmWipe}
        onOpenChange={setConfirmWipe}
        title="Apagar tudo deste aparelho?"
        confirmLabel="Apagar tudo"
        tone="danger"
        onConfirm={async () => {
          lock();
          await wipeDevice();
          onWiped();
          toast("Tudo apagado deste aparelho.");
        }}
      >
        <p>Some o cofre (registros, fotos, plano), o disfarce e a cópia sem internet. Não dá para desfazer.</p>
      </ConfirmDialog>
    </div>
  );
}

// ---------------------------------------------------------------- página

export function CofreApp() {
  const { session, open, lock } = useVault();
  const [exists, setExists] = useState<boolean | null>(null);
  const [supported, setSupported] = useState(true);
  useEffect(() => {
    setSupported(vaultSupported());
    void vaultExists().then(setExists);
  }, [session]);

  if (!supported) {
    return <div className="notice neutral">Este navegador não permite guardar com segurança. Use os canais de ajuda no rodapé.</div>;
  }
  if (exists === null) return <p className="muted">Carregando…</p>;
  if (!session && !exists) return <CreateVault onCreated={(s) => open(s)} />;
  if (!session) return <UnlockVault onOpen={open} onWiped={() => setExists(false)} />;

  return (
    <div className="stack">
      <div className="row between" style={{ alignItems: "center", gap: "0.6rem" }}>
        <h1 style={{ margin: 0 }}>
          <Icon name="cadeado" size={26} /> Meu cofre
        </h1>
        <button type="button" className="btn ghost" onClick={lock}>
          {session.demo ? "Sair do exemplo" : "Trancar"}
        </button>
      </div>
      {session.demo && (
        <div className="notice alert small" role="note">
          <strong>Exemplo com dados fictícios.</strong> Nada aqui é guardado: some ao sair ou recarregar.
        </div>
      )}
      <Tabs.Root defaultValue="diario" className="ui-tabs">
        <Tabs.List className="ui-tabs-list" aria-label="Partes do cofre">
          <Tabs.Trigger value="diario" className="ui-tab">
            <Icon name="documento" size={18} /> Diário
          </Tabs.Trigger>
          <Tabs.Trigger value="plano" className="ui-tab">
            <Icon name="rede" size={18} /> Meu plano
          </Tabs.Trigger>
          <Tabs.Trigger value="protecao" className="ui-tab">
            <Icon name="protecao" size={18} /> Proteção
          </Tabs.Trigger>
        </Tabs.List>
        <Tabs.Content value="diario" className="ui-tab-panel">
          <Diary session={session} />
        </Tabs.Content>
        <Tabs.Content value="plano" className="ui-tab-panel">
          <PlanEditor session={session} />
        </Tabs.Content>
        <Tabs.Content value="protecao" className="ui-tab-panel">
          <Protection
            onWiped={() => {
              setExists(false);
            }}
          />
        </Tabs.Content>
      </Tabs.Root>
      <p className="small muted" style={{ margin: 0 }}>
        Precisa de serviços? <Link href="/mapa">Ver o mapa de Goiás</Link> · <Link href="/ajuda">Canais de ajuda</Link>
      </p>
    </div>
  );
}
