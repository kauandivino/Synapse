# Mapa FONAR → conceito → regra → fonte

Base 0.1.0 · regras 0.1.0-experimental · hash `ddec3b31d14894d9` · status: **rascunho_revisao_especializada_pendente**

> Documento gerado automaticamente a partir de `knowledge/`. A correspondência entre o FONAR e os quatro níveis do PROTEGE é **hipótese experimental**: deve ser revisada por especialista antes de qualquer uso real. Não há pesos numéricos; as regras são qualitativas e monotônicas.

## 1. Quatro níveis (PROTEGE) e hipótese de correspondência com o Guia FONAR

| Nível | Interpretação (PROTEGE) | Categorias de resposta obrigatórias | Hipótese FONAR |
|---|---|---|---|
| 1 · Atenção | Risco atual baixo, mas com necessidade de orientação e vigilância. | info_sinais, rede_apoio, canal_orientacao, reavaliacao | Abaixo de 'moderado': nenhum fator de risco do FONAR confirmado, com informação suficiente para concluir. |
| 2 · Moderado | Presença de fatores relevantes que justificam ação preventiva estruturada. | plano_seguranca, rede_especializada, orientacao_juridica_social, avaliacao_mpu | Aproxima-se da categoria 'moderado' do Guia FONAR (hipótese a revisar). |
| 3 · Alto | Conjunto de fatores associado a possibilidade importante de violência grave. | rede_especializada_prioritaria, plano_seguranca_imediato, local_seguro, encaminhamento_mpu | Aproxima-se da categoria 'grave' do Guia FONAR (hipótese a revisar). |
| 4 · Crítico / iminente | Elementos que sugerem perigo imediato ou muito elevado. | emergencia_190, local_seguro_sem_confronto, contato_rede | Aproxima-se da categoria 'extremo' do Guia FONAR, somada ao perigo imediato relatado (hipótese a revisar). |

## 2. Itens do FONAR e conceitos

| Item do FONAR | Conceito | Tier | Regras | Fontes |
|---|---|---|---|---|
| _complementar (não FONAR)_ | Perigo neste momento (`perigo_imediato`) | critico | R4-01 | S-PROTEGE |
| FONAR Parte I · Bloco I · item 1 | Ameaças a você ou à sua família (`ameaca`) | violencia | R2-01 | S-FONAR-CNJ, S-LMP |
| FONAR Parte I · Bloco I · item 1 (arma de fogo, faca) | Ameaça com arma de fogo ou faca (`ameaca_arma`) | letalidade | R3-01, R4-02, R4-03, R4-04, R4-05 | S-FONAR-CNJ, S-CAMPBELL2003, S-SPENCER2020 |
| FONAR Parte I · Bloco I · item 2 (queimadura, tiro, afogamento, facada, paulada) | Agressão grave (queimadura, facada, tiro, paulada ou tentativa de afogamento) (`agressao_grave`) | letalidade | R3-01, R4-03, R4-05 | S-FONAR-CNJ |
| FONAR Parte I · Bloco I · item 2 (enforcamento, sufocamento) | Tentativa de enforcar, sufocar ou estrangular você (`estrangulamento`) | letalidade | R3-01, R4-03, R4-04, R4-05 | S-FONAR-CNJ, S-GLASS2008, S-SPENCER2020 |
| FONAR Parte I · Bloco I · item 3 | Agressões físicas (socos, chutes, tapas, empurrões ou puxões de cabelo) (`agressao_fisica`) | violencia | R2-01 | S-FONAR-CNJ, S-LMP |
| FONAR Parte I · Bloco I · item 4 | Ser obrigada a fazer sexo ou atos sexuais contra a sua vontade (`violencia_sexual`) | letalidade | R3-01, R4-03, R4-05 | S-FONAR-CNJ, S-SPENCER2020, S-CAMPBELL2003 |
| FONAR Parte I · Bloco I · item 5 | Ciúme excessivo e controle sobre a sua vida (`ciume_controle`) | agravante | R2-02, R3-02, R3-03, R4-04 | S-FONAR-CNJ, S-SPENCER2020, S-CAMPBELL2003 |
| FONAR Parte I · Bloco I · item 6 (frase "se não for minha, não será de mais ninguém") | Ameaça de morte ou frase como "se não for minha, não será de mais ninguém" (`ameaca_morte`) | letalidade | R3-01, R4-02, R4-03, R4-04, R4-05 | S-FONAR-CNJ, S-SPENCER2020, S-CAMPBELL2009 |
| FONAR Parte I · Bloco I · item 6 (perseguiu ou vigiou; telefonemas e mensagens insistentes) | Perseguição, vigilância ou ligações e mensagens insistentes (`perseguicao`) | agravante | R2-02, R3-02, R3-03, R4-04 | S-FONAR-CNJ, S-CAMPBELL2003 |
| FONAR Parte I · Bloco I · item 6 (proibiu visitar familiares ou amigos; proibiu trabalhar ou estudar) | Proibir você de ver família e amigos, trabalhar ou estudar (`isolamento`) | agravante | R2-02, R3-02, R3-03 | S-FONAR-CNJ, S-SPENCER2020 |
| FONAR Parte I · Bloco I · item 6 (impediu acesso a dinheiro, conta bancária ou bens) | Impedir seu acesso a dinheiro, conta bancária ou documentos (`controle_financeiro`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-LMP |
| _complementar (não FONAR)_ | Mexer no seu celular sem permissão, saber sempre onde você está ou controlar suas redes sociais (`monitoramento_digital`) | contextual | — | S-TECHSAFETY, S-FONAR-CNJ |
| FONAR Parte I · Bloco I · item 7 | Ocorrência ou pedido de medida protetiva anterior contra essa pessoa (`registro_anterior`) | contextual | — | S-FONAR-CNJ |
| FONAR Parte I · Bloco I · item 8 | Ameaças ou agressões mais frequentes ou mais graves nos últimos meses (`escalada`) | letalidade | R3-01, R4-03, R4-05 | S-FONAR-CNJ, S-CAMPBELL2009 |
| FONAR Parte I · Bloco II · item 9 | Uso abusivo de álcool ou drogas pela pessoa que agride (`alcool_drogas`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2009 |
| FONAR Parte I · Bloco II · item 10 | Transtorno mental diagnosticado, sem tratamento, da pessoa que agride (`doenca_mental_sem_tratamento`) | agravante | R2-02, R3-03 | S-FONAR-CNJ |
| FONAR Parte I · Bloco II · item 11 | Descumprimento de medida protetiva (`descumpriu_mpu`) | letalidade | R3-01, R4-03, R4-05 | S-FONAR-CNJ, S-LMP |
| FONAR Parte I · Bloco II · item 12 | A pessoa que agride já tentou ou ameaçou se matar (`suicidio_agressor`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2009 |
| FONAR Parte I · Bloco II · item 13 | Desemprego ou dificuldade financeira da pessoa que agride (`dificuldade_financeira_agressor`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2009 |
| FONAR Parte I · Bloco II · item 14 | Acesso a arma de fogo pela pessoa que agride (`acesso_arma`) | letalidade | R3-01, R4-02, R4-03, R4-05 | S-FONAR-CNJ, S-CAMPBELL2003, S-SPENCER2020 |
| FONAR Parte I · Bloco II · item 15 | Ameaças ou agressões contra filhos, familiares, outras pessoas ou animais (`agressao_terceiros`) | agravante | R2-02, R3-03 | S-FONAR-CNJ |
| FONAR Parte I · Bloco III · item 16 | Separação recente ou tentativa de separação (`separacao_recente`) | agravante | R2-02, R3-02, R3-03, R4-04 | S-FONAR-CNJ, S-CAMPBELL2003 |
| FONAR Parte I · Bloco III · item 17 | Ter filhos (`filhos`) | contextual | — | S-FONAR-CNJ |
| FONAR Parte I · Bloco III · item 17.1 | Filhos menores de 18 anos (`filhos_menores`) | contextual | — | S-FONAR-CNJ |
| FONAR Parte I · Bloco III · item 17 (filhos de outro relacionamento) | Filhos de outro relacionamento (`filhos_outro_relacionamento`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2003 |
| FONAR Parte I · Bloco III · item 18 | Conflito sobre guarda, visitas ou pensão dos filhos (`conflito_guarda`) | agravante | R2-02, R3-03 | S-FONAR-CNJ |
| FONAR Parte I · Bloco III · item 19 | Filhos presenciaram a violência (`filhos_presenciaram`) | agravante | R2-02, R3-03 | S-FONAR-CNJ |
| FONAR Parte I · Bloco III · item 20 | Violência durante a gravidez ou logo após o parto (`violencia_gravidez`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2003 |
| FONAR Parte I · Bloco III · item 21 | Aumento da violência por causa de um novo relacionamento seu (`novo_relacionamento_aumento`) | agravante | R2-02, R3-03 | S-FONAR-CNJ, S-CAMPBELL2003 |
| FONAR Parte I · Bloco III · item 22 | Deficiência ou doença que limita sua mobilidade ou autonomia (`deficiencia_vitima`) | vulnerabilidade | — | S-FONAR-CNJ |
| FONAR Parte I · Bloco IV · item 24 | Morar em um lugar que você considera perigoso ou isolado (`local_risco`) | vulnerabilidade | — | S-FONAR-CNJ |
| FONAR Parte I · Bloco IV · item 26 | Dependência financeira da pessoa que agride (`dependencia_financeira`) | vulnerabilidade | — | S-FONAR-CNJ, S-LMP |
| FONAR Parte I · Bloco IV · item 27 | Aceitaria acolhimento temporário, se necessário (`aceita_abrigo`) | contextual | — | S-FONAR-CNJ |
| _complementar (não FONAR)_ | Ter alguém de confiança que pode ajudar (`rede_apoio`) | protecao | — | S-WHO-LIVES, S-CURITIBA |
| _complementar (não FONAR)_ | Ter um lugar seguro para ir, se precisar (`lugar_seguro`) | protecao | — | S-WHO-LIVES |
| _complementar (não FONAR)_ | Você acredita que essa pessoa seria capaz de matar você (`percepcao_risco`) | agravante | R2-02, R3-03, R4-05 | S-CAMPBELL2009 |
| _complementar (não FONAR)_ | Conseguir ir pessoalmente a um serviço de atendimento (`pode_ir_presencial`) | contextual | — | S-PROTEGE |

## 3. Regras experimentais

### R4-01 — Perigo imediato relatado (nível 4)

- **Condição:** `perigo_imediato`
- **Explicação à usuária:** Você contou que pode estar em perigo neste momento.
- **Justificativa técnica:** Definição do nível 4 do PROTEGE (perigo imediato). A orientação emergencial contorna a entrevista.
- **Fontes:** S-PROTEGE
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R4-02 — Arma de fogo acessível junto com ameaça letal (nível 4)

- **Condição:** (`acesso_arma` E (`ameaca_arma` OU `ameaca_morte`))
- **Explicação à usuária:** Essa pessoa tem acesso a arma de fogo e já fez ameaça grave (de morte ou com arma).
- **Justificativa técnica:** Acesso a arma de fogo e ameaça prévia com arma são fatores independentes em análise multivariada (Campbell 2003) e estão entre os mais fortes na meta-análise de Spencer & Stith (2020). A combinação é tratada como perigo muito elevado.
- **Fontes:** S-CAMPBELL2003, S-SPENCER2020, S-FONAR-CNJ
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R4-03 — Acúmulo de fatores de letalidade (nível 4)

- **Condição:** pelo menos 3 de conceitos 'letalidade'
- **Explicação à usuária:** Você relatou três ou mais sinais fortemente associados a violência grave.
- **Justificativa técnica:** Co-ocorrência de três ou mais fatores do grupo de letalidade. Limiar experimental (3), a calibrar com especialistas.
- **Fontes:** S-SPENCER2020, S-GLASS2008, S-CAMPBELL2003, S-FONAR-CNJ
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R4-04 — Separação de parceiro controlador com ameaça letal ou estrangulamento (nível 4)

- **Condição:** (`separacao_recente` E (`ciume_controle` OU `perseguicao`) E (`ameaca_morte` OU `ameaca_arma` OU `estrangulamento`))
- **Explicação à usuária:** Há separação recente, comportamento controlador ou perseguição, e ameaça de morte, ameaça com arma ou tentativa de estrangulamento.
- **Justificativa técnica:** Separação, sobretudo de parceiro controlador, é fator multivariado em Campbell 2003; ameaça e estrangulamento estão entre os mais fortes (Spencer & Stith 2020; Glass 2008).
- **Fontes:** S-CAMPBELL2003, S-SPENCER2020, S-GLASS2008
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R4-05 — Percepção de risco de morte junto com fator de letalidade (nível 4)

- **Condição:** (`percepcao_risco` E qualquer conceito 'letalidade')
- **Explicação à usuária:** Você acredita que essa pessoa seria capaz de matar você, e há pelo menos um sinal de violência grave.
- **Justificativa técnica:** A percepção da vítima é item de instrumentos de avaliação de risco (Danger Assessment). A combinação com fator de letalidade é tratada como perigo muito elevado (decisão experimental).
- **Fontes:** S-CAMPBELL2009
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R3-01 — Fator de letalidade relatado (nível 3)

- **Condição:** qualquer conceito 'letalidade'
- **Explicação à usuária:** Você relatou pelo menos um sinal fortemente associado a violência grave ou feminicídio.
- **Justificativa técnica:** Qualquer fator do grupo de letalidade (arma, estrangulamento, violência sexual, ameaça de morte ou com arma, agressão grave, escalada, descumprimento de medida protetiva).
- **Fontes:** S-SPENCER2020, S-GLASS2008, S-CAMPBELL2003, S-FONAR-CNJ
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R3-02 — Separação de parceiro controlador (nível 3)

- **Condição:** (`separacao_recente` E (`ciume_controle` OU `perseguicao` OU `isolamento`))
- **Explicação à usuária:** Você está se separando ou se separou recentemente de uma pessoa controladora ou que persegue você.
- **Justificativa técnica:** Separação de parceiro controlador é o padrão destacado em Campbell 2003 (análise multivariada).
- **Fontes:** S-CAMPBELL2003, S-SPENCER2020
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R3-03 — Conjunto de fatores agravantes (nível 3)

- **Condição:** pelo menos 3 de conceitos 'agravante'
- **Explicação à usuária:** Você relatou vários fatores que, juntos, aumentam o risco de violência grave.
- **Justificativa técnica:** Definição do nível 3 do PROTEGE ('conjunto de fatores'). Limiar experimental de três agravantes, a calibrar com especialistas.
- **Fontes:** S-PROTEGE, S-FONAR-CNJ
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R2-01 — Violência física ou ameaça relatada (nível 2)

- **Condição:** qualquer conceito 'violencia'
- **Explicação à usuária:** Você relatou agressão física ou ameaça.
- **Justificativa técnica:** Itens 1 e 3 do Bloco I do FONAR: violência presente justifica prevenção estruturada (nível 2 do PROTEGE).
- **Fontes:** S-FONAR-CNJ, S-LMP, S-PROTEGE
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

### R2-02 — Fator agravante relatado (nível 2)

- **Condição:** qualquer conceito 'agravante'
- **Explicação à usuária:** Você relatou pelo menos um fator que aumenta o risco e pede um plano de proteção.
- **Justificativa técnica:** Qualquer fator agravante do FONAR ou da literatura (controle, perseguição, separação, álcool ou drogas, entre outros).
- **Fontes:** S-FONAR-CNJ, S-PROTEGE
- **Status:** rascunho_revisao_especializada_pendente
- **Revisão especializada:** [ ] manter · [ ] ajustar · [ ] remover — comentário:

## 4. Axiomas (consistência lógica)

| Axioma | Se | Então | Nota |
|---|---|---|---|
| AX-01 | `ameaca_arma` = confirmed | `ameaca` = confirmed | Ameaça com arma é uma ameaça. |
| AX-02 | `ameaca_morte` = confirmed | `ameaca` = confirmed | Ameaça de morte é uma ameaça. |
| AX-03 | `ameaca` = denied | `ameaca_arma` = denied | Se nunca houve ameaça, não houve ameaça com arma. |
| AX-04 | `ameaca` = denied | `ameaca_morte` = denied | Se nunca houve ameaça, não houve ameaça de morte. |
| AX-05 | `descumpriu_mpu` = confirmed | `registro_anterior` = confirmed | Descumprir medida protetiva pressupõe pedido anterior. |
| AX-06 | `registro_anterior` = denied | `descumpriu_mpu` = denied | Sem pedido de medida protetiva, não há descumprimento. |
| AX-07 | `filhos_menores` = confirmed | `filhos` = confirmed | Filhos menores implica ter filhos. |
| AX-08 | `filhos_outro_relacionamento` = confirmed | `filhos` = confirmed | Filhos de outro relacionamento implica ter filhos. |
| AX-09 | `conflito_guarda` = confirmed | `filhos` = confirmed | Conflito de guarda implica ter filhos. |
| AX-10 | `filhos_presenciaram` = confirmed | `filhos` = confirmed | Filhos que presenciaram implica ter filhos. |
| AX-11 | `filhos` = denied | `filhos_menores` = denied | Sem filhos, não há filhos menores. |
| AX-12 | `filhos` = denied | `filhos_outro_relacionamento` = denied | Sem filhos, não há filhos de outro relacionamento. |
| AX-13 | `filhos` = denied | `conflito_guarda` = denied | Sem filhos, não há conflito de guarda. |
| AX-14 | `filhos` = denied | `filhos_presenciaram` = denied | Sem filhos, não há filhos que presenciaram. |

## 5. Fontes

| Fonte | Verificação | Nota |
|---|---|---|
| S-PROTEGE — 1º IA Med Challenge 2026 — Documento do Desafio, Trilha 2: Desafio PROTEGE | verificado | Documento oficial fornecido à equipe (hackathon/Desafio 2.pdf). Fonte primária dos quatro níveis, das respostas mínimas e dos canais 180/190. |
| S-EDITAL — [Edital nº 01/2026 — 1º IA Med Challenge](https://hubgoias.org/wp-content/uploads/2026/11/Edital_Final_IA_Med_Hackathon_2026.pdf) | verificado | Arquivo local hackathon/Edital_Final_IA_Med_Hackathon_2026.pdf. |
| S-FONAR-CNJ — [CNJ — Formulário Nacional de Avaliação de Risco (FONAR)](https://www.cnj.jus.br/programas-e-acoes/violencia-contra-a-mulher/formulario-nacional-de-avaliacao-de-risco-fonar/) | referencia_pre_projeto | Fonte [3] do pré-projeto. Os itens usados aqui seguem a estrutura da Parte I (Blocos I–IV); conferir a redação da versão vigente (alteração de 2025) antes de qualquer uso real. |
| S-FONAR-RES — [CNJ/CNMP — Resolução Conjunta nº 5/2020 (institui o FONAR) e alteração do modelo de 2025](https://atos.cnj.jus.br/atos/detalhar/6242) | referencia_pre_projeto | Fonte [4] do pré-projeto. Conferir texto e versão vigente do instrumento. |
| S-FONAR-LEI — [Lei nº 14.149/2021 — institui o Formulário Nacional de Avaliação de Risco](https://www.planalto.gov.br/ccivil_03/_ato2019-2022/2021/lei/l14149.htm) | referencia_pre_projeto | Fonte [15] do pré-projeto. |
| S-FONAR-GUIA — [CNJ — Guia interinstitucional de avaliação de risco para aplicação do FONAR (2025)](https://bibliotecadigital.cnj.jus.br/jspui/handle/123456789/1112) | pendente | Fonte [5] do pré-projeto. Descreve três categorias (moderado, grave, extremo); a íntegra precisa ser reaberta para validar a adaptação aos quatro níveis do PROTEGE. |
| S-LMP — [Lei nº 11.340/2006 — Lei Maria da Penha](https://www.planalto.gov.br/ccivil_03/_ato2004-2006/2006/lei/l11340.htm) | pendente | Texto legal oficial. Dispositivos citados nas ações: formas de violência (art. 7º), pedido de medida protetiva e prazos (arts. 12, 18 e 19), medidas que obrigam o agressor, inclusive armas e alimentos (art. 22), proteção patrimonial (art. 24) e crime de descumprimento (art. 24-A). Conferir a redação compilada vigente. |
| S-LEI-12845 — [Lei nº 12.845/2013 — atendimento obrigatório e integral de pessoas em situação de violência sexual](https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2013/lei/l12845.htm) | pendente | Base da orientação de procurar serviço de saúde após violência sexual. A janela de até 72 horas para profilaxia segue normas técnicas do Ministério da Saúde; revisão clínica pendente. |
| S-LGPD — [Lei nº 13.709/2018 — Lei Geral de Proteção de Dados Pessoais](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709compilado.htm) | referencia_pre_projeto | Fonte [12] do pré-projeto. |
| S-LIGUE180 — [Ministério das Mulheres — Ligue 180, Central de Atendimento à Mulher](https://www.gov.br/mulheres/pt-br/ligue180) | verificado | Página oficial consultada em 2026-12-03: 'A ligação é gratuita e o serviço funciona 24 horas por dia, todos os dias da semana', com WhatsApp (61) 9610-0180. O documento do desafio confirma: o 180 orienta e encaminha à rede; o 190 atende emergências. |
| S-WHO-LIVES — [WHO — Caring for women subjected to violence: a WHO curriculum for training health-care providers (revised edition, 2021)](https://www.who.int/publications/i/item/9789240039803) | referencia_pre_projeto | Fonte [6] do pré-projeto. Referência para o acolhimento LIVES (ouvir, perguntar sobre necessidades, validar, aumentar a segurança, apoiar). |
| S-CAMPBELL2003 — [Risk factors for femicide in abusive relationships: results from a multisite case control study](https://doi.org/10.2105/ajph.93.7.1089) | verificado | Metadados e resumo conferidos no PubMed em 2026-12-03. Fatores multivariados: acesso do agressor a arma de fogo, ameaça prévia com arma, enteado do agressor na casa, separação (sobretudo de parceiro controlador). Bivariados: perseguição, sexo forçado, violência na gravidez. Fatores de incidente: vítima ter saído para outro parceiro. |
| S-GLASS2008 — [Non-fatal strangulation is an important risk factor for homicide of women](https://doi.org/10.1016/j.jemermed.2007.02.065) | verificado | Metadados e resumo conferidos no PubMed em 2026-12-03. Estrangulamento não fatal prévio associado a chances mais de seis vezes maiores de tentativa de homicídio e mais de sete vezes maiores de homicídio consumado (caso-controle). |
| S-SPENCER2020 — [Risk Factors for Male Perpetration and Female Victimization of Intimate Partner Homicide: A Meta-Analysis](https://doi.org/10.1177/1524838018781101) | verificado | Metadados e resumo conferidos no PubMed em 2026-12-03. Fatores mais fortes: acesso direto a arma de fogo, estrangulamento não fatal prévio, estupro prévio da vítima, ameaça prévia com arma, comportamento controlador e ameaças prévias de ferir a vítima. |
| S-CAMPBELL2009 — [The danger assessment: validation of a lethality risk assessment instrument for intimate partner femicide](https://doi.org/10.1177/0886260508317180) | verificado | Metadados e resumo conferidos no PubMed em 2026-12-03. Usado apenas como referência conceitual de itens e de níveis de risco; os pesos do Danger Assessment NÃO são usados no AEGIS. |
| S-REV-2022 — [Risk Assessment Instruments for Intimate Partner Femicide: A Systematic Review](https://doi.org/10.3389/fpsyg.2022.896901) | verificado | Fonte [7] do pré-projeto; conferida no PubMed em 2026-12-03. Não valida a adaptação AEGIS. |
| S-REV-2019 — [The Validity and Reliability of Available Intimate Partner Homicide and Reassault Risk Assessment Tools: A Systematic Review](https://doi.org/10.1177/1524838018821952) | verificado | Fonte [8] do pré-projeto; conferida no PubMed em 2026-12-03. |
| S-CURITIBA — [Feasibility of an Online-Based Safety Decision Aid for Brazilian Women Living with Intimate Partner Violence](https://pmc.ncbi.nlm.nih.gov/articles/PMC9113623/) | referencia_pre_projeto | Fonte [9] do pré-projeto. Estudo de viabilidade no Brasil; não demonstra eficácia do AEGIS. |
| S-TECHSAFETY — [NNEDV Safety Net Project — Technology Safety](https://www.techsafety.org/) | referencia_pre_projeto | Fonte [18] do pré-projeto. Base das orientações sobre celular e registros de ligação. |
| S-SAMU — [SAMU 192 — Serviço de Atendimento Móvel de Urgência](https://www.gov.br/saude/pt-br/composicao/saes/samu-192) | verificado | Página oficial consultada em 2026-12-03: 'O serviço é gratuito, acessado pelo número 192, funciona 24 horas por dia e 07 dias por semana'. |
| S-CVV — [CVV — Centro de Valorização da Vida](https://cvv.org.br/) | verificado | Página oficial consultada em 2026-12-03: apoio emocional gratuito, 24 horas, pelo 188. |

## 6. Exclusões deliberadas

- **FONAR Parte I, Bloco III, item 23 (cor/raça):** Minimização de dados (LGPD art. 6º, III): não altera o nível nem as ações no fluxo autônomo. Relevante para estatística institucional, fora do escopo do MVP.
- **FONAR Parte I, Bloco IV, item 25 (tipo de moradia):** Substituído por perguntas orientadas à ação: 'lugar seguro para ir' e 'aceita acolhimento temporário'.
- **FONAR Parte II (avaliação do profissional):** Preenchida por profissional da rede; fora do fluxo autônomo da mulher. O modo profissional demonstrativo exibe a trilha técnica, mas não substitui essa parte.

