"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { HelpChannel, ServiceView } from "@/lib/contracts";
import { CALL_LOG_WARNING, STATIC_CHANNELS, whatsappHref } from "@/lib/channels";
import { quickExit, useEscapeToExit } from "@/lib/safety";
import { DemoBanner, HelpBar, TopBar } from "@/components/citizen/Chrome";
import { EmergencyScreen } from "@/components/citizen/Views";
import { ServiceCard } from "@/components/shared/ServiceCard";

interface HelpPayload {
  channels: HelpChannel[];
  services: ServiceView[];
}

const STATIC_IDS = new Set(STATIC_CHANNELS.map((c) => c.id));

/**
 * Canais e serviços verificados. Os canais nacionais básicos (190, 180, 192) aparecem mesmo sem servidor;
 * os demais (CVV 188, Ligue 180 em Libras, serviços locais) vêm do catálogo verificado da API.
 */
export default function HelpPage() {
  const [data, setData] = useState<HelpPayload | null>(null);
  const [offline, setOffline] = useState(false);
  const [emergency, setEmergency] = useState(false);
  useEscapeToExit(() => setData(null));

  useEffect(() => {
    api
      .get<HelpPayload>("/api/help")
      .then(setData)
      .catch(() => setOffline(true));
  }, []);

  const services = data?.services ?? [];
  const national = services.filter((s) => s.scope === "nacional" && !STATIC_IDS.has(s.service_id));
  const local = services.filter((s) => s.scope !== "nacional");
  const whatsapp180 = services.find((s) => s.service_id === "svc_180")?.whatsapp ?? null;
  const whatsapp180Href = whatsappHref(whatsapp180);

  return (
    <>
      <DemoBanner />
      <TopBar onExit={() => quickExit()} onEmergency={() => setEmergency(true)} />
      <main className="shell stack">
        {emergency ? (
          <EmergencyScreen onResume={() => setEmergency(false)} resumeLabel="Voltar aos canais de ajuda" />
        ) : (
          <div className="stack screen">
            <h1 style={{ margin: 0 }}>Encontrar ajuda</h1>
            <section className="card stack" aria-labelledby="nacionais">
              <h2 id="nacionais" style={{ margin: 0 }}>
                Em qualquer lugar do Brasil
              </h2>
              <div className="channel-list">
                {STATIC_CHANNELS.map((channel) => (
                  <a key={channel.id} className={`channel-link ${channel.kind}`} href={channel.href}>
                    <span className="num" aria-hidden="true">
                      {channel.phone}
                    </span>
                    <span className="txt">
                      <strong>{channel.label}</strong>
                      <span>{channel.description}</span>
                    </span>
                  </a>
                ))}
                {whatsapp180Href && (
                  <a className="channel-link" href={whatsapp180Href} target="_blank" rel="noopener noreferrer">
                    <span className="num" aria-hidden="true">
                      180
                    </span>
                    <span className="txt">
                      <strong>Ligue 180 pelo WhatsApp</strong>
                      <span>{whatsapp180} · mensagens de texto</span>
                    </span>
                  </a>
                )}
              </div>
              <p className="small muted" style={{ margin: 0 }}>
                {CALL_LOG_WARNING}
              </p>
              {national.length > 0 && (
                <div className="stack tight">
                  <h3 style={{ margin: "0.4rem 0 0" }}>Apoio e acessibilidade</h3>
                  {national.map((service) => (
                    <ServiceCard key={service.service_id} service={service} />
                  ))}
                </div>
              )}
            </section>

            <section className="stack tight" aria-labelledby="locais">
              <h2 id="locais" style={{ margin: 0 }}>
                Serviços em Goiânia
              </h2>
              {offline && <div className="notice">Sem conexão com o catálogo agora. Use os canais nacionais acima.</div>}
              {!offline && data === null && <p className="muted">Carregando serviços verificados…</p>}
              {local.map((service) => (
                <ServiceCard key={service.service_id} service={service} />
              ))}
              <p className="small muted" style={{ margin: 0 }}>
                Somente serviços conferidos em fontes oficiais aparecem aqui. Endereços de abrigos são sigilosos e o acesso é feito pela rede de
                atendimento (Ligue 180).
              </p>
            </section>
          </div>
        )}
      </main>
      <HelpBar />
    </>
  );
}
