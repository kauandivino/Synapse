import type { HelpChannel } from "./contracts";

// Canais oficiais embutidos na interface: funcionam mesmo sem servidor, sem IA e sem internet
// (requisito T03 do pré-projeto: emergência independente do NLP).
export const STATIC_CHANNELS: HelpChannel[] = [
  {
    id: "svc_190",
    label: "Polícia Militar — 190",
    phone: "190",
    href: "tel:190",
    description: "Emergência: perigo agora",
    kind: "emergencia",
  },
  {
    id: "svc_180",
    label: "Ligue 180 — Central de Atendimento à Mulher",
    phone: "180",
    href: "tel:180",
    description: "Orientação e encaminhamento, gratuito, 24 horas",
    kind: "orientacao",
  },
  {
    id: "svc_192",
    label: "SAMU — 192",
    phone: "192",
    href: "tel:192",
    description: "Urgência médica",
    kind: "saude",
  },
];

export const STATIC_EMERGENCY_STEPS = [
  "Se puder sair com segurança, vá para um lugar com outras pessoas por perto.",
  "Ligue 190 (Polícia Militar) e diga onde você está.",
  "Não discuta e não tente enfrentar essa pessoa.",
  "Se estiver ferida, ligue 192 (SAMU).",
  "Quando estiver em segurança, o Ligue 180 orienta sobre medidas protetivas e apoio.",
];

export const CALL_LOG_WARNING = "A ligação pode aparecer no histórico do telefone.";

export const DEMO_BANNER = "Protótipo de pesquisa com dados fictícios — não usar em situação real. Em emergência, ligue 190.";

export function whatsappHref(number: string | null): string | null {
  if (!number) return null;
  const digits = number.replace(/\D/g, "");
  return digits.length >= 10 ? `https://wa.me/55${digits}` : null;
}

export function telHref(phone: string | null): string | null {
  if (!phone) return null;
  const digits = phone.replace(/[^\d]/g, "");
  return digits ? `tel:${digits}` : null;
}
