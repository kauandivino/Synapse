/** Tipos e utilidades do mapa de serviços (D22). Os dados são públicos e estáticos (public/geo). */

export type GeoGroup = "seguranca" | "justica" | "social" | "saude";

export interface GeoKind {
  id: string;
  label: string;
  short: string;
  group: GeoGroup;
  urgent: boolean;
  what: string;
  when: string;
}

export interface GeoUnit {
  id: string;
  kind: string;
  name: string;
  municipality: string;
  ibge: string;
  address: string | null;
  phone: string | null;
  whatsapp: string | null;
  hours: string | null;
  is_24h: boolean | null;
  lat: number;
  lon: number;
  precise: boolean;
  source_url: string;
  source_name: string;
  consulted_at: string;
  note: string | null;
}

export interface Municipality {
  ibge: string;
  name: string;
  lat: number;
  lon: number;
}

export interface GeoData {
  geo_version: string;
  uf: string;
  consulted_at: string;
  scope_note: string;
  kinds: GeoKind[];
  municipalities: Municipality[];
  units: GeoUnit[];
  facts: Record<string, { title: string; answer: string; source_url: string }>;
}

export const GROUPS: { id: GeoGroup; label: string; color: string; icon: string }[] = [
  { id: "seguranca", label: "Delegacia e perícia", color: "#c42846", icon: "protecao" },
  { id: "justica", label: "Justiça e Defensoria", color: "#4b5fd0", icon: "justica" },
  { id: "social", label: "Acolhimento e assistência", color: "#9d4fc4", icon: "maos" },
  { id: "saude", label: "Saúde e urgência", color: "#0f8a6a", icon: "saude" },
];

export const GROUP_COLOR: Record<GeoGroup, string> = Object.fromEntries(GROUPS.map((g) => [g.id, g.color])) as Record<GeoGroup, string>;

let cached: Promise<GeoData> | null = null;

export function loadGeo(): Promise<GeoData> {
  cached ??= fetch("/geo/go_unidades.json", { credentials: "omit", referrerPolicy: "no-referrer" }).then((r) => {
    if (!r.ok) throw new Error(`geo_${r.status}`);
    return r.json() as Promise<GeoData>;
  });
  cached.catch(() => (cached = null));
  return cached;
}

/** Distância em linha reta (km). O caminho real costuma ser maior: o texto sempre diz “em linha reta”. */
export function km(a: { lat: number; lon: number }, b: { lat: number; lon: number }): number {
  const rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad;
  const dLon = (b.lon - a.lon) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * 6371 * Math.asin(Math.sqrt(h));
}

export function fold(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
}

/** Link “Como chegar”: abre o aplicativo de mapas do aparelho (fora do AEGIS). */
export function directionsHref(u: GeoUnit): string {
  const q = u.precise ? `${u.lat},${u.lon}` : `${u.name}, ${u.address ?? ""}, ${u.municipality} - GO`;
  return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(q)}`;
}
