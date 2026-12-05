# ROSA — Rede de Orientação e Suporte Antiviolência · Desafio PROTEGE (1º IA Med Challenge 2026)

> **ROSA** é o nome do produto (antes AEGIS). Um nome comum e discreto no celular dela; o significado diz o que é:
> **R**ede de **O**rientação e **S**uporte **A**ntiviolência à mulher. No código, o pacote e os módulos técnicos
> continuam com os nomes internos (`backend/aegis`, CORE, PRISM, SHIELD…).

Ecossistema de **apoio** à avaliação e à resposta ao risco de violência grave e feminicídio. Entrevista acolhedora e adaptativa,
inferência neuro-simbólica sobre o **FONAR**, exatamente **quatro níveis**, ações específicas por nível, rede de proteção de
Goiânia verificada e privacidade por concepção.

> **Protótipo de pesquisa com dados fictícios.** Não usar em situação real. Não substitui profissionais, o FONAR oficial nem
> decisões judiciais. Em emergência, ligue **190**; para orientação, **180**.

## Ideia central

A IA **não prevê mortes**. O modelo de linguagem só *propõe* fatos a partir do relato; a mulher confirma; regras
determinísticas, versionadas e rastreáveis decidem o nível; um verificador independente (SHIELD) aprova cada resposta antes
da tela. A emergência (190) contorna tudo e funciona até sem servidor.

```
Relato (botões ou texto livre)
  → FORTRESS  remove identificadores · sessão cifrada só na memória do navegador
  → PRISM     extrai candidatos (LLM aberto + modelo próprio, evidência literal) · próxima pergunta ou lista por valor de informação
  → afeto     sinais de medo, culpa, autolesão… só para acolhimento (CVV 188); nunca entram no risco
  → SENTINEL  aplica o evento ao estado (antes/depois, origem)
  → CORE      lógica de Kleene: nível, intervalo [mínimo, máximo], suficiência, trilha regra→conceito→fonte
  → SAFEGRAPH necessidades → serviços verificados (cobertura de conjuntos exata) + ações do catálogo
  → PANORAMA  análise completa: contexto em 8 eixos, conexões entre eixos, direitos por vínculo, "o que mudou"
  → SHIELD    13 invariantes; qualquer falha → visão segura com canais oficiais
```

## Módulos (pré-projeto, seções 10–17)

| Eixo | O que está implementado | Onde |
|---|---|---|
| **CORE** (P0) | Regras sem negação (monotônicas por construção), lógica de três valores, intervalo de nível, suficiência separada, axiomas e conflitos, explicação em linguagem simples | [backend/aegis/core/](backend/aegis/core/) |
| **PRISM** (P0) | Primeira pergunta = perigo imediato; seleção por `argmax[w·I + w·R − w·B − w·T]` com **I exato** sobre as regras; **listas de marcação** para fatores contextuais (informação exata pelos extremos; fatores graves sempre um a um); extração **híbrida**: LLM em esquema JSON estrito + **modelo próprio** (funciona sem LLM); texto livre lido **como resposta à pergunta em tela** (dúvida, erro de digitação e resposta incompleta nunca travam: a pergunta não se repete, o que ficou em aberto volta no máximo como confirmação curta no final) e **leitura do conjunto** das respostas antes do parecer; detector de emergência sem LLM, com escopo de negação e dúvida | [backend/aegis/prism/](backend/aegis/prism/), [backend/aegis/ml/](backend/aegis/ml/) |
| **Acolhimento** (LIVES) | Seis sinais afetivos (autolesão, medo, culpa, ambivalência, desesperança, angústia) por léxico de categorias clínicas ∪ modelo próprio ∪ LLM; cartão de apoio e CVV 188 quando há sinal de autolesão. **Nunca** entra no CORE, no risco ou no resumo | [backend/aegis/affect/](backend/aegis/affect/) |
| **PANORAMA** | Triagem pergunta **quem é essa pessoa** (tira da entrevista o que não se aplica); na análise completa ela pode **contar mais em 8 eixos** (60 variáveis com papel declarado: nível, enquadramento legal, plano, compreensão). Contexto entra no mesmo CORE como átomos positivos (regras de contexto com fonte; **nunca eleva sozinho**), 12 **conexões** entre eixos, **direitos por vínculo** conferidos no texto oficial, ecomapa sem nomes, plano em dois caminhos (ficar com segurança / se afastar com segurança) e relatório **"o que mudou"** a cada detalhe | [backend/aegis/panorama/](backend/aegis/panorama/), [knowledge/context.json](knowledge/context.json), [docs/panorama_variaveis.md](docs/panorama_variaveis.md) |
| **REDE** | Análise em **abas** (Agora, Entender, Agir, Rede de apoio, Contar mais); conteúdo técnico (fontes, regras, cenários, limites) recolhido em "Como isso funciona (para profissionais)". **Rede de apoio sem dados**: minha rede (no aparelho), vozes ilustrativas e ponte para serviços verificados; nada guardado, nenhuma conversa entre usuárias. D22: pessoa de reserva, envio pelo SMS/WhatsApp do próprio aparelho, palavra-código montada, combinado de horário, roteiros "como contar para alguém" e **mitos e verdades** com base legal | [docs/rede_apoio.md](docs/rede_apoio.md), [knowledge/community.json](knowledge/community.json), [src/components/citizen/rede/](src/components/citizen/rede/) |
| **MAPA** | Serviços no mapa (MapLibre): Brasil inteiro como base e **504 unidades públicas de Goiás** de fontes oficiais (CNES/DATASUS, Censo SUAS, Polícia Civil, Defensoria, prefeituras). Delegacia da Mulher, Defensoria, CREAS, UPA, pronto-socorro SUS e atendimento à violência sexual; "mais perto" quando a cidade não tem o serviço; aviso de urgência (192, 72 horas). Mapa-base do IBGE servido pelo próprio AEGIS: nenhum pedido externo, a menos que ela ligue "Mostrar ruas" | [src/components/mapa/](src/components/mapa/), [knowledge/geo/](knowledge/geo/), [backend/aegis/geo/](backend/aegis/geo/) |
| **COFRE** | Opcional e só no aparelho: diário de acontecimentos com fotos, plano de rede salvo, **disfarce "Caderno de Receitas"** (a senha digitada na busca abre o AEGIS) e cópia sem internet. Cifrado no navegador (PBKDF2 → AES-GCM), tranca em 5 minutos, "Apagar tudo deste aparelho" | [src/lib/vault.ts](src/lib/vault.ts), [src/components/vault/](src/components/vault/) |
| **RODA** | Laboratório da fase 2 da rede de apoio no console: convite de uso único (só hash), apelido gerado, sala fechada sem mediadora, filtro de saída (identificadores bloqueados com sugestão limpa; crise e conselho arriscado retidos), apagar tudo, retenção só em memória. Dados fictícios, fora da jornada | [backend/aegis/roda/](backend/aegis/roda/), [src/components/demo/RodaPanel.tsx](src/components/demo/RodaPanel.tsx) |
| **SHIELD** (P0) | Léxico de segurança (confronto, culpa, falsa precisão), 13 invariantes de execução com falha segura (INV-15 recalcula a análise completa de forma independente), **10 propriedades provadas com Z3** (P9–P10: contexto só acrescenta e nunca eleva o nível sozinho) | [backend/aegis/shield/](backend/aegis/shield/) |
| **FORTRESS** (P0) | Sessão sem estado no servidor, token AES-256-GCM com expiração de 15 min, remoção de identificadores antes do LLM, cabeçalhos de segurança, logs sem conteúdo, limite de taxa com IP em hash | [backend/aegis/fortress/](backend/aegis/fortress/) |
| **SAFEGRAPH** (P0) | Necessidades declarativas, cobertura de conjuntos exata (validada contra OR-Tools CP-SAT), barreira presencial, **"aberto agora" pelo horário publicado** (fechados perdem prioridade no nível ≥ 3), lacunas explícitas, **catálogo de Goiânia verificado em fontes oficiais** (inclui CVV 188, 180 em Libras, Disque 100 e as delegacias da pessoa idosa e da criança e do adolescente) | [backend/aegis/safegraph/](backend/aegis/safegraph/), [knowledge/services.json](knowledge/services.json) |
| **SYNTHSAFE** (P0) | 40 casos-base, gerador de paráfrases, experimentos E1–E8 (telas, inferência, segurança, ações, horário, privacidade, extração por LLM/modelo/híbrida, afeto, sensibilidade de limiares, respostas escritas a perguntas específicas), treino dos modelos próprios, relatório reprodutível | [synthsafe/](synthsafe/) |
| **SENTINEL** (P1) | Estado por eventos, linha do tempo, 4 trajetórias sintéticas (escalada, replanejamento, correção, informação incompleta) | [backend/aegis/sentinel/](backend/aegis/sentinel/) |
| **ORCHESTRA** (P1) | Ciclo de encaminhamento (recomendado → autorizado → recebido → concluído; indisponível/pendente/cancelado → replanejar) e simulação SimPy da rede | [backend/aegis/orchestra/](backend/aegis/orchestra/) |

Interfaces: **jornada da mulher** (`/`, PWA móvel), **diretório de ajuda** (`/ajuda`) e **console técnico** para a banca
(`/demo`: caso técnico com contrafactuais, extração com origem e sinais afetivos, trajetórias, gestor, laboratório, base de
conhecimento).

Na jornada da mulher: indicador de etapas (Segurança · Sua situação · Seu plano), listas de marcação com "Nenhuma dessas" e
"Prefiro não responder", cartão de acolhimento, resultado em **duas camadas** (resumo discreto com o nível, o que mais pesou e as ações imediatas; **análise completa**
opcional: história em poucas palavras, oito eixos para **contar mais** no próprio ritmo, formas de violência com "isso tem
nome", mapa de pessoas, constelação de conexões, medidor e regras com o porquê, cenários "e se", evolução, o que joga a
favor dela, direitos e plano em dois caminhos — cada detalhe é recalculado na hora e o painel mostra **o que mudou**),
plano em lista de marcar (só na memória da tela), serviços com selo de horário e botões de ligar/WhatsApp, tela **"Para mostrar no atendimento"** (respostas
organizadas pelos blocos do FONAR, sem baixar nem enviar nada), ajuste de tamanho do texto e leitura em voz alta opcional
(desligada por padrão, com aviso). Saída rápida sempre visível; nada é guardado no navegador.

## Resultados medidos (SYNTHSAFE, dados sintéticos)

Relatório completo: [synthsafe/reports/latest.md](synthsafe/reports/latest.md).

| Meta do pré-projeto (seção 29) | Resultado |
|---|---|
| Confronto, contatos inventados e violações que chegam à tela = 0 | **0** de 360 falhas injetadas (100% bloqueadas pelo SHIELD) |
| Redução de perguntas ≥ 20% sem perda de conclusão | **−58,9% de telas** com listas de marcação (−32,5% só com perguntas individuais; −64,9% com texto livre), mesma conclusão do formulário completo em **100%** dos casos |
| Informação desconhecida convertida em negativa = 0 | **0** (e provado formalmente com Z3) |
| Justificativas rastreáveis = 100% | **100%** |
| Consistência da extração entre paráfrases ≥ 95% | **94,9%** na rodada anterior (78 relatos) — meta não atingida por 0,1 ponto; não remedida com o prompt atual (uma variação por caso, por causa da cota diária) |

Extração com `gpt-oss-120b` e o prompt da rodada 2, antes da D16 (fatos + sinais afetivos na mesma chamada; 39 relatos sintéticos com
paráfrases e ruído): precisão **96,5%**, revocação **90,2%**, negações corretas **5/5**, nenhum erro de chamada, mediana
de 0,89 s. Na rodada anterior (prompt só com fatos, base anterior, 78 relatos): 98,3% e 96,7%. A queda de revocação pode
vir da tarefa extra no prompt, das mudanças da base ou da amostra menor; separar os efeitos exige mais cota do LLM. Fatos
logicamente implicados pela frase (ex.: "filhos pequenos" ⇒ "tem filhos") não contam como erro. Nenhum candidato vira fato
sem confirmação da usuária, e o nível vem só de regras. Sem LLM, o modelo próprio sozinho tem precisão de 92,1% e revocação
de 57,4% (E2d); com o LLM no ar, o modo híbrido não acrescentou candidatos (só confirmou 8 que o LLM também achou), ou seja,
o valor do modelo próprio é ser a rede de segurança quando o LLM falha.

Sinais afetivos (E6, teste escrito por anotador independente e usado uma única vez, 150 frases): a combinação de produção
(léxico + modelo próprio + LLM) detecta **26 de 35** expressões de autolesão (74%), com precisão de 84%; sem LLM, 20 de 35
(57%). O LLM sozinho (`gpt-oss-20b`, modelo de contingência) não deu nenhum falso alarme nas 42 frases-armadilha, mas
perde mais sinais. A primeira medição, antes da correção, era 0 de 6. Detalhes, protocolo e limites em
[docs/modelos.md](docs/modelos.md).

Horário (E4b, 23h de sexta): em 19 planos de nível ≥ 3, todos têm canal aberto e o primeiro serviço sugerido está aberto;
os 17 serviços fechados aparecem depois, sempre com a próxima abertura.

Esses números são computacionais. **Não** equivalem a sensibilidade, especificidade ou prevenção de feminicídio.

## Como rodar localmente

Pré-requisitos: Python 3.11+ e Node.js 20+.

```bash
# 1. Backend
python -m venv .venv
.venv/Scripts/pip install -e "backend[dev,formal,optim]"      # Linux/macOS: .venv/bin/pip
cp .env.example .env                                         # coloque GROQ_API_KEY (opcional) e SESSION_SECRET
.venv/Scripts/python -m uvicorn --app-dir backend aegis.api.app:create_app --factory --port 8000

# 2. Frontend (outro terminal) — o Next.js encaminha /api para o backend local
npm install
npm run dev                                                  # http://localhost:3000  ·  console: /demo
```

Sem `GROQ_API_KEY` tudo funciona: o texto livre usa só o modelo próprio (menos revocação) e o fluxo por botões é completo.

### Testes e laboratório

```bash
cd backend && ../.venv/Scripts/python -m pytest              # 339 testes: unidade, propriedades, API, afeto, texto livre, painel, PANORAMA, REDE, RODA, mapa e mitos, prova formal
cd .. && .venv/Scripts/python -m synthsafe.run               # E1–E7 locais + Z3 → synthsafe/reports/latest.{json,md}
.venv/Scripts/python -m synthsafe.run --llm --variants 1     # + E2b/E2e com o LLM real (cache; espera a cota diária)
.venv/Scripts/python -m synthsafe.e6_llm                     # E6 com LLM (sinais afetivos no teste v2; processo próprio)
.venv/Scripts/python -m synthsafe.free_answers --set dev      # E8 sem LLM (respostas escritas; --set test --llm = uso único)
.venv/Scripts/python -m synthsafe.ml.generate_data           # frases sintéticas de treino (usa a cota do LLM)
.venv/Scripts/python -m synthsafe.ml.train                   # treina e exporta os modelos próprios
.venv/Scripts/python -m aegis.knowledge.report > docs/mapa_fonar_regras.md   # mapa para revisão especializada
npm run build                                                 # checagem de tipos + build de produção
```

## Deploy no Vercel

1. Importe o repositório no Vercel (framework detectado: Next.js; a função Python é `api/index.py`, e o
   [vercel.json](vercel.json) roteia `/api/*` para ela e inclui `backend/`, `knowledge/` e as fixtures no pacote da função).
2. Configure as variáveis: `GROQ_API_KEY`, `SESSION_SECRET` (obrigatório: `python -c "import secrets; print(secrets.token_urlsafe(48))"`),
   `DEMO_ACCESS_CODE` (código do console da banca).
3. Faça o deploy. Verifique `https://<projeto>.vercel.app/api/health`.

Em produção a documentação interativa da API fica desligada e o console `/demo` exige o código de acesso.
Limites do plano gratuito do Groq medidos, por modelo: 1.000 requisições/dia, 8.000 tokens/min e **200.000 tokens/dia**
(cerca de 80 extrações completas por dia no 120b). O cliente faz failover para `gpt-oss-20b`; sem LLM, o texto livre usa o
modelo próprio e a jornada segue por botões.

## Estrutura

```
api/index.py           função Python do Vercel (importa backend/aegis)
backend/aegis/         pacote Python: contratos, CORE, PRISM, SENTINEL, SAFEGRAPH, PANORAMA, SHIELD, FORTRESS, ORCHESTRA, API
backend/tests/         testes (pytest + Hypothesis + Z3)
knowledge/             base de conhecimento versionada (FONAR, regras, ações, serviços, textos, políticas)
synthsafe/             laboratório isolado: fixtures sintéticas, experimentos e relatórios
src/                   interface Next.js (jornada da mulher, ajuda, console técnico)
docs/                  matriz de requisitos, componentes declarados, decisões técnicas, mapa FONAR
```

## Documentação

- [docs/matriz_requisitos.md](docs/matriz_requisitos.md): R01–R08 do PROTEGE, T01–T12 do pré-projeto e critérios do edital, com evidência
- [docs/componentes_declarados.md](docs/componentes_declarados.md): declaração exigida pelo edital (item 12)
- [docs/decisoes_tecnicas.md](docs/decisoes_tecnicas.md): decisões de arquitetura e desvios do pré-projeto
- [docs/panorama_variaveis.md](docs/panorama_variaveis.md): matriz das variáveis de contexto, átomos, regras de contexto, conexões e direitos (gerada da base)
- [docs/rede_apoio.md](docs/rede_apoio.md): especificação da rede de apoio (D20/D21): princípios, fase 1, laboratório da fase 2, LGPD e Marco Civil
- [docs/mapa_fonar_regras.md](docs/mapa_fonar_regras.md): mapa FONAR → conceito → regra → fonte, com campos para revisão
- [docs/modelos.md](docs/modelos.md): cartões dos modelos próprios, dados de treino e protocolo de avaliação

## Limitações declaradas

- As regras dos quatro níveis são **hipótese experimental** da equipe, sem revisão especializada concluída e sem validação clínica.
  As três regras de contexto (pessoa idosa, dependência de cuidados, adolescente) são propostas para revisão; as conexões
  entre eixos explicam e orientam o plano, mas não são instrumento validado.
- Os direitos mostrados são informação geral conferida no texto oficial em 04/12/2026, não aconselhamento jurídico.
- A referência dos casos sintéticos foi escrita por quem conhece as regras: a concordância do CORE é teste de regressão.
- O catálogo de Goiânia foi conferido em páginas oficiais em 03/12/2026; há divergências registradas e serviços pendentes
  (CREAS, Cora Coralina, Batalhão Maria da Penha). A Casa da Mulher Brasileira de Goiânia ainda não está em funcionamento.
- O texto livre usa API externa (Groq) e só deve receber dados sintéticos no MVP; o modelo próprio já roda localmente, mas
  com revocação menor que a do LLM.
- A anonimização reconhece prenomes de uma lista e nomes após marcadores ("se chama…"); nomes raros sem marcador podem passar.
- Os sinais afetivos deixam passar parte das expressões de autolesão (no teste independente, cerca de 1 em 4 com o LLM e
  4 em 10 sem ele); por isso CVV 188 e 192 ficam sempre na página de ajuda. Os conjuntos de avaliação são sintéticos ou
  escritos à mão.
