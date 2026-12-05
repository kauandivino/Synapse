"use client";

/**
 * Modo disfarce (D22, inspirado no myPlan): com ele ligado, o endereço do AEGIS abre como um caderno
 * de receitas comum. A senha do cofre, digitada na busca e confirmada, abre o AEGIS. Senha errada
 * se comporta como uma busca sem resultado: nada indica que existe outra coisa ali.
 */

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { usePathname } from "next/navigation";
import { applyChrome, DISGUISE_TITLE, useDeviceFlag } from "@/lib/device";
import { unlockVault } from "@/lib/vault";
import { useEscapeToExit } from "@/lib/safety";
import { useVault } from "./VaultProvider";

const RECIPES = [
  {
    id: "bolo-cenoura",
    title: "Bolo de cenoura com cobertura",
    time: "50 min",
    ingredients: ["3 cenouras médias", "3 ovos", "1 xícara de óleo", "2 xícaras de açúcar", "2 xícaras de farinha de trigo", "1 colher de fermento"],
    steps: "Bata no liquidificador cenoura, ovos e óleo. Misture com açúcar e farinha, junte o fermento e asse por 40 minutos em forno médio.",
  },
  {
    id: "pao-queijo",
    title: "Pão de queijo de liquidificador",
    time: "35 min",
    ingredients: ["2 ovos", "1 xícara de leite", "1/2 xícara de óleo", "2 xícaras de polvilho doce", "1 xícara de queijo ralado", "sal a gosto"],
    steps: "Bata tudo, distribua em forminhas untadas e asse até dourar.",
  },
  {
    id: "arroz-forno",
    title: "Arroz de forno",
    time: "40 min",
    ingredients: ["3 xícaras de arroz cozido", "1 lata de milho", "200 g de presunto", "200 g de muçarela", "1 caixinha de creme de leite"],
    steps: "Misture o arroz com milho, presunto e creme de leite. Cubra com a muçarela e leve ao forno para gratinar.",
  },
  {
    id: "pamonha",
    title: "Pamonha de forno",
    time: "1 h",
    ingredients: ["6 espigas de milho", "1 xícara de leite", "1/2 xícara de açúcar", "2 colheres de manteiga", "pitada de sal"],
    steps: "Bata o milho com o leite, misture os outros ingredientes e asse em forma untada até firmar.",
  },
  {
    id: "frango-pequi",
    title: "Frango caipira com pequi",
    time: "1 h 20 min",
    ingredients: ["1 frango em pedaços", "6 pequis", "1 cebola", "3 dentes de alho", "açafrão", "cheiro-verde"],
    steps: "Doure o frango com alho e cebola, junte o pequi e o açafrão, cubra com água e cozinhe até ficar macio.",
  },
  {
    id: "doce-leite",
    title: "Doce de leite caseiro",
    time: "2 h",
    ingredients: ["2 litros de leite", "800 g de açúcar", "1 colher de café de bicarbonato"],
    steps: "Leve tudo ao fogo baixo mexendo sempre até engrossar e ficar cor de caramelo.",
  },
];

function fold(text: string): string {
  return text.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

function DisguiseScreen() {
  const { open } = useVault();
  const [query, setQuery] = useState("");
  const [submitted, setSubmitted] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [openRecipe, setOpenRecipe] = useState<string | null>(null);
  useEscapeToExit(() => setQuery(""));

  const shown = useMemo(() => {
    const q = fold((submitted ?? query).trim());
    if (!q) return RECIPES;
    return RECIPES.filter((r) => fold(`${r.title} ${r.ingredients.join(" ")}`).includes(q));
  }, [query, submitted]);

  const search = async () => {
    const text = query;
    setBusy(true);
    try {
      const session = await unlockVault(text);
      if (session) {
        setQuery("");
        open(session);
        return;
      }
      setSubmitted(text);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="dz-root">
      <header className="dz-head">
        <span className="dz-logo" aria-hidden="true">
          ✿
        </span>
        <div>
          <h1>Caderno de Receitas</h1>
          <p>Receitas de família, do jeito de casa.</p>
        </div>
      </header>
      <main className="dz-main">
        <form
          className="dz-search"
          role="search"
          onSubmit={(e) => {
            e.preventDefault();
            void search();
          }}
        >
          <input
            type="search"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSubmitted(null);
            }}
            placeholder="Buscar receita ou ingrediente"
            aria-label="Buscar receita ou ingrediente"
            autoComplete="off"
            autoCorrect="off"
            spellCheck={false}
          />
          <button type="submit" disabled={busy}>
            {busy ? "Buscando…" : "Buscar"}
          </button>
        </form>
        {shown.length === 0 && <p className="dz-empty">Nenhuma receita encontrada para “{submitted ?? query}”.</p>}
        <ul className="dz-list">
          {shown.map((r) => (
            <li key={r.id} className="dz-card">
              <button type="button" aria-expanded={openRecipe === r.id} onClick={() => setOpenRecipe(openRecipe === r.id ? null : r.id)}>
                <strong>{r.title}</strong>
                <span>{r.time}</span>
              </button>
              {openRecipe === r.id && (
                <div className="dz-body">
                  <ul>
                    {r.ingredients.map((i) => (
                      <li key={i}>{i}</li>
                    ))}
                  </ul>
                  <p>{r.steps}</p>
                </div>
              )}
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}

/** Mostra o disfarce enquanto ele estiver ligado e o cofre trancado. O console da banca nunca é disfarçado. */
export function DisguiseGate({ children }: { children: ReactNode }) {
  const disguised = useDeviceFlag("disguise");
  const { session } = useVault();
  const pathname = usePathname() ?? "/";
  const exempt = pathname.startsWith("/demo");
  const showDisguise = disguised && !session && !exempt;
  // Só mexe no <html> depois de ler a preferência real do aparelho: na hidratação o valor ainda é o do
  // servidor (sem disfarce) e tirar a classe "dz" nesse instante mostraria o AEGIS por um quadro.
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  useEffect(() => {
    if (!mounted) return;
    applyChrome(showDisguise);
    if (!showDisguise) return;
    // O Next pode reescrever o <title> depois: enquanto o disfarce estiver na tela, o título é o do caderno.
    const keep = new MutationObserver(() => {
      if (document.title !== DISGUISE_TITLE) document.title = DISGUISE_TITLE;
    });
    keep.observe(document.head, { subtree: true, childList: true, characterData: true });
    return () => keep.disconnect();
  }, [mounted, showDisguise]);
  if (showDisguise) return <DisguiseScreen />;
  return <>{children}</>;
}
