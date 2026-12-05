"use client";

/**
 * Mitos e verdades (D22, inspirado no Bright Sky): ideias comuns que fazem a mulher duvidar do que vive.
 * Cada cartão mostra a ideia; tocar vira o cartão e mostra o que diz a lei ou a saúde, com a referência.
 * Conteúdo estático da base (knowledge/myths.json), conferido pelo léxico do SHIELD na carga.
 */

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { api } from "@/lib/api";
import type { MythsView } from "@/lib/contracts";
import { Icon } from "@/components/shared/Icon";

let cached: MythsView | null = null;

export function useMyths() {
  const [data, setData] = useState<MythsView | null>(cached);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (cached) return;
    let alive = true;
    api
      .mitos()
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

export function MythCards({ limit }: { limit?: number }) {
  const { data, failed } = useMyths();
  const [open, setOpen] = useState<Set<string>>(new Set());
  if (failed) return <p className="small muted">Não foi possível carregar agora.</p>;
  if (!data)
    return (
      <p className="small muted" role="status">
        Carregando…
      </p>
    );
  const items = limit ? data.items.slice(0, limit) : data.items;
  return (
    <div className="stack tight">
      <p className="small" style={{ margin: 0 }}>
        {data.intro}
      </p>
      <ul className="myth-grid">
        {items.map((m) => {
          const shown = open.has(m.id);
          return (
            <li key={m.id}>
              <button
                type="button"
                className={`myth-card ${shown ? "truth" : ""}`}
                aria-expanded={shown}
                onClick={() =>
                  setOpen((cur) => {
                    const next = new Set(cur);
                    if (next.has(m.id)) next.delete(m.id);
                    else next.add(m.id);
                    return next;
                  })
                }
              >
                <AnimatePresence mode="wait" initial={false}>
                  {shown ? (
                    <motion.span key="t" className="myth-face" initial={{ opacity: 0, rotateX: -60 }} animate={{ opacity: 1, rotateX: 0 }} exit={{ opacity: 0, rotateX: 60 }} transition={{ duration: 0.22 }}>
                      <span className="myth-tag ok">Na verdade</span>
                      <span className="myth-text">{m.truth}</span>
                      <span className="myth-ref">{m.ref}</span>
                    </motion.span>
                  ) : (
                    <motion.span key="m" className="myth-face" initial={{ opacity: 0, rotateX: -60 }} animate={{ opacity: 1, rotateX: 0 }} exit={{ opacity: 0, rotateX: 60 }} transition={{ duration: 0.22 }}>
                      <Icon name={m.icon} size={22} className="myth-icon" />
                      <span className="myth-tag">Dizem</span>
                      <span className="myth-text">“{m.myth}”</span>
                      <span className="myth-hint small">Toque para ver o que diz a lei</span>
                    </motion.span>
                  )}
                </AnimatePresence>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
