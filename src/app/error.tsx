"use client"; // limites de erro precisam ser Client Components

import { SafeFallback } from "@/components/shared/SafeFallback";

// Nesta versão do Next, a prop de recuperação é `retry` (ver node_modules/next/dist/docs/.../error.md).
export default function Error({ retry }: { error: unknown; retry: () => void }) {
  return <SafeFallback title="Algo não funcionou" text="Esta tela não abriu como deveria. Os canais de ajuda continuam disponíveis." onRetry={() => retry()} />;
}
