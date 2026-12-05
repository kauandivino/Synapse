"use client";

import { useId } from "react";
import type { HelpChannel, SupportCard as SupportCardData } from "@/lib/contracts";
import { SpeakButton } from "@/lib/a11y";

/**
 * Cartão de acolhimento: responde ao que a mulher escreveu (ex.: medo, sofrimento intenso).
 * Os canais vêm da lista de ajuda enviada pelo servidor; nenhum contato é inventado aqui.
 */
export function SupportCard({ card, help }: { card: SupportCardData; help: HelpChannel[] }) {
  const titleId = useId();
  const channels = card.channel_ids
    .map((id) => help.find((channel) => channel.id === id))
    .filter((channel): channel is HelpChannel => Boolean(channel));
  return (
    <section className="support-card" aria-labelledby={titleId}>
      <h2 id={titleId}>{card.title}</h2>
      <p>{card.text}</p>
      {channels.length > 0 && (
        <div className="row">
          {channels.map((channel) => {
            // "Ligue 180 — Central…" → "Ligar 180"; "CVV 188 — …" → "Ligar 188 · CVV" (sem repetir o número).
            const name = channel.label.split("—")[0].replace(/^Ligue\s+/i, "").replace(channel.phone, "").trim();
            return (
              <a key={channel.id} className={`btn ${channel.kind === "emergencia" ? "danger" : "secondary"}`} href={channel.href}>
                Ligar {channel.phone}
                {name ? ` · ${name}` : ""}
              </a>
            );
          })}
        </div>
      )}
      <SpeakButton id={`apoio-${card.kind}`} text={`${card.title}. ${card.text}`} />
      <p className="note">{card.note}</p>
    </section>
  );
}
