"use client";

import { useCallback, useEffect, useState } from "react";
import { findCase, nextInput, type DemoCase } from "@/lib/demoCases";
import { api, ApiError } from "@/lib/api";
import type { HelpChannel, ProgressInfo, TurnInput, TurnResponse } from "@/lib/contracts";
import { STATIC_CHANNELS } from "@/lib/channels";
import { useA11y } from "@/lib/a11y";
import { quickExit, useEscapeToExit, useInactivityTimeout } from "@/lib/safety";
import { DemoBanner, HelpBar, TopBar } from "./Chrome";
import { ResultScreen } from "./ResultScreen";
import {
  ConfirmScreen,
  DeviceUnsafeScreen,
  EmergencyScreen,
  HomeScreen,
  MessageScreen,
  QuestionScreen,
  SafetyCheckScreen,
} from "./Views";

/**
 * Jornada da mulher. O estado da sessão (token cifrado) vive apenas na memória
 * desta página: nada é gravado no navegador (sem localStorage, cookies ou cache).
 */
export function CitizenApp() {
  const [response, setResponse] = useState<TurnResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [localEmergency, setLocalEmergency] = useState(false);
  const [timedOut, setTimedOut] = useState(false);
  const [help, setHelp] = useState<HelpChannel[]>(STATIC_CHANNELS);
  // A tela de confirmação não traz progresso: mantém a última etapa conhecida.
  const [lastProgress, setLastProgress] = useState<ProgressInfo | null>(null);
  const { stop: stopSpeech } = useA11y();
  // Caso pronto para a banca (/?caso=alto): a jornada responde sozinha, pelo motor real, com respostas fictícias.
  const [demoCase, setDemoCase] = useState<DemoCase | null>(null);

  const clear = useCallback(() => {
    stopSpeech();
    setResponse(null);
    setDemoCase(null);
    setError(null);
    setLocalEmergency(false);
    setLastProgress(null);
    setHelp(STATIC_CHANNELS);
  }, [stopSpeech]);

  useEscapeToExit(clear);
  useInactivityTimeout(
    () => {
      clear();
      setTimedOut(true);
    },
    response !== null,
  );

  const apply = (next: TurnResponse) => {
    stopSpeech();
    setResponse(next);
    if (next.help?.length) setHelp(next.help);
    const view = next.view;
    if (view.kind === "question") setLastProgress(view.progress);
    if (view.kind === "result" && view.progress) setLastProgress(view.progress);
    setError(null);
  };

  const describe = (err: unknown) =>
    err instanceof ApiError && err.status === 429
      ? "Muitas tentativas em pouco tempo. Aguarde um instante e tente de novo."
      : "Não foi possível conectar agora. Os canais de ajuda continuam disponíveis no rodapé.";

  const start = async () => {
    setBusy(true);
    setTimedOut(false);
    try {
      apply(await api.start());
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusy(false);
    }
  };

  const send = async (input: TurnInput, options?: { keepScroll?: boolean }) => {
    if (!response?.state_token || busy) return;
    setBusy(true);
    try {
      apply(await api.turn(response.state_token, input));
      // Na análise completa, aprofundar ou corrigir mantém a posição: o painel mostra o que mudou ali mesmo.
      if (!options?.keepScroll) window.scrollTo({ top: 0 });
    } catch (err) {
      setError(describe(err));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    const found = findCase(new URLSearchParams(window.location.search).get("caso"));
    if (!found) return;
    window.history.replaceState(null, "", "/"); // o endereço não fica com o caso
    setDemoCase(found);
    void start();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!demoCase || !response || busy) return;
    const input = nextInput(response, demoCase);
    if (!input) return;
    const t = window.setTimeout(() => void send(input), 280);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [demoCase, response, busy]);

  const view = response?.view;

  let content: React.ReactNode;
  if (localEmergency) {
    content = <EmergencyScreen onResume={() => setLocalEmergency(false)} resumeLabel="Voltar" />;
  } else if (timedOut && !response) {
    content = (
      <MessageScreen
        title="Sessão encerrada"
        text="Por segurança, a conversa foi apagada depois de um tempo sem atividade."
        action="Começar de novo"
        onAction={() => {
          setTimedOut(false);
          void start();
        }}
      />
    );
  } else if (!view) {
    content = <HomeScreen onStart={start} onEmergency={() => setLocalEmergency(true)} busy={busy} />;
  } else {
    switch (view.kind) {
      case "safety_check":
        content = <SafetyCheckScreen view={view} send={send} busy={busy} />;
        break;
      case "device_unsafe":
        content = <DeviceUnsafeScreen view={view} send={send} busy={busy} onExit={() => quickExit(clear)} />;
        break;
      case "question":
        content = <QuestionScreen view={view} help={help} send={send} busy={busy} />;
        break;
      case "confirm":
        content = <ConfirmScreen view={view} help={help} progress={lastProgress} send={send} busy={busy} />;
        break;
      case "result":
        content = <ResultScreen view={view} help={help} send={send} busy={busy} />;
        break;
      case "emergency":
        content = <EmergencyScreen view={view} onResume={() => send({ type: "resume" })} />;
        break;
      case "expired":
      case "fallback":
        content = (
          <MessageScreen
            title={view.title}
            text={view.text}
            action="Começar de novo"
            onAction={() => {
              clear();
              void start();
            }}
          />
        );
        break;
    }
  }

  return (
    <>
      <DemoBanner />
      <TopBar onExit={() => quickExit(clear)} onEmergency={() => setLocalEmergency(true)} />
      <main className="shell" aria-busy={busy}>
        <div className="sr-only" aria-live="polite">
          {busy ? "Carregando…" : ""}
        </div>
        {demoCase && (
          <div className="notice alert small" role="note" style={{ marginBottom: "1rem" }}>
            <strong>Demonstração para a banca: “{demoCase.title}”.</strong> {demoCase.hint}. Respostas fictícias, preenchidas
            automaticamente pelo motor real{view?.kind === "result" ? "." : "… aguarde o resultado."}
          </div>
        )}
        {error && (
          <div className="notice alert" role="alert" style={{ marginBottom: "1rem" }}>
            {error}
          </div>
        )}
        {content}
      </main>
      <HelpBar channels={help} />
    </>
  );
}
