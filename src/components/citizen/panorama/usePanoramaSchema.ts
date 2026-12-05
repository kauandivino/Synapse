"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { PanoramaSchema } from "@/lib/contracts";

// Cache só em memória desta página (nada em localStorage, cookies ou cache do navegador).
let cached: PanoramaSchema | null = null;

/** Perguntas do aprofundamento: estáticas, buscadas uma vez quando ela abre a análise completa. */
export function usePanoramaSchema() {
  const [schema, setSchema] = useState<PanoramaSchema | null>(cached);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    if (cached) return;
    let alive = true;
    api
      .panoramaSchema()
      .then((data) => {
        cached = data;
        if (alive) setSchema(data);
      })
      .catch(() => {
        if (alive) setFailed(true);
      });
    return () => {
      alive = false;
    };
  }, []);
  return { schema, failed };
}
