"use client";

/**
 * Serviços no mapa (D22). Brasil inteiro como base; unidades públicas só de Goiás por enquanto.
 *
 * Privacidade: o mapa-base é desenhado com as malhas do IBGE servidas pelo próprio AEGIS. Nenhum
 * pedido sai para terceiros, a menos que ela ligue “Mostrar ruas” (OpenFreeMap), com aviso. A cidade
 * escolhida e a localização (“Perto de mim”) ficam só na memória desta página.
 *
 * A lista é a forma principal (funciona com leitor de tela); o mapa complementa.
 */

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { GeoJSONSource, Map as MapLibreMap, StyleSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { toast } from "sonner";
import { telHref } from "@/lib/channels";
import { directionsHref, fold, GROUP_COLOR, GROUPS, km, loadGeo, type GeoData, type GeoGroup, type GeoKind, type GeoUnit, type Municipality } from "@/lib/geo";
import { Icon } from "@/components/shared/Icon";
import { ConfirmDialog, Sheet } from "@/components/shared/Overlays";

const BRAZIL: [[number, number], [number, number]] = [
  [-74.5, -34.2],
  [-33.5, 5.6],
];
const STREETS_STYLE = "https://tiles.openfreemap.org/styles/positron";

type Bounds = [[number, number], [number, number]];

function formatDate(iso: string): string {
  return iso.split("-").reverse().join("/");
}

function groupOf(kinds: Map<string, GeoKind>, u: GeoUnit): GeoGroup {
  return kinds.get(u.kind)?.group ?? "social";
}

function bboxOf(geometry: { type: string; coordinates: unknown }): Bounds | null {
  let minX = 180,
    minY = 90,
    maxX = -180,
    maxY = -90;
  const walk = (c: unknown): void => {
    if (Array.isArray(c) && typeof c[0] === "number") {
      const [x, y] = c as number[];
      minX = Math.min(minX, x);
      maxX = Math.max(maxX, x);
      minY = Math.min(minY, y);
      maxY = Math.max(maxY, y);
    } else if (Array.isArray(c)) c.forEach(walk);
  };
  walk(geometry.coordinates);
  return minX <= maxX ? [[minX, minY], [maxX, maxY]] : null;
}

// ---------------------------------------------------------------- mapa (MapLibre)

interface MuniFeature {
  type: "Feature";
  properties: { ibge: string; name: string };
  geometry: { type: string; coordinates: unknown };
}

function unitsGeoJSON(units: GeoUnit[], kinds: Map<string, GeoKind>) {
  return {
    type: "FeatureCollection" as const,
    features: units.map((u) => ({
      type: "Feature" as const,
      properties: { id: u.id, group: groupOf(kinds, u), precise: u.precise ? 1 : 0 },
      geometry: { type: "Point" as const, coordinates: [u.lon, u.lat] },
    })),
  };
}

function ourStyle(origin: string, units: ReturnType<typeof unitsGeoJSON>, munis: unknown): StyleSpecification {
  const colorByGroup: unknown[] = ["match", ["get", "group"]];
  for (const g of GROUPS) colorByGroup.push(g.id, g.color);
  colorByGroup.push("#6a3fb0");
  return {
    version: 8,
    glyphs: `${origin}/geo/fonts/{fontstack}/{range}.pbf`,
    sources: {
      uf: { type: "geojson", data: `${origin}/geo/br_uf.geojson` },
      munis: { type: "geojson", data: munis as never },
      units: { type: "geojson", data: units as never, cluster: true, clusterRadius: 38, clusterMaxZoom: 11 },
    },
    layers: [
      { id: "bg", type: "background", paint: { "background-color": "#eaf1f6" } },
      ...ourLayers(colorByGroup, true),
    ],
  } as StyleSpecification;
}

/** Camadas próprias (também por cima do mapa de ruas, quando ligado). */
function ourLayers(colorByGroup: unknown[], withFill: boolean) {
  return [
    ...(withFill
      ? [
          {
            id: "uf-fill",
            type: "fill",
            source: "uf",
            paint: { "fill-color": ["case", ["==", ["get", "code"], "52"], "#fbf8f3", "#efe8f4"], "fill-opacity": 1 },
          },
        ]
      : [{ id: "uf-fill", type: "fill", source: "uf", paint: { "fill-color": "#ffffff", "fill-opacity": 0.01 } }]),
    { id: "uf-line", type: "line", source: "uf", paint: { "line-color": "#b9a6cf", "line-width": 0.8 } },
    { id: "muni-line", type: "line", source: "munis", minzoom: 5.2, paint: { "line-color": "#d9cde6", "line-width": 0.5 } },
    {
      id: "muni-sel",
      type: "fill",
      source: "munis",
      filter: ["==", ["get", "ibge"], ""],
      paint: { "fill-color": "#b493e2", "fill-opacity": 0.28 },
    },
    { id: "muni-sel-line", type: "line", source: "munis", filter: ["==", ["get", "ibge"], ""], paint: { "line-color": "#6a3fb0", "line-width": 2 } },
    { id: "go-line", type: "line", source: "uf", filter: ["==", ["get", "code"], "52"], paint: { "line-color": "#6a3fb0", "line-width": 1.6 } },
    {
      id: "clusters",
      type: "circle",
      source: "units",
      filter: ["has", "point_count"],
      paint: {
        "circle-color": "#2b1645",
        "circle-opacity": 0.86,
        "circle-radius": ["step", ["get", "point_count"], 13, 10, 17, 40, 22, 120, 28],
        "circle-stroke-color": "#ffffff",
        "circle-stroke-width": 2,
      },
    },
    {
      id: "cluster-count",
      type: "symbol",
      source: "units",
      filter: ["has", "point_count"],
      layout: { "text-field": ["get", "point_count_abbreviated"], "text-font": ["Noto Sans Bold"], "text-size": 12, "text-allow-overlap": true },
      paint: { "text-color": "#ffffff" },
    },
    {
      id: "units-point",
      type: "circle",
      source: "units",
      filter: ["!", ["has", "point_count"]],
      paint: {
        "circle-color": colorByGroup,
        "circle-radius": ["interpolate", ["linear"], ["zoom"], 5, 5, 12, 9],
        "circle-opacity": ["case", ["==", ["get", "precise"], 1], 0.95, 0.55],
        "circle-stroke-color": "#ffffff",
        "circle-stroke-width": ["case", ["==", ["get", "precise"], 1], 2, 1],
      },
    },
  ];
}

function MapView({
  data,
  kinds,
  visible,
  city,
  focus,
  streets,
  onSelect,
  onOtherState,
}: {
  data: GeoData;
  kinds: Map<string, GeoKind>;
  visible: GeoUnit[];
  city: Municipality | null;
  focus: GeoUnit | null;
  streets: boolean;
  onSelect: (id: string) => void;
  onOtherState: (name: string) => void;
}) {
  const box = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const munisRef = useRef<{ type: "FeatureCollection"; features: MuniFeature[] } | null>(null);
  const [ready, setReady] = useState(false);
  const [failed, setFailed] = useState(false);
  const handlers = useRef({ onSelect, onOtherState });
  handlers.current = { onSelect, onOtherState };
  const unitsRef = useRef(unitsGeoJSON(visible, kinds));
  unitsRef.current = unitsGeoJSON(visible, kinds);

  useEffect(() => {
    let alive = true;
    let map: MapLibreMap | null = null;
    (async () => {
      try {
        const [lib, munis] = await Promise.all([
          import("maplibre-gl"),
          fetch("/geo/go_municipios.geojson", { credentials: "omit" }).then((r) => r.json()),
        ]);
        if (!alive || !box.current) return;
        munisRef.current = munis;
        lib.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
        map = new lib.Map({
          container: box.current,
          style: ourStyle(window.location.origin, unitsRef.current, munis),
          bounds: BRAZIL,
          fitBoundsOptions: { padding: 12 },
          attributionControl: { compact: true, customAttribution: "Malhas: IBGE · Unidades: fontes oficiais" },
          dragRotate: false,
          pitchWithRotate: false,
          cooperativeGestures: false,
          maxZoom: 16,
          minZoom: 2.5,
        });
        map.touchZoomRotate.disableRotation();
        map.addControl(new lib.NavigationControl({ showCompass: false }), "top-right");
        map.on("click", "units-point", (e) => {
          const id = e.features?.[0]?.properties?.id;
          if (id) handlers.current.onSelect(String(id));
        });
        map.on("click", "clusters", async (e) => {
          const feature = e.features?.[0];
          const source = map?.getSource("units") as GeoJSONSource | undefined;
          if (!feature || !source) return;
          const zoom = await source.getClusterExpansionZoom(feature.properties?.cluster_id);
          map?.easeTo({ center: (feature.geometry as unknown as { coordinates: [number, number] }).coordinates, zoom });
        });
        map.on("click", "uf-fill", (e) => {
          const hit = map?.queryRenderedFeatures(e.point, { layers: ["units-point", "clusters"] });
          if (hit?.length) return;
          const props = e.features?.[0]?.properties;
          if (props && props.code !== "52") handlers.current.onOtherState(String(props.name));
        });
        for (const layer of ["units-point", "clusters"]) {
          map.on("mouseenter", layer, () => map && (map.getCanvas().style.cursor = "pointer"));
          map.on("mouseleave", layer, () => map && (map.getCanvas().style.cursor = ""));
        }
        map.on("load", () => alive && setReady(true));
        map.on("error", (e) => console.warn("mapa:", e.error?.message));
        mapRef.current = map;
      } catch {
        if (alive) setFailed(true);
      }
    })();
    return () => {
      alive = false;
      map?.remove();
      mapRef.current = null;
    };
  }, []);

  // Unidades visíveis (filtros) → fonte do mapa.
  useEffect(() => {
    const source = mapRef.current?.getSource("units") as GeoJSONSource | undefined;
    source?.setData(unitsRef.current as never);
  }, [visible, ready]);

  // Cidade escolhida: destaca o município e aproxima.
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    const code = city?.ibge ?? "";
    for (const layer of ["muni-sel", "muni-sel-line"]) if (map.getLayer(layer)) map.setFilter(layer, ["==", ["get", "ibge"], code]);
    if (!city) return;
    const feature = munisRef.current?.features.find((f) => f.properties.ibge === city.ibge);
    const bounds = feature ? bboxOf(feature.geometry) : null;
    if (bounds) map.fitBounds(bounds, { padding: 40, maxZoom: 11.5, duration: 900 });
    else map.easeTo({ center: [city.lon, city.lat], zoom: 10 });
  }, [city, ready]);

  useEffect(() => {
    if (focus && mapRef.current) mapRef.current.easeTo({ center: [focus.lon, focus.lat], zoom: Math.max(mapRef.current.getZoom(), 13), duration: 700 });
  }, [focus]);

  // Mapa de ruas (opcional): troca a base e recoloca as camadas próprias por cima.
  const first = useRef(true);
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !ready) return;
    if (first.current) {
      first.current = false;
      if (!streets) return;
    }
    const colorByGroup: unknown[] = ["match", ["get", "group"]];
    for (const g of GROUPS) colorByGroup.push(g.id, g.color);
    colorByGroup.push("#6a3fb0");
    const base = ourStyle(window.location.origin, unitsRef.current, munisRef.current);
    if (streets) {
      map.setStyle(STREETS_STYLE, {
        transformStyle: (_prev, next) =>
          ({
            ...next!,
            sources: { ...next!.sources, ...base.sources },
            layers: [...next!.layers, ...(ourLayers(colorByGroup, false) as never[])],
          }) as StyleSpecification,
      });
    } else {
      map.setStyle(base);
    }
    map.once("styledata", () => {
      const code = city?.ibge ?? "";
      for (const layer of ["muni-sel", "muni-sel-line"]) if (map.getLayer(layer)) map.setFilter(layer, ["==", ["get", "ibge"], code]);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [streets, ready]);

  if (failed) return <div className="notice neutral small">Não foi possível desenhar o mapa neste aparelho. A lista ao lado tem todos os serviços.</div>;
  return (
    <div className="map-box">
      <div ref={box} className="map-canvas" role="region" aria-label="Mapa do Brasil com os serviços de Goiás. A lista tem as mesmas informações." />
      {!ready && <div className="map-loading small muted">Desenhando o mapa…</div>}
      <ul className="map-legend" aria-label="Legenda">
        {GROUPS.map((g) => (
          <li key={g.id}>
            <span style={{ background: g.color }} aria-hidden="true" /> {g.label}
          </li>
        ))}
        <li>
          <span className="hollow" aria-hidden="true" /> localização aproximada
        </li>
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------- lista e detalhes

function UnitCard({
  unit,
  kind,
  distance,
  onOpen,
  onFocus,
}: {
  unit: GeoUnit;
  kind: GeoKind | undefined;
  distance: number | null;
  onOpen: () => void;
  onFocus: () => void;
}) {
  const tel = telHref(unit.phone);
  return (
    <li className="unit-card" style={{ ["--g" as string]: kind ? GROUP_COLOR[kind.group] : "#6a3fb0" }}>
      <div className="unit-top">
        <span className="unit-kind">{kind?.short ?? unit.kind}</span>
        {unit.is_24h && <span className="unit-24">24 h</span>}
        {distance !== null && <span className="small muted">{distance < 1 ? "menos de 1 km" : `${Math.round(distance)} km em linha reta`}</span>}
      </div>
      <strong className="unit-name">{unit.name}</strong>
      <span className="small">
        {unit.address ? `${unit.address} · ` : ""}
        {unit.municipality}
        {!unit.precise && <em className="muted"> · local aproximado</em>}
      </span>
      <div className="row" style={{ gap: "0.35rem", flexWrap: "wrap" }}>
        <button type="button" className="btn secondary small-btn" onClick={onOpen}>
          Detalhes
        </button>
        {tel && (
          <a className="btn ghost small-btn" href={tel}>
            <Icon name="telefone" size={14} /> Ligar
          </a>
        )}
        <button type="button" className="btn ghost small-btn" onClick={onFocus}>
          Ver no mapa
        </button>
      </div>
    </li>
  );
}

function UnitDetail({ unit, kind }: { unit: GeoUnit; kind: GeoKind | undefined }) {
  const tel = telHref(unit.phone);
  const [confirmGo, setConfirmGo] = useState(false);
  return (
    <div className="stack tight unit-detail">
      {kind && (
        <div className="unit-what" style={{ ["--g" as string]: GROUP_COLOR[kind.group] }}>
          <strong>{kind.label}</strong>
          <p>{kind.what}</p>
          <p className="small muted">{kind.when}</p>
        </div>
      )}
      <dl className="unit-facts">
        <dt>Endereço</dt>
        <dd>
          {unit.address ?? (unit.note?.startsWith("Endereço não divulgado") ? "Não divulgado por segurança." : "Não publicado na fonte oficial.")}{" "}
          {unit.municipality} - GO
        </dd>
        <dt>Telefone</dt>
        <dd>{tel ? <a href={tel}>{unit.phone}</a> : "Não publicado ou com dados conflitantes nas fontes oficiais."}</dd>
        {unit.whatsapp && (
          <>
            <dt>WhatsApp</dt>
            <dd>{unit.whatsapp}</dd>
          </>
        )}
        <dt>Horário</dt>
        <dd>{unit.is_24h ? "24 horas" : unit.hours ?? "Não confirmado. Ligue antes, se puder."}</dd>
      </dl>
      {!unit.precise && <p className="small muted">O ponto no mapa marca o centro da cidade: a fonte oficial não trazia a localização exata.</p>}
      {unit.note && <p className="small muted">{unit.note}</p>}
      <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap" }}>
        {tel && (
          <a className="btn primary" href={tel}>
            Ligar
          </a>
        )}
        <button type="button" className="btn secondary" onClick={() => setConfirmGo(true)}>
          Como chegar
        </button>
      </div>
      <p className="small muted" style={{ margin: 0 }}>
        Fonte: {unit.source_name}, consultada em {formatDate(unit.consulted_at)} (
        <a href={unit.source_url} target="_blank" rel="noopener noreferrer">
          ver fonte
        </a>
        ). Funcionamento não garantido: se puder, ligue antes.
      </p>
      <ConfirmDialog
        open={confirmGo}
        onOpenChange={setConfirmGo}
        title="Abrir o caminho em outro aplicativo?"
        confirmLabel="Abrir mapa"
        onConfirm={() => window.open(directionsHref(unit), "_blank", "noopener,noreferrer")}
      >
        <p>
          O caminho abre no aplicativo de mapas (Google Maps), fora do AEGIS. Ele pode guardar o destino no histórico da sua conta. Se alguém olha seu
          celular, apague depois.
        </p>
      </ConfirmDialog>
    </div>
  );
}

function UrgentBanner() {
  return (
    <div className="urgent-banner" role="note">
      <Icon name="saude" size={22} />
      <div>
        <strong>Machucada?</strong> Ferimento grave, sangramento que não para, desmaio, falta de ar ou se apertaram seu pescoço:{" "}
        <a href="tel:192">ligue 192 (SAMU)</a> agora. Violência sexual: procure atendimento de saúde em até 72 horas, mesmo sem boletim de ocorrência.
      </div>
    </div>
  );
}

// ---------------------------------------------------------------- página

export function ServicesMap() {
  const [data, setData] = useState<GeoData | null>(null);
  const [failed, setFailed] = useState(false);
  const [query, setQuery] = useState("");
  const [city, setCity] = useState<Municipality | null>(null);
  const [groups, setGroups] = useState<Set<GeoGroup>>(() => new Set(GROUPS.map((g) => g.id)));
  const [selected, setSelected] = useState<GeoUnit | null>(null);
  const [focus, setFocus] = useState<GeoUnit | null>(null);
  const [streets, setStreets] = useState(false);
  const [askStreets, setAskStreets] = useState(false);
  const [locating, setLocating] = useState(false);
  const [otherState, setOtherState] = useState<string | null>(null);

  useEffect(() => {
    loadGeo()
      .then(setData)
      .catch(() => setFailed(true));
  }, []);

  const kinds = useMemo(() => new Map((data?.kinds ?? []).map((k) => [k.id, k])), [data]);
  const order = useMemo(() => new Map((data?.kinds ?? []).map((k, i) => [k.id, i])), [data]);
  const visible = useMemo(() => (data?.units ?? []).filter((u) => groups.has(groupOf(kinds, u))), [data, groups, kinds]);

  const pickCity = useCallback(
    (name: string) => {
      const m = data?.municipalities.find((x) => fold(x.name) === fold(name));
      if (m) {
        setCity(m);
        setQuery(m.name);
        setOtherState(null);
      }
    },
    [data],
  );

  const nearMe = () => {
    if (!navigator.geolocation || !data) return toast("Este aparelho não informou a localização.");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLocating(false);
        const here = { lat: pos.coords.latitude, lon: pos.coords.longitude };
        const best = [...data.municipalities].sort((a, b) => km(here, a) - km(here, b))[0];
        if (!best || km(here, best) > 60) {
          setOtherState("sua região");
          return;
        }
        setCity(best);
        setQuery(best.name);
      },
      () => {
        setLocating(false);
        toast("Sem acesso à localização. Escolha a cidade pelo nome.");
      },
      { enableHighAccuracy: false, timeout: 12_000, maximumAge: 300_000 },
    );
  };

  const inCity = useMemo(
    () => (city ? visible.filter((u) => u.ibge === city.ibge).sort((a, b) => (order.get(a.kind) ?? 0) - (order.get(b.kind) ?? 0)) : []),
    [city, visible, order],
  );
  const nearest = useMemo(() => {
    if (!city || !data) return [];
    const present = new Set(inCity.map((u) => u.kind));
    return data.kinds
      .filter((k) => groups.has(k.group) && !present.has(k.id))
      .map((k) => {
        const best = visible
          .filter((u) => u.kind === k.id)
          .map((u) => ({ u, d: km(city, u) }))
          .sort((a, b) => a.d - b.d)[0];
        return best ? { kind: k, ...best } : null;
      })
      .filter((x): x is { kind: GeoKind; u: GeoUnit; d: number } => x !== null);
  }, [city, data, inCity, groups, visible]);

  const counts = useMemo(() => {
    const out = new Map<string, number>();
    for (const u of data?.units ?? []) out.set(u.kind, (out.get(u.kind) ?? 0) + 1);
    return out;
  }, [data]);

  if (failed) return <div className="notice neutral">Não foi possível carregar o mapa agora. Ligue 180 para saber o que existe perto de você.</div>;
  if (!data) return <p className="muted">Carregando serviços…</p>;


  return (
    <div className="stack map-page">
      <header className="stack tight">
        <span className="kicker">Serviços perto de você</span>
        <h1 style={{ margin: 0 }}>Onde buscar ajuda em Goiás</h1>
        <p style={{ margin: 0 }}>
          Unidades públicas conferidas em fontes oficiais em {formatDate(data.consulted_at)}. {data.scope_note}
        </p>
      </header>

      <UrgentBanner />

      <div className="map-layout">
        <aside className="map-side stack">
          <div className="card stack tight">
            <label className="stack tight">
              <span className="label">Sua cidade em Goiás</span>
              <input
                list="go-municipios"
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  pickCity(e.target.value);
                }}
                placeholder="Digite o nome da cidade"
                autoComplete="off"
              />
              <datalist id="go-municipios">
                {data.municipalities.map((m) => (
                  <option key={m.ibge} value={m.name} />
                ))}
              </datalist>
            </label>
            <div className="row" style={{ gap: "0.4rem", flexWrap: "wrap" }}>
              <button type="button" className="btn secondary small-btn" onClick={nearMe} disabled={locating}>
                {locating ? "Localizando…" : "Perto de mim"}
              </button>
              {city && (
                <button
                  type="button"
                  className="btn ghost small-btn"
                  onClick={() => {
                    setCity(null);
                    setQuery("");
                  }}
                >
                  Limpar cidade
                </button>
              )}
            </div>
            <span className="small muted">A localização e a cidade ficam só neste aparelho e somem ao sair.</span>
          </div>

          <div className="filter-chips" role="group" aria-label="Tipos de serviço">
            {GROUPS.map((g) => {
              const on = groups.has(g.id);
              return (
                <button
                  key={g.id}
                  type="button"
                  className={`chip-toggle ${on ? "on" : ""}`}
                  aria-pressed={on}
                  style={{ ["--g" as string]: g.color }}
                  onClick={() =>
                    setGroups((cur) => {
                      const next = new Set(cur);
                      if (next.has(g.id)) next.delete(g.id);
                      else next.add(g.id);
                      return next.size ? next : cur;
                    })
                  }
                >
                  <span className="dot" aria-hidden="true" /> {g.label}
                </button>
              );
            })}
          </div>

          {otherState && (
            <div className="notice neutral small" role="status">
              Ainda não mapeamos serviços em {otherState}. O Ligue 180 informa o que existe perto de você, 24 horas.
            </div>
          )}

          {!city ? (
            <div className="card stack tight">
              <strong>Em Goiás, hoje no mapa:</strong>
              <ul className="kind-counts">
                {data.kinds.map((k) => (
                  <li key={k.id} style={{ ["--g" as string]: GROUP_COLOR[k.group] }}>
                    <span className="n">{counts.get(k.id) ?? 0}</span> {k.label}
                  </li>
                ))}
              </ul>
              <span className="small muted">Escolha sua cidade para ver o que existe nela e o mais perto.</span>
            </div>
          ) : (
            <div className="stack tight" aria-live="polite">
              <h2 style={{ margin: 0 }}>Em {city.name}</h2>
              {inCity.length ? (
                <ul className="unit-list">
                  {inCity.map((u) => (
                    <UnitCard key={u.id} unit={u} kind={kinds.get(u.kind)} distance={null} onOpen={() => setSelected(u)} onFocus={() => setFocus(u)} />
                  ))}
                </ul>
              ) : (
                <p className="small muted">Nenhuma unidade destes tipos foi encontrada nas fontes oficiais para esta cidade.</p>
              )}
              {nearest.length > 0 && (
                <>
                  <h3 style={{ margin: "0.6rem 0 0" }}>Mais perto, em outras cidades</h3>
                  <ul className="unit-list">
                    {nearest.map(({ kind, u, d }) => (
                      <UnitCard key={u.id} unit={u} kind={kind} distance={d} onOpen={() => setSelected(u)} onFocus={() => setFocus(u)} />
                    ))}
                  </ul>
                  {nearest.some((n) => n.kind.id === "deam") && (
                    <p className="small muted" style={{ margin: 0 }}>
                      {kinds.get("deam")?.when}
                    </p>
                  )}
                </>
              )}
            </div>
          )}

          {Object.entries(data.facts ?? {}).map(([id, fact]) => (
            <div key={id} className="card stack tight fact-card">
              <strong>{fact.title}</strong>
              <p className="small" style={{ margin: 0 }}>
                {fact.answer}
              </p>
              <a className="small muted" href={fact.source_url} target="_blank" rel="noopener noreferrer">
                Ver fonte oficial
              </a>
            </div>
          ))}
        </aside>

        <section className="map-main stack tight">
          <MapView
            data={data}
            kinds={kinds}
            visible={visible}
            city={city}
            focus={focus}
            streets={streets}
            onSelect={(id) => setSelected(data.units.find((u) => u.id === id) ?? null)}
            onOtherState={(name) => setOtherState(name)}
          />
          <label className="check-row small">
            <input type="checkbox" checked={streets} onChange={(e) => (e.target.checked ? setAskStreets(true) : setStreets(false))} />
            <span>Mostrar ruas (carrega o mapa de um serviço externo)</span>
          </label>
        </section>
      </div>

      <Sheet open={selected !== null} onOpenChange={(o) => !o && setSelected(null)} title={selected?.name ?? ""}>
        {selected && <UnitDetail unit={selected} kind={kinds.get(selected.kind)} />}
      </Sheet>
      <ConfirmDialog
        open={askStreets}
        onOpenChange={setAskStreets}
        title="Mostrar ruas?"
        confirmLabel="Mostrar ruas"
        onConfirm={() => setStreets(true)}
      >
        <p>
          As ruas vêm do OpenFreeMap, um serviço externo e gratuito. Ele recebe o pedido das partes do mapa que você olha, como qualquer site de mapas.
          Sem ruas, nada sai deste aparelho.
        </p>
      </ConfirmDialog>
    </div>
  );
}
