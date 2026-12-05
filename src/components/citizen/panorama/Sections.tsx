"use client";

/**
 * Blocos da análise completa (PANORAMA). Narrativa primeiro, gráficos como apoio: cada bloco responde
 * a uma pergunta que ela tem ("o que está acontecendo?", "tem nome?", "o que posso fazer?") e todo
 * número vem traduzido em frase. Textos vêm do servidor, revisados e conferidos pelo SHIELD.
 */

import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Icon } from "@/components/shared/Icon";
import type { AxisStatusView, ChangeView, FormView, LegalView, PanoramaView, PatternView } from "@/lib/contracts";
import { SpeakButton } from "@/lib/a11y";

const LEVEL: Record<number, string> = { 1: "#3f56b5", 2: "#6b3fae", 3: "#ad3479", 4: "#6d1240" };
const TILE_TONES = ["t-lilac", "t-pink", "t-peri", "t-cream"];
const CHANGE_ICON: Record<string, string> = {
  nivel: "▲",
  faixa: "↔",
  nao_se_aplica: "–",
  regra: "§",
  padrao: "∞",
  direito: "⚖",
  forma: "✎",
  acao: "+",
  correcao: "↺",
  equivalencia: "=",
  conflito: "!",
  nenhuma: "✓",
};

// ---------------------------------------------------------------- história em poucas palavras

export function StoryCard({ panorama, busy }: { panorama: PanoramaView; busy: boolean }) {
  return (
    <div className="story-card">
      <div className="row between" style={{ alignItems: "baseline" }}>
        <span className="kicker">Em poucas palavras</span>
        <SpeakButton id="historia" text={panorama.story.join(" ")} label="Ouvir" />
      </div>
      <ol className="story-list" aria-busy={busy}>
        {panorama.story.map((sentence, i) => (
          <motion.li key={sentence} initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.06 * i }}>
            {sentence}
          </motion.li>
        ))}
      </ol>
      <p className="small muted" style={{ margin: 0 }}>
        {panorama.intro}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------- o que mudou

function Dot({ level }: { level: number | null }) {
  return (
    <span className="change-dot" style={{ background: level ? LEVEL[level] : "#cbb2ee" }}>
      {level ?? "—"}
    </span>
  );
}

export function ChangeBanner({ change, onDismiss }: { change: ChangeView; onDismiss: () => void }) {
  const moved = change.level_before !== change.level_after;
  return (
    <motion.section
      id="d-mudou"
      className="change-banner"
      aria-live="polite"
      initial={{ opacity: 0, y: -10, scale: 0.98 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.35 }}
    >
      <div className="row between" style={{ alignItems: "center" }}>
        <strong className="change-title">{change.title}</strong>
        <button type="button" className="btn ghost" onClick={onDismiss}>
          Fechar
        </button>
      </div>
      {moved && (
        <div className="change-levels" aria-hidden="true">
          <Dot level={change.level_before} />
          <span className="change-arrow">→</span>
          <Dot level={change.level_after} />
        </div>
      )}
      <ul className="change-items">
        {change.items.map((item, i) => (
          <motion.li key={`${item.kind}-${i}`} className={`ci-${item.kind}`} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i + 0.1 }}>
            <span className="ci-icon" aria-hidden="true">
              {CHANGE_ICON[item.kind] ?? "•"}
            </span>
            {item.text}
          </motion.li>
        ))}
      </ul>
    </motion.section>
  );
}

// ---------------------------------------------------------------- contar mais: os oito eixos

export function AxesHub({ axes, onOpen, disabled }: { axes: AxisStatusView[]; onOpen: (axisId: string) => void; disabled: boolean }) {
  return (
    <div className="axes-hub">
      {axes.map((axis, i) => {
        const done = axis.total > 0 && axis.answered >= axis.total;
        const ratio = axis.total ? axis.answered / axis.total : 0;
        return (
          <motion.article
            key={axis.axis_id}
            className={`axis-tile ${TILE_TONES[i % TILE_TONES.length]} ${axis.suggested ? "suggested" : ""}`}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.04 * i }}
          >
            <div className="row between" style={{ alignItems: "baseline" }}>
              <span className="axis-kicker">{axis.kicker}</span>
              {axis.suggested && <span className="badge lilac">Sugerido</span>}
            </div>
            <h3>{axis.title}</h3>
            <div className="axis-progress" aria-label={`${axis.answered} de ${axis.total} respondidas`}>
              <span style={{ width: `${Math.round(ratio * 100)}%` }} />
            </div>
            <span className="small">
              {axis.answered} de {axis.total} {done ? "· completo" : ""}
            </span>
            {axis.known.length > 0 && (
              <div className="axis-known">
                {axis.known.slice(0, 3).map((k) => (
                  <span key={k} className="chip">
                    {k}
                  </span>
                ))}
                {axis.known.length > 3 && <span className="chip dashed">+{axis.known.length - 3}</span>}
              </div>
            )}
            {axis.reasons.length > 0 && !done && <span className="small axis-reason">{axis.reasons[0]}</span>}
            <button type="button" className="btn secondary axis-open" disabled={disabled} onClick={() => onOpen(axis.axis_id)}>
              {axis.answered ? "Rever ou contar mais" : "Contar mais"}
            </button>
          </motion.article>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------- formas de violência (art. 7º)

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/**
 * Faixa de pictogramas com as sete formas da lei: as que ela viveu ficam acesas; tocar numa forma abre
 * só aquele cartão (uma ideia por vez). As não marcadas continuam tocáveis, para ela conhecer a lei.
 */
export function FormsMap({ forms }: { forms: FormView[] }) {
  const present = forms.filter((f) => f.present);
  const [active, setActive] = useState<string | null>(present[0]?.form_id ?? null);
  const current = forms.find((f) => f.form_id === active) ?? null;
  return (
    <div className="stack">
      {present.length === 0 && (
        <div className="notice neutral small">
          Você ainda não marcou situações específicas. Se quiser, conte mais em “O que acontece”: dar nome ao que acontece ajuda a decidir com mais
          clareza. Toque numa forma abaixo para saber o que a lei diz.
        </div>
      )}
      <div className="form-strip" role="tablist" aria-label="Formas de violência previstas na lei">
        {forms.map((form) => (
          <button
            key={form.form_id}
            type="button"
            role="tab"
            aria-selected={active === form.form_id}
            className={`form-pick ${form.present ? "lit" : ""} ${active === form.form_id ? "on" : ""}`}
            onClick={() => setActive(active === form.form_id ? null : form.form_id)}
          >
            <Icon name={form.form_id} size={26} />
            <span>{capitalize(form.title.replace(/^Violência\s+/i, ""))}</span>
            {form.present && <span className="form-dot" aria-label="você contou que acontece" />}
          </button>
        ))}
      </div>
      <AnimatePresence mode="wait">
        {current && (
          <motion.article
            key={current.form_id}
            className={`form-tile f-${current.form_id} ${current.present ? "" : "absent"}`}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.22 }}
            role="tabpanel"
          >
            <div className="row between" style={{ alignItems: "baseline", gap: "0.5rem" }}>
              <h3>{current.title}</h3>
              <span className={`badge ${current.present ? "lilac" : ""}`}>{current.present ? "Você contou" : "Na lei"}</span>
            </div>
            {current.present ? (
              <>
                <p className="form-named">{current.named}</p>
                <ul className="form-behaviors">
                  {current.behaviors.map((b) => (
                    <li key={b}>{b}</li>
                  ))}
                </ul>
                <details className="more-inline">
                  <summary>Saiba mais</summary>
                  <p className="small">{current.definition}</p>
                  {current.crime_note && <p className="small form-crime">{current.crime_note}</p>}
                  <span className="form-law">{current.law_ref}</span>
                </details>
              </>
            ) : (
              <>
                <p className="small" style={{ margin: 0 }}>
                  {current.definition}
                </p>
                <span className="form-law">{current.law_ref}</span>
              </>
            )}
          </motion.article>
        )}
      </AnimatePresence>
    </div>
  );
}

// ---------------------------------------------------------------- conexões entre eixos

/** Uma conexão por vez, com setas e pontos; o "porquê" e a dica do plano ficam em "saiba mais". */
export function PatternCards({ patterns }: { patterns: PatternView[] }) {
  const [index, setIndex] = useState(0);
  if (!patterns.length) {
    return <p className="small muted">Nenhuma conexão apareceu ainda. Elas surgem quando o que você conta em temas diferentes se junta.</p>;
  }
  const safe = Math.min(index, patterns.length - 1);
  const pattern = patterns[safe];
  const go = (delta: number) => setIndex((safe + delta + patterns.length) % patterns.length);
  return (
    <div className="patterns-carousel" aria-roledescription="carrossel">
      <AnimatePresence mode="wait">
        <motion.article
          key={pattern.pattern_id}
          className={`pattern tone-${pattern.tone} ${pattern.state}`}
          initial={{ opacity: 0, x: 18 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -18 }}
          transition={{ duration: 0.25 }}
          aria-live="polite"
        >
          <div className="row between" style={{ alignItems: "baseline" }}>
            <h3>{pattern.title}</h3>
            <span className={`badge ${pattern.state === "presente" ? "lilac" : "warn"}`}>
              {pattern.state === "presente" ? "Aparece no que você contou" : "Alguns sinais"}
            </span>
          </div>
          <p>{pattern.meaning}</p>
          <div className="pattern-members">
            {pattern.members
              .filter((m) => m.matches)
              .map((m) => (
                <span key={m.id} className="chip">
                  {m.label}
                </span>
              ))}
          </div>
          <p className="small pattern-hint">→ {pattern.plan_hint}</p>
          <details className="more-inline">
            <summary>Por que isso importa</summary>
            <p className="small muted">{pattern.why}</p>
          </details>
        </motion.article>
      </AnimatePresence>
      {patterns.length > 1 && (
        <div className="voice-nav">
          <button type="button" className="btn ghost" onClick={() => go(-1)} aria-label="Conexão anterior">
            <Icon name="seta_esq" size={18} />
          </button>
          <div className="voice-dots" aria-hidden="true">
            {patterns.map((p, i) => (
              <span key={p.pattern_id} className={i === safe ? "on" : ""} />
            ))}
          </div>
          <span className="small muted">
            {safe + 1} de {patterns.length}
          </span>
          <button type="button" className="btn ghost" onClick={() => go(1)} aria-label="Próxima conexão">
            <Icon name="seta_dir" size={18} />
          </button>
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------- direitos

type RightItem = LegalView["rights"][number] & { law: string };

/**
 * Primeiro o que ela pode pedir (ícone + rótulo curto), depois o que a lei reconhece. Tocar abre a frase
 * completa e, em letra pequena, o artigo (útil para citar no atendimento). A lista por lei fica recolhida.
 */
export function RightsSection({ legal, disclaimer }: { legal: LegalView[]; disclaimer: string }) {
  const [open, setOpen] = useState<string | null>(null);
  if (!legal.length) {
    return <p className="small muted">{disclaimer}</p>;
  }
  const seen = new Set<string>();
  const items: RightItem[] = [];
  for (const frame of legal) {
    for (const right of frame.rights) {
      if (seen.has(right.right_id)) continue;
      seen.add(right.right_id);
      items.push({ ...right, law: frame.law });
    }
  }
  const ask = items.filter((r) => r.kind === "pedir");
  const know = items.filter((r) => r.kind === "saber");
  const chosen = items.find((r) => r.right_id === open) ?? null;
  const anyMaybe = legal.some((f) => f.state === "pode_valer");

  const tile = (r: RightItem) => (
    <button
      key={r.right_id}
      type="button"
      className={`right-tile ${r.state} ${open === r.right_id ? "on" : ""}`}
      aria-expanded={open === r.right_id}
      onClick={() => setOpen(open === r.right_id ? null : r.right_id)}
    >
      <Icon name={r.icon} size={24} />
      <span>{r.short}</span>
      {r.state === "pode_valer" && <span className="right-maybe">pode valer</span>}
    </button>
  );

  return (
    <div className="stack">
      {ask.length > 0 && (
        <div className="stack tight">
          <h3>Você pode pedir</h3>
          <div className="right-grid">{ask.map(tile)}</div>
        </div>
      )}
      <AnimatePresence>
        {chosen && (
          <motion.div
            key={chosen.right_id}
            className="right-detail"
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
          >
            <p>{chosen.text}</p>
            <span className="right-ref">
              {chosen.ref} · {chosen.law}
            </span>
          </motion.div>
        )}
      </AnimatePresence>
      {know.length > 0 && (
        <div className="stack tight">
          <h3>A lei também reconhece</h3>
          <div className="right-grid compact">{know.map(tile)}</div>
        </div>
      )}
      {anyMaybe && (
        <p className="small muted" style={{ margin: 0 }}>
          “Pode valer”: depende de quem é essa pessoa. Você pode contar em “Contar mais”.
        </p>
      )}
      <details className="fold">
        <summary>Ver por lei ({legal.length})</summary>
        <div className="stack tight" style={{ paddingBottom: "0.8rem" }}>
          {legal.map((frame) => (
            <div key={frame.frame_id} className={`right-frame ${frame.state}`}>
              <strong>{frame.title}</strong>
              <span className="small muted"> · {frame.law}</span>
              <p className="small" style={{ margin: "0.2rem 0 0" }}>
                {frame.summary}
              </p>
            </div>
          ))}
        </div>
      </details>
      <p className="small muted" style={{ margin: 0 }}>
        {disclaimer}
      </p>
    </div>
  );
}

// ---------------------------------------------------------------- forças

export function StrengthsSection({ strengths, onOpen }: { strengths: PanoramaView["strengths"]; onOpen: () => void }) {
  if (!strengths.length) {
    return (
      <div className="notice neutral small">
        Conte mais sobre recursos e pessoas de confiança para ver o que joga a seu favor.{" "}
        <button type="button" className="btn ghost" onClick={onOpen}>
          Contar mais
        </button>
      </div>
    );
  }
  return (
    <div className="strengths">
      {strengths.map((s, i) => (
        <motion.article
          key={s.strength_id}
          className="strength"
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ delay: 0.05 * i }}
        >
          <span className="strength-mark" aria-hidden="true">
            ✓
          </span>
          <strong>{s.label}</strong>
          <span className="small">{s.detail}</span>
        </motion.article>
      ))}
    </div>
  );
}
