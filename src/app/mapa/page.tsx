"use client";

import { useState } from "react";
import { quickExit, useEscapeToExit } from "@/lib/safety";
import { DemoBanner, HelpBar, TopBar } from "@/components/citizen/Chrome";
import { EmergencyScreen } from "@/components/citizen/Views";
import { ServicesMap } from "@/components/mapa/ServicesMap";

/** Serviços no mapa (D22): Brasil inteiro, unidades de Goiás. Sem sessão, nada é enviado. */
export default function MapaPage() {
  const [emergency, setEmergency] = useState(false);
  useEscapeToExit(() => undefined);
  return (
    <>
      <DemoBanner />
      <TopBar onExit={() => quickExit()} onEmergency={() => setEmergency(true)} />
      <main className="shell wide stack">
        {emergency ? <EmergencyScreen onResume={() => setEmergency(false)} resumeLabel="Voltar ao mapa" /> : <ServicesMap />}
      </main>
      <HelpBar />
    </>
  );
}
