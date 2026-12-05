"use client";

/**
 * REDE (D20) — "Você não está sozinha". Três partes, nenhuma guarda ou envia dado:
 *  A. Minha rede: quem ela marcou como "me ajuda" no mapa, o que pedir a quem, mensagens prontas e palavra-código.
 *  B. Vozes: histórias ilustrativas (não são pessoas reais), uma por vez.
 *  C. Grupos e acompanhamento: só serviços verificados do catálogo.
 * Ninguém conversa com ninguém pela plataforma (ver docs/rede_apoio.md).
 * D22: pessoa de reserva, combinado de horário, envio pelo SMS/WhatsApp do próprio aparelho (o AEGIS não envia),
 * roteiros para contar a alguém e, se ela tiver criado o cofre, guardar o plano cifrado no aparelho.
 */

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "motion/react";
import { Accordion } from "radix-ui";
import { toast } from "sonner";
import { api } from "@/lib/api";
import type { CommunityResponse, CommunityView, PanoramaView, PersonView } from "@/lib/contracts";
import { Icon } from "@/components/shared/Icon";
import { RedeAnim } from "@/components/shared/RedeAnim";
import { ServiceCard } from "@/components/shared/ServiceCard";
import { useVault } from "@/components/vault/VaultProvider";

// Cache só em memória desta página.
let cached: CommunityResponse | null = null;

function useCommunity() {
  const [data, setData] = useState<CommunityResponse | null>(cached);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (cached) return;
    let alive = true;
    api
      .rede()
      .then((d) => {
        cached = d;
        if (alive) setData(d);
      })
      .catch(() => alive && setFailed(true));
    return () => {
      alive = false;
    };
  }, []);
  return { data, failed };
}

const ROLE_ICON: Record<string, string> = {
  guardar_documentos: "documento",
  receber_filhos: "filhos",
  guardar_mala: "bolsa",
  dar_noticia: "relogio",
  acompanhar: "maos",
};
const OFFER_ICON: Record<string, string> = { rede_especializada: "casa", apoio_social: "recibo", orientacao_juridica: "justica", apoio_emocional: "telefone" };

/** Copiar é opcional; depois de copiar, ela pode limpar a área de transferência com um toque. */
function CopyButton({ text, onCopied }: { text: string; onCopied: () => void }) {
  return (
    <button
      type="button"
      className="btn ghost small-btn"
      onClick={() =>
        navigator.clipboard
          ?.writeText(text)
          .then(() => {
            onCopied();
            toast("Copiado. Depois, se quiser, limpe a área de transferência.");
          })
          .catch(() => toast("Não foi possível copiar neste aparelho."))
      }
    >
      <Icon name="copiar" size={15} /> Copiar
    </button>
  );
}

/** Abre o SMS ou o WhatsApp do próprio aparelho com o texto pronto. Ela escolhe o contato; o AEGIS não envia nada. */
export function SendButtons({ text }: { text: string }) {
  const body = encodeURIComponent(text);
  return (
    <>
      <a className="btn ghost small-btn" href={`sms:?&body=${body}`}>
        <Icon name="telefone" size={15} /> SMS
      </a>
      <a className="btn ghost small-btn" href={`https://wa.me/?text=${body}`} target="_blank" rel="noopener noreferrer">
        <Icon name="celular" size={15} /> WhatsApp
      </a>
    </>
  );
}

function MessageCard({ title, text, onCopied }: { title: string; text: string; onCopied: () => void }) {
  return (
    <li className="msg-bubble">
      <span className="small muted">{title}</span>
      <p>{text}</p>
      <div className="row" style={{ gap: "0.35rem", flexWrap: "wrap" }}>
        <CopyButton text={text} onCopied={onCopied} />
        <SendButtons text={text} />
      </div>
    </li>
  );
}

const CODE_ACTIONS = [
  { id: "ligar", text: "me liga na hora" },
  { id: "vir", text: "vem até onde eu estou" },
  { id: "190", text: "liga 190 e passa meu endereço" },
];

/** Palavra-código: ela escreve a palavra (só na tela) e o que a pessoa deve fazer; sai uma mensagem pronta. */
function CodeWordBuilder({ spec, onCopied }: { spec: CommunityView["own_network"]["code_word"]; onCopied: () => void }) {
  const [word, setWord] = useState("");
  const [action, setAction] = useState(CODE_ACTIONS[0].id);
  const chosen = word.trim() || spec.examples[0];
  const text = `Vamos combinar: se eu te mandar “${chosen}”, quer dizer que preciso de ajuda agora. Aí você ${
    CODE_ACTIONS.find((a) => a.id === action)?.text
  }. Não comenta com ninguém, tá?`;
  return (
    <div className="code-word">
      <h3>{spec.title}</h3>
      <p className="small" style={{ margin: 0 }}>
        {spec.intro}
      </p>
      <div className="pattern-members">
        {spec.examples.map((e) => (
          <button key={e} type="button" className={`chip-toggle ${word === e ? "on" : ""}`} aria-pressed={word === e} onClick={() => setWord(e)}>
            {e}
          </button>
        ))}
      </div>
      <label className="small stack tight">
        <span className="muted">Ou escreva a sua (fica só nesta tela):</span>
        <input value={word} onChange={(e) => setWord(e.target.value.slice(0, 60))} placeholder={spec.examples[0]} autoComplete="off" />
      </label>
      <div className="pattern-members" role="group" aria-label="O que a pessoa deve fazer">
        {CODE_ACTIONS.map((a) => (
          <button key={a.id} type="button" className={`chip-toggle ${action === a.id ? "on" : ""}`} aria-pressed={action === a.id} onClick={() => setAction(a.id)}>
            {a.text}
          </button>
        ))}
      </div>
      <ul className="msg-list">
        <MessageCard title="Mensagem para combinar" text={text} onCopied={onCopied} />
      </ul>
      <p className="small muted" style={{ margin: 0 }}>
        {spec.tip}
      </p>
    </div>
  );
}

function CheckinBuilder({ spec, onCopied }: { spec: CommunityView["own_network"]["checkin"]; onCopied: () => void }) {
  const [when, setWhen] = useState(spec.times[0]);
  const text = spec.template.replace("{hora}", when);
  return (
    <div className="checkin stack tight">
      <h3 style={{ margin: 0 }}>
        <Icon name="relogio" size={20} /> {spec.title}
      </h3>
      <p className="small" style={{ margin: 0 }}>
        {spec.intro}
      </p>
      <div className="pattern-members" role="group" aria-label="Quando dar notícia">
        {spec.times.map((t) => (
          <button key={t} type="button" className={`chip-toggle ${when === t ? "on" : ""}`} aria-pressed={when === t} onClick={() => setWhen(t)}>
            {t}
          </button>
        ))}
      </div>
      <ul className="msg-list">
        <MessageCard title="Mensagem do combinado" text={text} onCopied={onCopied} />
      </ul>
      <p className="small muted" style={{ margin: 0 }}>
        {spec.note}
      </p>
    </div>
  );
}

function Scripts({ spec, helpers }: { spec: CommunityView["own_network"]["scripts"]; helpers: PersonView[] }) {
  // Roteiros das pessoas que ela marcou no mapa aparecem primeiro.
  const kinds = new Set(helpers.map((h) => h.kind));
  const items = [...spec.items].sort((a, b) => Number(b.kinds.some((k) => kinds.has(k))) - Number(a.kinds.some((k) => kinds.has(k))));
  return (
    <div className="stack tight">
      <h3 style={{ margin: 0 }}>{spec.title}</h3>
      <p className="small" style={{ margin: 0 }}>
        {spec.intro}
      </p>
      <Accordion.Root type="single" collapsible className="script-acc">
        {items.map((it) => (
          <Accordion.Item key={it.id} value={it.id} className="script-item">
            <Accordion.Header asChild>
              <h4 style={{ margin: 0 }}>
                <Accordion.Trigger className="script-trigger">
                  <span>{it.label}</span>
                  {it.kinds.some((k) => kinds.has(k)) && <span className="chip helper-chip">no seu mapa</span>}
                  <Icon name="seta_dir" size={16} className="script-chev" />
                </Accordion.Trigger>
              </h4>
            </Accordion.Header>
            <Accordion.Content className="script-body">
              <p>
                <span className="small muted">Para começar: </span>“{it.opener}”
              </p>
              <p>
                <span className="small muted">Para pedir: </span>“{it.ask}”
              </p>
              <p className="small muted" style={{ margin: 0 }}>
                {it.if_hard}
              </p>
            </Accordion.Content>
          </Accordion.Item>
        ))}
      </Accordion.Root>
    </div>
  );
}

const EXAMPLE_PEOPLE: PersonView[] = [
  { pid: "ex-familia", kind: "familia", kind_label: "Irmã (exemplo)", roles: ["ajuda"], role_labels: ["Me ajuda"], label: "Irmã (exemplo)" },
  { pid: "ex-amizade", kind: "amizade", kind_label: "Amiga do trabalho (exemplo)", roles: ["ajuda"], role_labels: ["Me ajuda"], label: "Amiga (exemplo)" },
  { pid: "ex-vizinhanca", kind: "vizinhanca", kind_label: "Vizinha (exemplo)", roles: ["ajuda"], role_labels: ["Me ajuda"], label: "Vizinha (exemplo)" },
];

type Assign = Record<string, { primary?: string; backup?: string }>;

function Voices({ items, relation }: { items: CommunityResponse["community"]["voices"]["items"]; relation: string | null }) {
  // As que conversam com o vínculo informado vêm primeiro; o vínculo nunca é mostrado.
  const ordered = useMemo(
    () => [...items].sort((a, b) => Number(relation !== null && b.relations.includes(relation)) - Number(relation !== null && a.relations.includes(relation))),
    [items, relation],
  );
  const [index, setIndex] = useState(0);
  const voice = ordered[index];
  const go = (delta: number) => setIndex((i) => (i + delta + ordered.length) % ordered.length);
  return (
    <div className="voice-carousel" aria-roledescription="carrossel">
      <AnimatePresence mode="wait">
        <motion.blockquote
          key={voice.id}
          className="voice-card"
          initial={{ opacity: 0, x: 24 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -24 }}
          transition={{ duration: 0.3 }}
          aria-live="polite"
        >
          <span className="kicker">{voice.theme}</span>
          <p>{voice.text}</p>
          <footer>
            <strong>O que ajudou:</strong> {voice.helped}
          </footer>
        </motion.blockquote>
      </AnimatePresence>
      <div className="voice-nav">
        <button type="button" className="btn ghost" onClick={() => go(-1)} aria-label="História anterior">
          <Icon name="seta_esq" size={18} />
        </button>
        <div className="voice-dots" aria-hidden="true">
          {ordered.map((v, i) => (
            <span key={v.id} className={i === index ? "on" : ""} />
          ))}
        </div>
        <span className="sr-only">
          História {index + 1} de {ordered.length}
        </span>
        <button type="button" className="btn ghost" onClick={() => go(1)} aria-label="Próxima história">
          <Icon name="seta_dir" size={18} />
        </button>
      </div>
    </div>
  );
}

export function RedeDeApoio({ panorama, onOpenPeople }: { panorama: PanoramaView | null; onOpenPeople: (() => void) | null }) {
  const { data, failed } = useCommunity();
  const [role, setRole] = useState<string | null>(null);
  // Plano de rede: papel → pessoa do mapa (principal e reserva). Só na memória; some ao sair. Nunca é enviado.
  // Se ela tiver um cofre aberto, pode guardar o plano cifrado neste aparelho (D22).
  const [assign, setAssign] = useState<Assign>({});
  const { session, update } = useVault();
  // Demonstração: sem mapa de pessoas, a banca pode ver o plano com duas pessoas fictícias (só na tela).
  const [example, setExample] = useState(false);
  const [copiedSomething, setCopiedSomething] = useState(false);
  const [cleared, setCleared] = useState(false);
  const clearClipboard = () =>
    navigator.clipboard
      ?.writeText(" ")
      .then(() => {
        setCleared(true);
        setCopiedSomething(false);
      })
      .catch(() => undefined);

  if (failed) {
    return <div className="notice neutral small">Não foi possível carregar a rede de apoio agora. O 180 orienta sobre o que existe perto de você.</div>;
  }
  if (!data) {
    return (
      <p className="small muted" role="status">
        Carregando…
      </p>
    );
  }
  const { community, services } = data;
  const net = community.own_network;
  const mapped = (panorama?.ecomap.people ?? []).filter((p) => p.roles.includes("ajuda"));
  const helpers = mapped.length ? mapped : example ? EXAMPLE_PEOPLE : [];
  const relation = panorama?.answers.find((a) => a.variable_id === "vinculo")?.values[0] ?? null;
  // Todas as capacidades existem no catálogo (verificado na carga da base).
  const offers = community.groups.what_they_offer;
  const labelOf = (pid?: string) => (pid ? helpers.find((h) => h.pid === pid)?.kind_label ?? "" : "");
  const planned = net.roles.filter((r) => assign[r.id]?.primary || assign[r.id]?.backup);
  const markCopied = () => {
    setCopiedSomething(true);
    setCleared(false);
  };
  const toggle = (roleId: string, slot: "primary" | "backup", pid: string) =>
    setAssign((cur) => {
      const entry = { ...(cur[roleId] ?? {}) };
      if (entry[slot] === pid) delete entry[slot];
      else {
        entry[slot] = pid;
        const other = slot === "primary" ? "backup" : "primary";
        if (entry[other] === pid) delete entry[other]; // a mesma pessoa não é principal e reserva
      }
      return { ...cur, [roleId]: entry };
    });
  const savePlan = () =>
    update((data) => ({
      ...data,
      plan: {
        roles: planned.map((r) => ({ role_id: r.id, primary: labelOf(assign[r.id]?.primary), backup: labelOf(assign[r.id]?.backup) })),
        code_word: data.plan?.code_word ?? "",
        code_word_person: data.plan?.code_word_person ?? "",
        checkin_person: data.plan?.checkin_person ?? "",
        notes: data.plan?.notes ?? "",
        updated_at: new Date().toISOString(),
      },
    }))
      .then(() => toast(session?.demo ? "Exemplo: o plano aparece no cofre de exemplo, sem ser guardado." : "Plano guardado no seu cofre, com senha."))
      .catch(() => toast("O cofre trancou. Abra de novo para guardar."));

  return (
    <div className="stack rede">
      <header className="rede-hero">
        <RedeAnim />
        <h2>{community.title}</h2>
        <p>{community.intro}</p>
        <ul className="rede-promises">
          {community.promises.map((p) => (
            <li key={p}>
              <Icon name="cadeado" size={14} /> {p}
            </li>
          ))}
        </ul>
      </header>

      {/* A. Minha rede */}
      <section className="dash-section stack" aria-labelledby="rede-minha">
        <div>
          <span className="kicker">1 · Quem está do seu lado</span>
          <h2 id="rede-minha">{net.title}</h2>
        </div>
        <p className="small" style={{ margin: 0 }}>
          {net.intro}
        </p>
        {helpers.length > 0 ? (
          <div className="stack tight">
            <span className="small muted">{mapped.length ? net.from_map : "Exemplo com pessoas fictícias (só nesta tela):"}</span>
            <div className="pattern-members">
              {helpers.map((p) => (
                <span key={p.pid} className="chip helper-chip">
                  + {p.kind_label}
                </span>
              ))}
            </div>
          </div>
        ) : (
          <div className="notice neutral small row between" style={{ alignItems: "center", gap: "0.6rem" }}>
            <span>{net.empty_map}</span>
            <span className="row" style={{ gap: "0.4rem" }}>
              {onOpenPeople && (
                <button type="button" className="btn secondary" onClick={onOpenPeople}>
                  Montar mapa
                </button>
              )}
              <button type="button" className="btn ghost small-btn" onClick={() => setExample(true)}>
                Ver com pessoas de exemplo
              </button>
            </span>
          </div>
        )}
        <div className="role-grid">
          {net.roles.map((r) => (
            <button
              key={r.id}
              type="button"
              className={`role-tile ${role === r.id ? "on" : ""}`}
              aria-expanded={role === r.id}
              onClick={() => setRole(role === r.id ? null : r.id)}
            >
              <Icon name={ROLE_ICON[r.id] ?? "pessoa"} size={24} className="role-icon" />
              <span>{r.label}</span>
              {assign[r.id]?.primary && <span className="role-who">{labelOf(assign[r.id]?.primary)}</span>}
            </button>
          ))}
        </div>
        <AnimatePresence>
          {role && (
            <motion.div key={role} className="role-ask" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}>
              <span className="small muted">Um jeito de pedir:</span>
              <p>“{net.roles.find((r) => r.id === role)?.ask}”</p>
              {helpers.length > 0 && (
                <div className="role-assign stack tight">
                  {(["primary", "backup"] as const).map((slot) => (
                    <div key={slot}>
                      <span className="small muted">{slot === "primary" ? "Quem do seu mapa poderia fazer isso?" : net.backup.label}</span>
                      <div className="pattern-members">
                        {helpers.map((h) => {
                          const on = assign[role]?.[slot] === h.pid;
                          return (
                            <button key={h.pid} type="button" className={`chip-toggle ${on ? "on" : ""}`} aria-pressed={on} onClick={() => toggle(role, slot, h.pid)}>
                              {h.kind_label}
                            </button>
                          );
                        })}
                      </div>
                    </div>
                  ))}
                  <span className="small muted">{net.backup.note}</span>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {planned.length > 0 && (
          <div className="net-plan" aria-live="polite">
            <strong>Seu plano de rede</strong>
            <ul>
              {planned.map((r) => (
                <li key={r.id}>
                  <Icon name={ROLE_ICON[r.id] ?? "pessoa"} size={18} /> {r.label}: <strong>{labelOf(assign[r.id]?.primary) || "—"}</strong>
                  {assign[r.id]?.backup && <span className="muted"> · reserva: {labelOf(assign[r.id]?.backup)}</span>}
                </li>
              ))}
            </ul>
            {session ? (
              <button type="button" className="btn secondary small-btn" onClick={savePlan}>
                <Icon name="cadeado" size={15} /> Guardar no meu cofre
              </button>
            ) : (
              <span className="small muted">
                Fica só nesta tela e some quando você sair. Para guardar com senha neste aparelho, use o <Link href="/cofre">cofre</Link>.
              </span>
            )}
          </div>
        )}

        <h3>Mensagens prontas</h3>
        <p className="small muted" style={{ margin: 0 }}>
          <strong>{net.alert.title}.</strong> {net.alert.intro}
        </p>
        <ul className="msg-list">
          {net.messages.map((m) => (
            <MessageCard key={m.id} title={m.title} text={m.text} onCopied={markCopied} />
          ))}
        </ul>
        <div className="row between small" style={{ alignItems: "center", gap: "0.5rem" }}>
          <span className="muted">
            {net.clipboard_note} {net.alert.history_note}
          </span>
          {(copiedSomething || cleared) && (
            <button type="button" className="btn ghost small-btn" onClick={clearClipboard} disabled={cleared}>
              <Icon name="limpar" size={15} /> {cleared ? "Área de transferência limpa" : "Limpar área de transferência"}
            </button>
          )}
        </div>

        <CodeWordBuilder spec={net.code_word} onCopied={markCopied} />
        <CheckinBuilder spec={net.checkin} onCopied={markCopied} />
        <Scripts spec={net.scripts} helpers={helpers} />
      </section>

      {/* B. Vozes */}
      <section className="dash-section stack" aria-labelledby="rede-vozes">
        <div>
          <span className="kicker">2 · Outras mulheres, outros caminhos</span>
          <h2 id="rede-vozes">{community.voices.title}</h2>
        </div>
        <p className="small muted" style={{ margin: 0 }}>
          {community.voices.intro}
        </p>
        <Voices items={community.voices.items} relation={relation} />
      </section>

      {/* C. Grupos e acompanhamento */}
      <section className="dash-section stack" aria-labelledby="rede-grupos">
        <div>
          <span className="kicker">3 · Apoio de perto</span>
          <h2 id="rede-grupos">{community.groups.title}</h2>
        </div>
        <p className="small" style={{ margin: 0 }}>
          {community.groups.intro}
        </p>
        <ul className="offer-grid">
          {offers.map((o) => (
            <li key={o.capability}>
              <Icon name={OFFER_ICON[o.capability] ?? "casa"} size={24} className="role-icon" />
              <span className="small">{o.text}</span>
            </li>
          ))}
        </ul>
        <Link href="/mapa" className="map-cta">
          <Icon name="casa" size={22} />
          <span>
            <strong>Ver no mapa os serviços de Goiás</strong>
            <span className="small">Delegacias da Mulher, CREAS, Defensoria, saúde e urgência perto da sua cidade.</span>
          </span>
          <Icon name="seta_dir" size={18} />
        </Link>
        {services.length ? (
          <div className="stack tight">
            {services.map((s) => (
              <ServiceCard key={s.service_id} service={s} />
            ))}
          </div>
        ) : (
          <div className="notice neutral small">{community.groups.empty}</div>
        )}
      </section>

      <aside className="notice neutral small">
        <strong>{community.future.title}.</strong> {community.future.text}
      </aside>
    </div>
  );
}
