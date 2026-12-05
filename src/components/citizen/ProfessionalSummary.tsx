"use client";

import { useState } from "react";
import type { ProfessionalSummary } from "@/lib/contracts";
import { Icon } from "@/components/shared/Icon";
import { FocusHeading } from "./Views";

/**
 * "Levar para o atendimento": as respostas organizadas pelos blocos do FONAR, para mostrar a tela à
 * profissional. O AEGIS não baixa, salva nem envia nada. Imprimir (ou salvar em PDF pelo navegador) é
 * escolha dela, depois de um aviso: uma cópia impressa pode ser encontrada. A folha sai marcada como
 * protótipo com dados fictícios, para nunca passar por documento oficial.
 */
export function ProfessionalSummaryScreen({ summary, onBack }: { summary: ProfessionalSummary; onBack: () => void }) {
  const [confirming, setConfirming] = useState(false);
  return (
    <div className="stack screen">
      <button type="button" className="btn secondary no-print" style={{ alignSelf: "flex-start" }} onClick={onBack}>
        ← Voltar à análise
      </button>
      <article className="summary-sheet">
        <div className="stack tight">
          <p className="eyebrow">Resumo das respostas</p>
          <FocusHeading>{summary.title}</FocusHeading>
          <p className="muted" style={{ margin: 0 }}>
            {summary.intro}
          </p>
        </div>
        <div className="level-line">{summary.level_text}</div>
        {summary.sections.map((section) => (
          <section key={section.title} aria-label={section.title}>
            <h2>{section.title}</h2>
            <dl>
              {section.items.map((item) => {
                const [answer, ...via] = item.answer.split(" · ");
                return (
                  <div className="qa" key={item.label}>
                    <dt>{item.label}</dt>
                    <dd>
                      {answer}
                      {via.length > 0 && <span className="via">{via.join(" · ")}</span>}
                    </dd>
                  </div>
                );
              })}
            </dl>
          </section>
        ))}
        <p className="print-only small">Protótipo de pesquisa com dados fictícios. Não é documento oficial nem substitui o formulário aplicado no atendimento.</p>
      </article>
      <div className="notice neutral small no-print" role="note">
        Nada foi baixado, salvo ou enviado. Este resumo existe só nesta tela e some quando você sair ou tocar em “Sair rápido”.
      </div>
      {!confirming ? (
        <button type="button" className="btn secondary block no-print" onClick={() => setConfirming(true)}>
          <Icon name="imprimir" size={18} /> Imprimir ou salvar em PDF
        </button>
      ) : (
        <div className="card soft stack tight no-print" role="alertdialog" aria-labelledby="print-warn">
          <strong id="print-warn">Antes de imprimir</strong>
          <p className="small" style={{ margin: 0 }}>
            Uma folha impressa ou um arquivo PDF ficam fora desta tela e podem ser encontrados por outra pessoa. Só faça isso se for seguro e se
            tiver onde guardar. Mostrar a tela no atendimento não deixa cópia.
          </p>
          <div className="row" style={{ gap: "0.5rem" }}>
            <button
              type="button"
              className="btn primary"
              onClick={() => {
                setConfirming(false);
                window.print();
              }}
            >
              Entendi, imprimir
            </button>
            <button type="button" className="btn ghost" onClick={() => setConfirming(false)}>
              Melhor não
            </button>
          </div>
        </div>
      )}
      <button type="button" className="btn primary block no-print" onClick={onBack}>
        Voltar à análise
      </button>
    </div>
  );
}
