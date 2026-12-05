"use client";

import { useState } from "react";
import { quickExit, useEscapeToExit } from "@/lib/safety";
import { DemoBanner, HelpBar, TopBar } from "@/components/citizen/Chrome";
import { EmergencyScreen } from "@/components/citizen/Views";
import { CofreApp } from "@/components/vault/Cofre";
import { useVault } from "@/components/vault/VaultProvider";

/** Meu cofre (D22): opcional, cifrado, só neste aparelho. A saída rápida também tranca o cofre. */
export default function CofrePage() {
  const [emergency, setEmergency] = useState(false);
  const { lock } = useVault();
  useEscapeToExit(lock);
  return (
    <>
      <DemoBanner />
      <TopBar onExit={() => quickExit(lock)} onEmergency={() => setEmergency(true)} />
      <main className="shell stack">
        {emergency ? <EmergencyScreen onResume={() => setEmergency(false)} resumeLabel="Voltar ao cofre" /> : <CofreApp />}
      </main>
      <HelpBar />
    </>
  );
}
