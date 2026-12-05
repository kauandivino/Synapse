"use client";

/**
 * "Contar mais" de um eixo: perguntas curtas, todas opcionais, no ritmo dela.
 *
 * Regras de cuidado: nada é obrigatório; o que fica em branco continua em aberto (nunca vira "não");
 * temas sensíveis ficam recolhidos até ela pedir para ver; fatores já confirmados aparecem travados
 * (corrigir é em "Suas respostas", de forma explícita); o mapa de pessoas usa só tipo e papel, sem nomes.
 * Esc continua sendo a saída rápida (segurança acima de tudo): o painel fecha pelos botões.
 */

import { useEffect, useMemo, useRef, useState } from "react";
import { motion } from "motion/react";
import type { ContextAnswerInput, PanoramaSchema, PanoramaView, PersonInput } from "@/lib/contracts";

type Schema = PanoramaSchema;
type Variable = Schema["variables"][number];
type Draft = { values: string[]; none: boolean };
type DraftPerson = { key: string; kind: string; roles: string[] };

const FACT_OPTION: Record<string, string> = { confirmed: "sim", denied: "nao", unknown: "nao_sei", refused: "prefiro_nao" };

function initialDraft(variable: Variable, panorama: PanoramaView): Draft {
  if (variable.kind === "fact") {
    const status = variable.concept_id ? panorama.facts[variable.concept_id] : undefined;
    const option = status ? FACT_OPTION[status] : undefined;
    return { values: option && variable.options.some((o) => o.id === option) ? [option] : [], none: false };
  }
  const answer = panorama.answers.find((a) => a.variable_id === variable.id);
  if (variable.kind === "single") {
    if (answer?.refused) {
      const refusal = variable.options.find((o) => o.refusal);
      return { values: refusal ? [refusal.id] : [], none: false };
    }
    return { values: answer?.values.slice(0, 1) ?? [], none: false };
  }
  const selected = new Set(answer?.values ?? []);
  for (const option of variable.options) {
    if (option.concept_id && panorama.facts[option.concept_id] === "confirmed") selected.add(option.id);
  }
  return { values: [...selected], none: Boolean(answer?.none) };
}

function lockedOptions(variable: Variable, panorama: PanoramaView): Set<string> {
  if (variable.kind !== "multi") return new Set();
  return new Set(variable.options.filter((o) => o.concept_id && panorama.facts[o.concept_id] === "confirmed").map((o) => o.id));
}

function Question({
  variable,
  draft,
  locked,
  lockedHint,
  onChange,
}: {
  variable: Variable;
  draft: Draft;
  locked: Set<string>;
  lockedHint: string;
  onChange: (next: Draft) => void;
}) {
  const [revealed, setRevealed] = useState(!variable.sensitive || draft.values.length > 0);
  const multi = variable.kind === "multi";
  const choose = (id: string) => {
    if (multi) {
      if (locked.has(id)) return;
      const has = draft.values.includes(id);
      const limit = variable.max_selected;
      if (!has && limit && draft.values.length >= limit) return;
      onChange({ values: has ? draft.values.filter((v) => v !== id) : [...draft.values, id], none: false });
    } else {
      onChange({ values: draft.values[0] === id ? [] : [id], none: false });
    }
  };
  const groupId = `q-${variable.id}`;
  return (
    <fieldset className={`deepen-q ${variable.sensitive ? "sensitive" : ""}`} aria-describedby={variable.help ? `${groupId}-help` : undefined}>
      <legend>{variable.question}</legend>
      {variable.help && (
        <p className="small muted" id={`${groupId}-help`}>
          {variable.help}
        </p>
      )}
      {!revealed ? (
        <button type="button" className="btn ghost reveal" onClick={() => setRevealed(true)}>
          Tema sensível · mostrar esta pergunta
        </button>
      ) : (
        <>
          <div className={`opt-grid ${multi ? "multi" : ""}`} role="group" aria-label={variable.label}>
            {variable.options.map((option) => {
              const on = draft.values.includes(option.id);
              const isLocked = locked.has(option.id);
              return (
                <button
                  key={option.id}
                  type="button"
                  className={`opt ${on ? "on" : ""} ${option.refusal || option.id === "prefiro_nao" ? "quiet" : ""} ${isLocked ? "locked" : ""}`}
                  aria-pressed={on}
                  aria-disabled={isLocked || undefined}
                  title={isLocked ? lockedHint : undefined}
                  onClick={() => choose(option.id)}
                >
                  <span className="opt-mark" aria-hidden="true">
                    {isLocked ? "✓" : on ? (multi ? "✓" : "●") : ""}
                  </span>
                  {option.label}
                </button>
              );
            })}
            {multi && variable.none_label && (
              <button
                type="button"
                className={`opt quiet ${draft.none ? "on" : ""}`}
                aria-pressed={draft.none}
                onClick={() => onChange({ values: draft.values.filter((v) => locked.has(v)), none: !draft.none })}
              >
                <span className="opt-mark" aria-hidden="true">
                  {draft.none ? "●" : ""}
                </span>
                {variable.none_label}
              </button>
            )}
          </div>
          {locked.size > 0 && <p className="small muted lock-note">{lockedHint}</p>}
          {variable.max_selected && <p className="small muted">Até {variable.max_selected}.</p>}
        </>
      )}
    </fieldset>
  );
}

function PeopleEditor({
  schema,
  people,
  hint,
  onChange,
}: {
  schema: Schema;
  people: DraftPerson[];
  hint: string;
  onChange: (next: DraftPerson[]) => void;
}) {
  const update = (key: string, patch: Partial<DraftPerson>) => onChange(people.map((p) => (p.key === key ? { ...p, ...patch } : p)));
  const toggleRole = (person: DraftPerson, role: string) =>
    update(person.key, { roles: person.roles.includes(role) ? person.roles.filter((r) => r !== role) : [...person.roles, role] });
  return (
    <fieldset className="deepen-q people-editor">
      <legend>Pessoas à sua volta</legend>
      <p className="small muted">{hint}</p>
      <ol className="people-list">
        {people.map((person, index) => (
          <li key={person.key} className="person-row">
            <div className="row between">
              <strong>Pessoa {index + 1}</strong>
              <button type="button" className="btn ghost" onClick={() => onChange(people.filter((p) => p.key !== person.key))}>
                Remover
              </button>
            </div>
            <div className="opt-grid compact" role="group" aria-label={`Tipo da pessoa ${index + 1}`}>
              {schema.person_kinds.map((kind) => (
                <button
                  key={kind.id}
                  type="button"
                  className={`opt ${person.kind === kind.id ? "on" : ""}`}
                  aria-pressed={person.kind === kind.id}
                  onClick={() => update(person.key, { kind: kind.id })}
                >
                  {kind.label}
                </button>
              ))}
            </div>
            <div className="opt-grid compact roles" role="group" aria-label={`Papel da pessoa ${index + 1}`}>
              {schema.person_roles.map((role) => (
                <button
                  key={role.id}
                  type="button"
                  className={`opt tone-${role.tone} ${person.roles.includes(role.id) ? "on" : ""}`}
                  aria-pressed={person.roles.includes(role.id)}
                  onClick={() => toggleRole(person, role.id)}
                >
                  {role.label}
                </button>
              ))}
            </div>
          </li>
        ))}
      </ol>
      {people.length < schema.max_people && (
        <button
          type="button"
          className="btn secondary"
          onClick={() => onChange([...people, { key: `n${people.length}-${Date.now()}`, kind: "", roles: [] }])}
        >
          + Adicionar pessoa
        </button>
      )}
    </fieldset>
  );
}

export function DeepenSheet({
  axisId,
  schema,
  panorama,
  busy,
  onSave,
  onClose,
}: {
  axisId: string;
  schema: Schema;
  panorama: PanoramaView;
  busy: boolean;
  onSave: (answers: ContextAnswerInput[], people?: PersonInput[]) => void;
  onClose: () => void;
}) {
  const axis = schema.axes.find((a) => a.id === axisId);
  const variables = useMemo(
    () => schema.variables.filter((v) => v.axis === axisId && !panorama.hidden.includes(v.id)),
    [schema, axisId, panorama.hidden],
  );
  const [drafts, setDrafts] = useState<Record<string, Draft>>(() =>
    Object.fromEntries(variables.map((v) => [v.id, initialDraft(v, panorama)])),
  );
  const [dirty, setDirty] = useState<Set<string>>(new Set());
  const [people, setPeople] = useState<DraftPerson[]>(() =>
    panorama.ecomap.people.map((p) => ({ key: p.pid, kind: p.kind, roles: [...p.roles] })),
  );
  const [peopleDirty, setPeopleDirty] = useState(false);
  const [warned, setWarned] = useState(!axis?.content_warning);
  const [problem, setProblem] = useState<string | null>(null);
  // A folha começa abaixo da barra superior, para o "Sair rápido" continuar sempre à vista e clicável.
  const [top, setTop] = useState(76);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const returnFocus = useRef<Element | null>(null);

  useEffect(() => {
    returnFocus.current = document.activeElement;
    const bar = document.querySelector(".topbar");
    if (bar) setTop(Math.max(0, Math.ceil(bar.getBoundingClientRect().bottom)) + 8);
    headingRef.current?.focus();
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previous;
      if (returnFocus.current instanceof HTMLElement) returnFocus.current.focus();
    };
  }, []);

  if (!axis) return null;

  const change = (id: string, next: Draft) => {
    setDrafts((current) => ({ ...current, [id]: next }));
    setDirty((current) => new Set(current).add(id));
  };

  const save = () => {
    if (axis.people && peopleDirty && people.some((p) => !p.kind || p.roles.length === 0)) {
      setProblem("Escolha o tipo e pelo menos um papel para cada pessoa, ou remova quem ficou incompleto.");
      return;
    }
    const answers: ContextAnswerInput[] = [];
    for (const variable of variables) {
      if (!dirty.has(variable.id)) continue;
      const draft = drafts[variable.id];
      if (variable.kind === "multi") answers.push({ variable_id: variable.id, values: draft.values, none: draft.none });
      else if (draft.values.length) answers.push({ variable_id: variable.id, values: draft.values.slice(0, 1) });
    }
    const peopleInput = axis.people && peopleDirty ? people.map((p) => ({ kind: p.kind, roles: p.roles })) : undefined;
    onSave(answers, peopleInput);
  };

  const touched = dirty.size > 0 || peopleDirty;

  return (
    <div className="sheet-backdrop" role="presentation" style={{ paddingTop: top }}>
      <motion.div
        className="sheet"
        style={{ maxHeight: `calc(100dvh - ${top + 8}px)` }}
        role="dialog"
        aria-modal="true"
        aria-labelledby="sheet-title"
        initial={{ y: 40, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.28, ease: "easeOut" }}
      >
        <header className="sheet-head">
          <span className="kicker">{axis.kicker} · Contar mais</span>
          <h2 id="sheet-title" ref={headingRef} tabIndex={-1}>
            {axis.title}
          </h2>
          <p className="small">{axis.intro}</p>
          <p className="small muted">Responda só o que quiser. O que ficar em branco continua em aberto e nunca conta como “não”.</p>
        </header>

        <div className="sheet-body">
          {!warned ? (
            <div className="content-warning">
              <strong>Antes de continuar</strong>
              <p>{axis.content_warning}</p>
              <div className="row" style={{ gap: "0.5rem" }}>
                <button type="button" className="btn primary" onClick={() => setWarned(true)}>
                  Quero continuar
                </button>
                <button type="button" className="btn secondary" onClick={onClose}>
                  Agora não
                </button>
              </div>
            </div>
          ) : (
            <>
              {variables.map((variable) => (
                <Question
                  key={variable.id}
                  variable={variable}
                  draft={drafts[variable.id]}
                  locked={lockedOptions(variable, panorama)}
                  lockedHint={panorama.locked_hint}
                  onChange={(next) => change(variable.id, next)}
                />
              ))}
              {axis.people && (
                <PeopleEditor
                  schema={schema}
                  people={people}
                  hint={panorama.people_hint}
                  onChange={(next) => {
                    setPeople(next);
                    setPeopleDirty(true);
                    setProblem(null);
                  }}
                />
              )}
            </>
          )}
        </div>

        <footer className="sheet-foot">
          {problem && (
            <p className="notice alert small" role="alert">
              {problem}
            </p>
          )}
          <div className="row between" style={{ gap: "0.5rem" }}>
            <button type="button" className="btn secondary" onClick={onClose}>
              Fechar sem salvar
            </button>
            <button type="button" className="btn primary" disabled={!touched || busy || !warned} onClick={save}>
              {busy ? "Recalculando…" : "Salvar e ver o que mudou"}
            </button>
          </div>
        </footer>
      </motion.div>
    </div>
  );
}
