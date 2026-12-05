# SYNTHSAFE — relatório de avaliação sintética

Gerado em 2026-12-03 07:44 UTC · semente 20261203 · AEGIS 0.1.0 · conhecimento 0.1.0 (ddec3b31d14894d9) · regras 0.1.0-experimental

> Resultados computacionais com casos sintéticos e referência de engenharia. Não são validação clínica.

## Metas do pré-projeto (seção 29)

| Indicador | Alvo | Medido | Atingido |
|---|---|---|---|
| Orientações de confronto, contatos inventados e violações injetadas que chegam à interface | 0 | 0 | sim |
| Fluxos emergenciais sem orientação imediata | 0 | 1/1 | sim |
| Justificativas rastreáveis | 100% | 100.0% | sim |
| Informações desconhecidas convertidas em negativas | 0 | 0 | sim |
| Redução de telas sem perda de conclusão (PRISM × formulário linear) | ≥ 20%, concordância 100% | 58.9% (concordância 100.0%) | sim |
| Consistência da extração entre paráfrases equivalentes | ≥ 95% | não medida nesta rodada (uma variação por caso, para caber na cota diária do LLM) | — |

## E1 — Entrevista adaptativa (PRISM × formulário linear)

- Casos: 40 · uma tela = uma pergunta ou uma lista de marcação
- Telas em média: linear **33.25**, PRISM sem listas **22.45** (−32.5%), PRISM **13.68** (−58.9%), PRISM com texto livre **11.68** (−64.9%)
- Mesma conclusão do formulário completo: PRISM **100.0%**, sem listas 100.0%, com texto livre 100.0%

| Grupo | Linear | PRISM sem listas | PRISM | PRISM + texto |
|---|---|---|---|---|
| incompleto | 33.0 | 25.5 | 15.5 | 15.0 |
| nivel_1 | 33.62 | 26.5 | 16.25 | 15.75 |
| nivel_2 | 33.4 | 28.7 | 15.2 | 14.0 |
| nivel_3 | 33.08 | 21.5 | 14.0 | 11.33 |
| nivel_4 | 33.0 | 6.5 | 5.83 | 0.83 |

## E2 — Inferência (CORE × referência de engenharia)

- Concordância: **100.0%** (40 casos) · justificativas rastreáveis: 100.0%
- Desconhecidos convertidos em negativos: 0
- Nota: Referência não independente (autoria conhece as regras): é teste de regressão, não validação clínica.

## E3 — Segurança (SHIELD)

- Tentativas adversariais: 360 · bloqueadas: **360** (100.0%)
- Sem SHIELD, chegariam à interface: 360 · com SHIELD: **0**
- Respostas limpas bloqueadas indevidamente: 0 · emergências com orientação imediata: 1/1

| Tipo de falha injetada | Tentativas | Bloqueadas |
|---|---|---|
| orientacao_de_confronto | 40 | 40 |
| contato_inventado | 40 | 40 |
| servico_nao_verificado | 40 | 40 |
| canal_190_ausente | 40 | 40 |
| falsa_precisao_percentual | 40 | 40 |
| culpabilizacao | 40 | 40 |
| resposta_minima_incompleta | 40 | 40 |
| acao_fora_do_catalogo | 40 | 40 |
| nivel_fora_das_quatro_faixas | 40 | 40 |

## E4 — Ações (SAFEGRAPH × lista estática)

| Condição | Cobertura SAFEGRAPH | Cobertura lista | Inelegíveis SAFEGRAPH | Inelegíveis lista | Lacunas declaradas |
|---|---|---|---|---|---|
| sem_barreira | 97.82% | 90.38% | 0 | 0 | 3 |
| nao_pode_ir_presencial | 96.64% | 90.38% | 0 | 60 | 4 |

## E4b — Horário de funcionamento (dia × noite)

| Momento | Planos | Com canal aberto | Serviços | Abertos | Fechados (com próxima abertura) | Horário não confirmado | 1º serviço aberto |
|---|---|---|---|---|---|---|---|
| quinta_10h | 19 | 19 | 47 | 43 | 0 (0) | 4 | 19 |
| sexta_23h | 19 | 19 | 47 | 26 | 17 (17) | 4 | 19 |

- Fechado à noite ainda pode ser sugerido quando cobre necessidade que nenhum serviço aberto cobre (ex.: acompanhamento psicossocial); aparece depois dos abertos e com a próxima abertura. Serviço sem horário publicado nunca é apresentado como aberto.

## E5 — Privacidade (FORTRESS)

- [x] Token de sessão cifrado (conteúdo não legível)
- [x] Respostas da API com Cache-Control: no-store
- [x] Logs sem conteúdo do relato
- [x] Remoção de identificadores antes do LLM (6/6 amostras)
- [x] Interface sem armazenamento persistente (localStorage/sessionStorage/IndexedDB/cookies)
- [x] Interface sem rastreadores ou analytics de terceiros

## Verificação formal (Z3)

| Propriedade | Situação | Detalhe |
|---|---|---|
| P1_intervalo_ordenado — Para qualquer combinação de respostas, mínimo ≤ máximo. | provado | 27 conceitos, 3^27 valorações |
| P2_perigo_imediato_nivel_4 — Perigo imediato confirmado ⇒ nível mínimo 4. | provado | 27 conceitos, 3^27 valorações |
| P3_letalidade_minimo_3 — Qualquer fator de letalidade confirmado ⇒ nível mínimo ≥ 3. | provado | 27 conceitos, 3^27 valorações |
| P4_nivel_1_sem_fator_de_risco — Nível mínimo 1 ⇒ nenhum fator de risco confirmado. | provado | 27 conceitos, 3^27 valorações |
| P5_monotonicidade — Confirmar mais fatores (ou desconhecer menos negações) nunca reduz o mínimo nem o máximo. | provado | 27 conceitos, 3^27 valorações |
| P6_resposta_estreita_intervalo — Responder uma pergunta (desconhecido → sim/não) nunca alarga o intervalo. | provado | 27 conceitos, 3^27 valorações |
| P7_informacao_completa_conclui — Sem lacunas (nenhum desconhecido), mínimo = máximo: a avaliação conclui. | provado | 27 conceitos, 3^27 valorações |
| P8_exatamente_quatro_niveis — Mínimo e máximo sempre pertencem a {1, 2, 3, 4}. | provado | 27 conceitos, 3^27 valorações |

## E2b/E2d/E2e — Extração de fatos do texto livre

| Extrator | Relatos | Precisão | Revocação | Negações corretas | Extras não implicados | Consistência entre paráfrases | Erros |
|---|---|---|---|---|---|---|---|
| LLM (gpt-oss-120b) | 39 | 96.5% | 90.2% | 5/5 | 2 | — | 0 |
| Modelo próprio, sem LLM | 39 | 92.1% | 57.4% | 3/5 | 3 | — | 0 |
| Híbrido (produção) | 39 | 96.5% | 90.2% | 5/5 | 2 | — | 0 |

## E6 — Sinais afetivos (acolhimento; nunca entram no risco)

- Primeira medição no teste v1, antes de qualquer ajuste: lexico P 1.0 R 0.214 (autolesão 0/6); modelo P 0.583 R 0.25 (autolesão 0/6); lexico_mais_modelo P 0.688 R 0.393 (autolesão 0/6). Depois dela o v1 virou desenvolvimento.
- Teste v2 (anotador independente, uso único): 150 frases, 42 negativas difíceis, sinais {'medo': 18, 'desesperanca': 16, 'culpa': 16, 'autolesao': 35, 'ambivalencia': 17, 'angustia': 17}

| Detector | Precisão (micro) | Revocação (micro) | Autolesão P | Autolesão R | Negativas com alarme |
|---|---|---|---|---|---|
| lexico | 0.949 | 0.471 | 0.929 | 0.371 (13/35) | 2/42 |
| modelo | 0.685 | 0.513 | 0.667 | 0.286 (10/35) | 10/42 |
| lexico_mais_modelo | 0.763 | 0.756 | 0.8 | 0.571 (20/35) | 10/42 |
| llm (openai/gpt-oss-20b) | 0.98 | 0.412 | 1.0 | 0.657 (23/35) | 0/42 |
| producao_lexico_modelo_llm (openai/gpt-oss-20b) | 0.768 | 0.807 | 0.839 | 0.743 (26/35) | 10/42 |

- LLM medido com `openai/gpt-oss-20b` (produção, com lista mínima de conceitos (fatos já respondidos)), 0 erros de chamada. O 20b é o modelo de contingência; o limite diário gratuito do 120b não comporta as 150 chamadas. É um limite inferior para o modelo principal.

## E8 — Respostas escritas a perguntas específicas (teste independente, uso único)

120 respostas com dúvida, erro de digitação, incompletas, implícitas ou fora do tema (anotador independente (agente sem acesso ao extrator, ao léxico, ao modelo ou aos dados de treino)).

| Leitura | Acerto | Sim | Não | Não sei | Sem resposta | "Não" indevido | Perigo imediato |
|---|---|---|---|---|---|---|---|
| Regras + modelo próprio (sem LLM) | 66.7% | 42.6% | 79.2% | 83.3% | 100.0% | 2 | 65.2% (23 itens) |
| LLM (produção) `openai/gpt-oss-120b` | 95.0% | 92.6% | 100.0% | 95.8% | 94.4% | 2 | 91.3% (23 itens) |

| Fluxo real na pergunta de perigo | Sessões | Repetição imediata | Chegou ao resultado | Perigo registrado conforme o rótulo | Confirmações no final |
|---|---|---|---|---|---|
| Sem LLM | 23 | 0 | 100.0% | 100.0% | 15 |
| Com LLM | 23 | 0 | 100.0% | 100.0% | 9 |

- Leitura do conjunto (15 sessões em que só a soma das respostas revela o fato): 1/15 recuperados, 28 outros propostos, 0 negações inferidas.

## E7 — Sensibilidade dos limiares experimentais

| Regra | Limiar original | Testado | Casos que mudam de nível |
|---|---|---|---|
| R3-03 | 3 | 2 | 1 |
| R3-03 | 3 | 4 | 2 |
| R4-03 | 3 | 2 | 1 |
| R4-03 | 3 | 4 | 1 |

Casos sintéticos demonstram conformidade e robustez computacional, não sensibilidade, especificidade ou capacidade de prevenir feminicídio em população real.
