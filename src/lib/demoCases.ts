/**
 * Casos prontos para a banca (fechamento do escopo). Abrir `/?caso=<id>` (critico, moderado, ex_filhos) faz a jornada responder sozinha,
 * pelo motor real, com respostas fictícias, até o resultado. Nada é guardado; a faixa avisa que é demonstração.
 */

import type { OptionView, TurnInput, TurnResponse } from "./contracts";

export interface DemoCase {
  id: string;
  title: string;
  hint: string;
  /** Vínculo escolhido na pergunta "quem é essa pessoa". */
  bond: RegExp;
  /** Perguntas e itens com estes temas recebem "sim". */
  yes: RegExp;
}

export const DEMO_CASES: DemoCase[] = [
  {
    id: "critico",
    title: "Risco crítico",
    hint: "Companheiro atual, ameaça de morte, esganadura, ciúme e controle",
    bond: /namorad|marido|companheir/i,
    yes: /amea|morte|matar|arma|pesco|estrangul|esgan|ciúme|controla|soco|empurr|agress|físic|álcool|bebid|persegu|separa/i,
  },
  {
    id: "moderado",
    title: "Violência psicológica",
    hint: "Companheiro atual, humilhação, controle do celular e do dinheiro",
    bond: /namorad|marido|companheir/i,
    yes: /humilh|xing|celular|dinheiro/i,
  },
  {
    id: "ex_filhos",
    title: "Ex-parceiro com filhos",
    hint: "Ex-companheiro, perseguição por mensagens, filhos no meio",
    bond: /^ex|ex-/i,
    yes: /filh|crian|persegu|mensag|separa/i,
  },
];

export function findCase(id: string | null): DemoCase | null {
  return DEMO_CASES.find((c) => c.id === id) ?? null;
}

const NOW_DANGER = /perigo agora|neste momento|agora mesmo|está aí|ao seu lado/i;

function pick(options: OptionView[], re: RegExp): OptionView | undefined {
  return options.find((o) => re.test(o.label));
}

/** Próxima resposta automática para a tela atual, ou null quando a jornada chegou ao fim. */
export function nextInput(response: TurnResponse, demo: DemoCase): TurnInput | null {
  const view = response.view;
  switch (view.kind) {
    case "safety_check":
      return { type: "safety_answer", answer: "sim" };
    case "device_unsafe":
      return { type: "continue_anyway" };
    case "confirm":
      return { type: "confirm", decisions: view.candidates.filter((c) => c.confirmable).map((c) => ({ candidate_id: c.candidate_id, accept: true })) };
    case "question": {
      if (view.mode === "multi") {
        const selected = view.items.filter((i) => demo.yes.test(i.label)).map((i) => i.id);
        return { type: "block_answer", block_id: view.question_id, choice: selected.length ? "selecionados" : "nenhuma", selected };
      }
      const bond = pick(view.options, demo.bond);
      if (/quem é essa pessoa/i.test(view.text) && bond) return { type: "answer", question_id: view.question_id, option_id: bond.id };
      const yes = pick(view.options, /^sim/i);
      const no = pick(view.options, /^não$|^nao$|^não\b/i);
      const wantsYes = !NOW_DANGER.test(view.text) && demo.yes.test(view.text);
      const chosen = (wantsYes ? yes : no) ?? no ?? view.options[0];
      return chosen ? { type: "answer", question_id: view.question_id, option_id: chosen.id } : { type: "skip", question_id: view.question_id };
    }
    default:
      return null;
  }
}
