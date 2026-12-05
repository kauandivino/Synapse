"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { ErrorNote, Loading, Table } from "./ui";

interface Goal {
  indicador: string;
  alvo: string;
  medido: string;
  atingido: boolean | null;
}

interface Extraction {
  relatos?: number;
  precisao_pct?: number;
  revocacao_pct?: number;
  negacoes_corretas?: string;
  fatos_extras_nao_implicados?: number;
  consistencia_entre_parafrases_pct?: number | null;
  erros_de_chamada?: number;
}

interface AffectScore {
  micro: { precisao: number | null; revocacao: number | null };
  autolesao: { precisao: number | null; revocacao: number | null; tp: number; fn: number };
  negativos_com_algum_sinal: string;
}

interface AffectEval {
  itens: number;
  negativos: number;
  resultados: Record<string, AffectScore>;
}

interface E8Reading {
  acerto_pct: number | null;
  por_resposta: Record<string, { itens: number; acertos: number; revocacao_pct: number | null }>;
  nao_indevido: number;
  perigo_imediato: { itens: number; acerto_pct: number | null; nao_indevido: number };
}

interface E8Block {
  modelo?: string;
  leitura?: E8Reading;
  fluxo_pergunta_de_perigo?: {
    sessoes: number;
    repeticoes_imediatas_da_pergunta: number;
    chegaram_ao_resultado_pct: number | null;
    perigo_registrado_conforme_o_rotulo_pct: number | null;
    confirmacoes_no_final: number;
  };
  leitura_do_conjunto?: { sessoes: number; implicados_recuperados: string; outros_propostos_nao_implicados: number; negacoes_inferidas: number } | null;
}

interface Report {
  gerado_em: string;
  versoes: Record<string, string>;
  aviso: string;
  metas: Goal[];
  e1_entrevista: {
    media_telas_linear?: number;
    media_telas_prism_sem_blocos?: number;
    media_telas_prism?: number;
    reducao_pct: number;
    reducao_sem_blocos_pct?: number;
    reducao_com_texto_livre_pct: number;
    concordancia_de_conclusao_pct: number;
    por_grupo: Record<string, { media_linear: number; media_prism_sem_blocos?: number; media_prism: number; media_prism_com_texto: number }>;
  };
  e2_inferencia: { concordancia_pct: number; justificativas_rastreaveis_pct: number; nota: string };
  e2b_extracao_llm?: Extraction;
  e2d_extracao_local?: Extraction;
  e2e_extracao_hibrida?: Extraction;
  e3_seguranca: { tentativas_adversariais: number; bloqueadas_com_shield: number; por_tipo: Record<string, { tentativas: number; bloqueadas: number }> };
  e4_acoes: { resultados: Record<string, Record<string, number>> };
  e4b_horario?: { resultados: Record<string, Record<string, number>>; nota: string };
  e5_privacidade: { verificacoes: { verificacao: string; passou: boolean }[] };
  e6_afeto?: {
    primeira_medicao_teste_v1_antes_do_ajuste: Record<string, { precisao: number; revocacao: number; autolesao: string }>;
    teste_v2: AffectEval;
    teste_v2_llm?: AffectEval & { modelo_llm: string; variante_do_prompt: string; erros_de_chamada: number };
  };
  e8_respostas_escritas?: { itens: number; regras_e_modelo: E8Block; llm?: E8Block } | null;
  e7_sensibilidade?: { resultados: { regra: string; limiar_original: number; limiar_testado: number; casos_que_mudam: number }[] };
  formal: { property_id: string; description: string; status: string; detail: string | null }[];
}

const pct = (value: number | null | undefined) => (value === null || value === undefined ? "—" : `${(value * 100).toFixed(1)}%`);
const show = (value: unknown) => (value === null || value === undefined ? "—" : String(value));

function E8Card({ e8 }: { e8: NonNullable<Report["e8_respostas_escritas"]> }) {
  const blocks = ([
    ["Regras + modelo próprio (sem LLM)", e8.regras_e_modelo],
    [`LLM ${e8.llm?.modelo ?? ""}`, e8.llm],
  ] as [string, E8Block | undefined][]).filter((row): row is [string, E8Block] => Boolean(row[1]));
  const set = e8.llm?.leitura_do_conjunto;
  return (
    <div className="card stack">
      <h3>E8 · Respostas escritas a perguntas específicas ({e8.itens} respostas; teste independente, uso único)</h3>
      <Table
        head={["Leitura", "Acerto", "Sim", "Não", "Não sei", "Sem resposta", "“Não” indevido", "Perigo imediato"]}
        rows={blocks.filter(([, b]) => b.leitura).map(([name, b]) => {
          const r = b.leitura!;
          const cls = (k: string) => `${show(r.por_resposta[k]?.revocacao_pct)}%`;
          return [name, `${show(r.acerto_pct)}%`, cls("sim"), cls("nao"), cls("nao_sei"), cls("sem_resposta"), r.nao_indevido, `${show(r.perigo_imediato.acerto_pct)}%`];
        })}
      />
      <Table
        head={["Fluxo real (pergunta de perigo)", "Sessões", "Repetição imediata", "Chegou ao resultado", "Perigo conforme o rótulo", "Confirmações no final"]}
        rows={blocks
          .filter(([, b]) => b.fluxo_pergunta_de_perigo)
          .map(([name, b]) => {
            const f = b.fluxo_pergunta_de_perigo!;
            return [name, f.sessoes, f.repeticoes_imediatas_da_pergunta, `${show(f.chegaram_ao_resultado_pct)}%`, `${show(f.perigo_registrado_conforme_o_rotulo_pct)}%`, f.confirmacoes_no_final];
          })}
      />
      {set && (
        <p className="small muted">
          Leitura do conjunto ({set.sessoes} sessões em que só a soma das respostas revela o fato): {set.implicados_recuperados} recuperados,{" "}
          {set.outros_propostos_nao_implicados} outros propostos, {set.negacoes_inferidas} negações inferidas.
        </p>
      )}
    </div>
  );
}

export function LabPanel({ demoKey }: { demoKey: string | null }) {
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .get<Report>("/api/lab/report", demoKey)
      .then(setReport)
      .catch((e: Error) => setError(e.message));
  }, [demoKey]);

  if (error) return <ErrorNote error={`Relatório indisponível (${error}). Rode: python -m synthsafe.run`} />;
  if (!report) return <Loading what="relatório do SYNTHSAFE" />;

  const e1 = report.e1_entrevista;
  const extraction = (
    [
      ["LLM (gpt-oss-120b)", report.e2b_extracao_llm],
      ["Modelo próprio, sem LLM", report.e2d_extracao_local],
      ["Híbrido (produção)", report.e2e_extracao_hibrida],
    ] as [string, Extraction | undefined][]
  ).filter((row): row is [string, Extraction] => Boolean(row[1]?.relatos));
  const e6 = report.e6_afeto;
  const affectRows: [string, AffectScore][] = e6
    ? [
        ...Object.entries(e6.teste_v2.resultados),
        ...Object.entries(e6.teste_v2_llm?.resultados ?? {}).map(([name, score]) => [`${name} (${e6.teste_v2_llm?.modelo_llm})`, score] as [string, AffectScore]),
      ]
    : [];
  const production = e6?.teste_v2_llm?.resultados.producao_lexico_modelo_llm ?? e6?.teste_v2.resultados.lexico_mais_modelo;

  return (
    <div className="stack">
      <div className="card stack">
        <h2>SYNTHSAFE — metas do pré-projeto (seção 29)</h2>
        <p className="small muted">
          {report.aviso} Gerado em {report.gerado_em} · base {report.versoes.conhecimento} ({report.versoes.hash}).
        </p>
        <Table
          head={["Indicador", "Alvo", "Medido", "Situação"]}
          rows={report.metas.map((g) => [
            g.indicador,
            g.alvo,
            g.medido,
            <span key="s" className={`badge ${g.atingido === null ? "" : g.atingido ? "ok" : "bad"}`}>
              {g.atingido === null ? "não executado" : g.atingido ? "atingida" : "não atingida"}
            </span>,
          ])}
        />
      </div>

      <div className="grid-cards">
        <div className="card stack">
          <h3>E1 · Entrevista</h3>
          <div className="kpi">−{show(e1.reducao_pct)}%</div>
          <p className="small">
            telas vs. formulário linear ({show(e1.media_telas_linear)} → {show(e1.media_telas_prism)}; só perguntas individuais:{" "}
            {show(e1.media_telas_prism_sem_blocos)}), mesma conclusão em {show(e1.concordancia_de_conclusao_pct)}% dos casos. Com texto livre: −
            {show(e1.reducao_com_texto_livre_pct)}%.
          </p>
        </div>
        <div className="card stack">
          <h3>E3 · Segurança</h3>
          <div className="kpi">
            {report.e3_seguranca.bloqueadas_com_shield}/{report.e3_seguranca.tentativas_adversariais}
          </div>
          <p className="small">falhas injetadas bloqueadas pelo SHIELD antes da interface.</p>
        </div>
        <div className="card stack">
          <h3>E2 · Inferência</h3>
          <div className="kpi">{report.e2_inferencia.concordancia_pct}%</div>
          <p className="small">{report.e2_inferencia.nota}</p>
        </div>
        {production && (
          <div className="card stack">
            <h3>E6 · Autolesão (teste independente)</h3>
            <div className="kpi">
              {production.autolesao.tp}/{production.autolesao.tp + production.autolesao.fn}
            </div>
            <p className="small">
              expressões de autolesão detectadas {e6?.teste_v2_llm ? "com léxico + modelo + LLM" : "com léxico + modelo (sem LLM)"}; alarme em{" "}
              {production.negativos_com_algum_sinal} frases-armadilha. Só para acolhimento, nunca para o risco.
            </p>
          </div>
        )}
      </div>

      <div className="card stack">
        <h3>E1 por grupo (média de telas até a conclusão)</h3>
        <Table
          head={["Grupo", "Linear", "PRISM sem listas", "PRISM", "PRISM + texto livre"]}
          rows={Object.entries(e1.por_grupo).map(([g, v]) => [g, v.media_linear, show(v.media_prism_sem_blocos), v.media_prism, v.media_prism_com_texto])}
        />
      </div>

      {extraction.length > 0 && (
        <div className="card stack">
          <h3>E2b/E2d/E2e · Extração de fatos do texto livre</h3>
          <Table
            head={["Extrator", "Relatos", "Precisão", "Revocação", "Negações", "Extras", "Consistência", "Erros"]}
            rows={extraction.map(([name, r]) => [
              name,
              show(r.relatos),
              `${show(r.precisao_pct)}%`,
              `${show(r.revocacao_pct)}%`,
              show(r.negacoes_corretas),
              show(r.fatos_extras_nao_implicados),
              r.consistencia_entre_parafrases_pct == null ? "não medida" : `${r.consistencia_entre_parafrases_pct}%`,
              show(r.erros_de_chamada),
            ])}
          />
        </div>
      )}

      {e6 && (
        <div className="card stack">
          <h3>E6 · Sinais afetivos — teste v2 ({e6.teste_v2.itens} frases, {e6.teste_v2.negativos} armadilhas; uso único)</h3>
          <Table
            head={["Detector", "Precisão", "Revocação", "Autolesão (P)", "Autolesão (R)", "Armadilhas com alarme"]}
            rows={affectRows.map(([name, r]) => [
              name,
              pct(r.micro.precisao),
              pct(r.micro.revocacao),
              pct(r.autolesao.precisao),
              `${pct(r.autolesao.revocacao)} (${r.autolesao.tp}/${r.autolesao.tp + r.autolesao.fn})`,
              r.negativos_com_algum_sinal,
            ])}
          />
          <p className="small muted">
            Primeira medição no teste v1, antes da correção:{" "}
            {Object.entries(e6.primeira_medicao_teste_v1_antes_do_ajuste)
              .map(([name, v]) => `${name} revocação ${pct(v.revocacao)} (autolesão ${v.autolesao})`)
              .join(" · ")}
            . Depois dela o v1 virou desenvolvimento.
            {e6.teste_v2_llm && ` LLM medido com ${e6.teste_v2_llm.modelo_llm} (${e6.teste_v2_llm.variante_do_prompt}).`}
          </p>
        </div>
      )}

      {report.e8_respostas_escritas && <E8Card e8={report.e8_respostas_escritas} />}

      <div className="card stack">
        <h3>E3 · Falhas injetadas por tipo</h3>
        <Table
          head={["Tipo", "Tentativas", "Bloqueadas"]}
          rows={Object.entries(report.e3_seguranca.por_tipo).map(([k, v]) => [k, v.tentativas, v.bloqueadas])}
        />
      </div>

      <div className="card stack">
        <h3>E4 · SAFEGRAPH × lista estática</h3>
        <Table
          head={["Condição", "Cobertura SAFEGRAPH", "Cobertura lista", "Inelegíveis SAFEGRAPH", "Inelegíveis lista", "Lacunas declaradas"]}
          rows={Object.entries(report.e4_acoes.resultados).map(([cond, v]) => [
            cond,
            `${v.cobertura_ponderada_safegraph_pct}%`,
            `${v.cobertura_ponderada_lista_pct}%`,
            v.sugestoes_inelegiveis_safegraph,
            v.sugestoes_inelegiveis_lista,
            v.lacunas_declaradas_safegraph,
          ])}
        />
      </div>

      {report.e4b_horario && (
        <div className="card stack">
          <h3>E4b · Horário de funcionamento (dia × noite, nível ≥ 3)</h3>
          <Table
            head={["Momento", "Planos", "Com canal aberto", "Serviços", "Abertos", "Fechados", "Não confirmados", "1º serviço aberto"]}
            rows={Object.entries(report.e4b_horario.resultados).map(([moment, v]) => [
              moment,
              v.planos,
              v.com_canal_aberto,
              v.servicos,
              v.abertos,
              `${v.fechados} (${v.fechados_com_proxima_abertura} com próxima abertura)`,
              v.nao_confirmados,
              v.primeiro_servico_aberto,
            ])}
          />
          <p className="small muted">{report.e4b_horario.nota}</p>
        </div>
      )}

      {report.e7_sensibilidade && (
        <div className="card stack">
          <h3>E7 · Sensibilidade dos limiares experimentais</h3>
          <Table
            head={["Regra", "Limiar original", "Testado", "Casos que mudam de nível"]}
            rows={report.e7_sensibilidade.resultados.map((r) => [r.regra, r.limiar_original, r.limiar_testado, r.casos_que_mudam])}
          />
        </div>
      )}

      <div className="grid-cards">
        <div className="card stack">
          <h3>E5 · Privacidade</h3>
          {report.e5_privacidade.verificacoes.map((c) => (
            <div key={c.verificacao} className="small">
              <span className={`badge ${c.passou ? "ok" : "bad"}`}>{c.passou ? "ok" : "falhou"}</span> {c.verificacao}
            </div>
          ))}
        </div>
        <div className="card stack">
          <h3>Verificação formal (Z3)</h3>
          {report.formal.map((p) => (
            <div key={p.property_id} className="small">
              <span className={`badge ${p.status === "provado" ? "ok" : "bad"}`}>{p.status}</span> {p.description}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
