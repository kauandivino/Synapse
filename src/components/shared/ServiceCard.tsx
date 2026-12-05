import type { ServiceView } from "@/lib/contracts";
import { telHref, whatsappHref } from "@/lib/channels";

type Tone = "ok" | "warn" | "unknown";

const MODE_LABEL: Record<string, string> = {
  presencial: "Presencial",
  telefone: "Telefone",
  whatsapp: "WhatsApp",
  online: "On-line",
};

/** Situação de funcionamento: usa o cálculo do servidor (aberto agora / abre às…) quando existe. */
export function openingStatus(service: ServiceView): { text: string; tone: Tone; showHours: boolean } {
  if (service.opening_note) {
    const tone: Tone = service.open_now === true ? "ok" : service.open_now === false ? "warn" : "unknown";
    return { text: service.opening_note, tone, showHours: !service.is_24h && Boolean(service.hours) };
  }
  if (service.is_24h) return { text: "Atende 24 horas", tone: "ok", showHours: false };
  if (service.hours) return { text: `Horário: ${service.hours}`, tone: "unknown", showHours: false };
  return { text: "Horário não confirmado", tone: "unknown", showHours: false };
}

function formatDate(iso: string): string {
  return iso.split("-").reverse().join("/");
}

export function ServiceCard({ service }: { service: ServiceView }) {
  const tel = telHref(service.phone);
  const whatsapp = whatsappHref(service.whatsapp);
  const status = openingStatus(service);
  const online = service.channels.includes("online") && service.website;
  const modes = service.channels.map((c) => MODE_LABEL[c] ?? c).join(" · ");
  return (
    <div className="service">
      <div className="name">{service.name}</div>
      <div className="row" style={{ gap: "0.25rem 0.9rem" }}>
        <span className={`status ${status.tone}`}>{status.text}</span>
        {modes && <span className="small muted">{modes}</span>}
      </div>
      {status.showHours && <div className="small muted">Horário: {service.hours}</div>}
      {service.channels.includes("presencial") && service.address && <div className="small">{service.address}</div>}
      {(tel || whatsapp || online) && (
        <div className="row" style={{ gap: "0.45rem" }}>
          {tel && (
            <a className="btn secondary" href={tel}>
              Ligar {service.phone}
            </a>
          )}
          {whatsapp && (
            <a className="btn secondary" href={whatsapp} target="_blank" rel="noopener noreferrer">
              WhatsApp
            </a>
          )}
          {online && (
            <a className="btn secondary" href={service.website!} target="_blank" rel="noopener noreferrer">
              Atendimento on-line
            </a>
          )}
        </div>
      )}
      {service.verified_at && (
        <div className="small muted">
          Contato conferido em fonte oficial em {formatDate(service.verified_at)}
          {service.source_url ? (
            <>
              {" "}
              (
              <a href={service.source_url} target="_blank" rel="noopener noreferrer">
                ver fonte
              </a>
              )
            </>
          ) : null}
          . A disponibilidade não é garantida.
        </div>
      )}
    </div>
  );
}
