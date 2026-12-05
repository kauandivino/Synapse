# Decisões técnicas

Registro das escolhas de implementação em relação ao pré-projeto (v1.0). Formato curto: decisão, motivo, consequência.

## D1 — O LLM só extrai; regras decidem

**Decisão.** O modelo de linguagem produz candidatos (`concept_id`, status, evidência). Um candidato só vira fato depois da
confirmação da usuária. O nível vem de regras determinísticas.
**Motivo.** Pré-projeto, eixo 01: "o modelo neural propõe fatos; apenas o núcleo estruturado aplica regras versionadas".
**Consequência.** Mesmos fatos confirmados ⇒ mesmo nível, sempre. A variabilidade do LLM (medida no E2b) afeta só quantas
perguntas sobram, nunca a decisão.

## D2 — Lógica de três valores com gramática sem negação

**Decisão.** Condições aceitam apenas `all`, `any` e `at_least` sobre fatos confirmados. A avaliação de Kleene dá um
intervalo [mínimo garantido, máximo possível].
**Motivo.** Garante por construção que confirmar risco nunca reduz o nível e que "não sei" nunca vira "não". Permite medir a
suficiência sem probabilidades inventadas.
**Consequência.** Suficiência: `adequada` quando mínimo = máximo; `parcial` quando já há nível ≥ 2 mas poderia subir;
`insuficiente` (nível nulo, "avaliação incompleta") quando nada foi confirmado e ainda há fatores possíveis. Propriedades
provadas com Z3 sobre todas as 3^27 valorações.

## D3 — Valor de informação exato no PRISM

**Decisão.** `I(q)` = quanto a resposta pode estreitar o intervalo, mais um termo de potencial para regras ainda
indeterminadas. Calculado avaliando a base de regras com a hipótese "sim" e "não".
**Motivo.** O pré-projeto previa valores heurísticos para `I`; o cálculo exato é barato (10 regras) e explicável.
**Consequência.** O PRISM para apenas quando nenhuma resposta restante muda o nível. Resultado medido (E1): mesma conclusão
do formulário completo em 100% dos casos, com 32,5% menos telas só com perguntas individuais e 58,9% menos com as listas de
marcação (D12).

## D4 — Sessão sem estado no servidor, cifrada no cliente

**Decisão.** O estado viaja como token AES-256-GCM, mantido só na memória da página.
**Motivo.** Funções serverless (Vercel) não garantem memória entre requisições, e não guardar relatos no servidor é a
forma mais forte de minimização.
**Consequência.** Adulteração é detectada, a expiração por inatividade é verificada no servidor e a saída rápida apaga tudo.
`SESSION_SECRET` precisa ser igual em todas as instâncias.

## D5 — JSON + Pydantic no lugar de RDFLib/NetworkX no caminho principal

**Decisão.** A base de conhecimento é JSON validado por esquemas estritos, com verificação de integridade na carga.
**Motivo.** Mesma rastreabilidade, menos dependências e menor latência no serverless. O grafo necessidade × serviço usa
estruturas nativas.
**Consequência.** Exportação para JSON-LD/RDF fica como evolução, sem impacto na arquitetura.

## D6 — Solucionador exato próprio, validado contra OR-Tools

**Decisão.** A cobertura de conjuntos usa enumeração exata (K ≤ 3 serviços, dezenas de candidatos). O CP-SAT do OR-Tools
fica no laboratório para provar a otimalidade.
**Motivo.** O OR-Tools pesa dezenas de MB na função serverless; a instância municipal é pequena.
**Consequência.** Testes comparam os dois em instâncias aleatórias e contra força bruta.

## D7 — SHIELD em três camadas

**Decisão.** (1) Na carga, todo texto do catálogo passa pelo léxico de segurança; (2) em execução, 12 invariantes verificam
cada resposta com falha segura; (3) offline, o Z3 prova propriedades da base de regras.
**Motivo.** O pré-projeto exige que "a segurança não dependa apenas de instruções ao LLM".
**Consequência.** O SYNTHSAFE encontrou um caso em que uma resposta adulterada derrubava o verificador; corrigido para que
qualquer erro de verificação bloqueie a resposta.

## D8 — Catálogo de serviços conservador

**Decisão.** Só entram serviços com dados consistentes em fontes oficiais; divergências ficam registradas na nota de
verificação e o serviço fica "pendente" (não exibido).
**Motivo.** "Nenhum contato inventado" (pré-projeto, eixo 04). Uma necessidade sem serviço vira lacuna explícita com
encaminhamento ao 180.
**Consequência.** CREAS, Centro Cora Coralina e linha direta do Batalhão Maria da Penha aguardam confirmação por telefone.

## D9 — Emergência fora do caminho da IA

**Decisão.** Canais 190/180/192 e passos de emergência estão embutidos na interface; o botão "Ajuda agora" não chama o
servidor; o detector de sinais de emergência no texto não usa LLM.
**Motivo.** Requisito T03: a IA não pode ser requisito para pedir socorro.

## D10 — LLM aberto e trocável

**Decisão.** Cliente compatível com a API da OpenAI, configurado por variáveis de ambiente; padrão Groq com `gpt-oss-120b`
e failover para `gpt-oss-20b`.
**Motivo.** Gratuito e sem cartão no hackathon; na VPS pós-evento, o mesmo código aponta para vLLM/Ollama local, sem envio
de relatos a terceiros.

## D11 — Sinais afetivos só para acolhimento

**Decisão.** O texto livre também passa por um detector de seis sinais afetivos (autolesão, medo, culpa, ambivalência,
desesperança, angústia): léxico por categorias clínicas ∪ modelo próprio ∪ LLM (na mesma chamada da extração, com evidência
literal). O sinal de maior prioridade escolhe um cartão de acolhimento; autolesão acrescenta o CVV 188 e o 192 à barra de ajuda.
**Motivo.** O pré-projeto prevê acolhimento no modelo LIVES. Mulheres em situação de violência relatam medo, culpa e ideação
suicida com frequência, e responder a isso é cuidado em saúde. Usar emoção como fator de risco, porém, puniria quem se expressa
mais (ou menos) e misturaria acolhimento com avaliação.
**Consequência.** Os sinais nunca entram no CORE, não pontuam risco nem credibilidade, não aparecem no resumo para a
profissional e só existem dentro do token cifrado da sessão, que some ao sair. Teste automático: o mesmo caso, com e sem frase de autolesão, tem o mesmo nível e os
mesmos fatores decisivos. Como o erro mais caro é deixar passar autolesão, a detecção é por união (um falso alarme custa um
cartão de apoio a mais). Limites medidos no E6 e em [modelos.md](modelos.md).

## D12 — Listas de marcação com informação exata

**Decisão.** Fatores contextuais e agravantes podem ser perguntados juntos numa lista de marcação ("marque as que
aconteceram"), com "Nenhuma dessas" e "Prefiro não responder". O valor de informação da lista é calculado exatamente pelos
dois extremos (todas marcadas × nenhuma marcada).
**Motivo.** Menos telas para quem está com pressa ou com medo, sem perder conclusão.
**Consequência.** Item não marcado vira "não", como num formulário em papel. Por isso fatores graves (arma, estrangulamento,
ameaça de morte, perigo imediato) **nunca** entram em lista: são sempre perguntados um a um, com "não sei". "Prefiro não
responder" marca todos os itens como recusados. A origem "lista de marcação" aparece no resumo para a profissional.

## D13 — Modelos próprios servidos em Python puro

**Decisão.** Três classificadores lineares (conceito, polaridade, afeto) treinados com scikit-learn sobre frases sintéticas e
exportados para JSON podado; a inferência reimplementa TF-IDF e regressão logística em Python puro.
**Motivo.** Funcionar sem o LLM (fora do ar, sem chave ou sem cota), sem enviar texto a terceiros e sem levar o scikit-learn
para a função serverless. Cada peso é auditável.
**Consequência.** No modo híbrido o modelo local só acrescenta candidatos com confiança ≥ 0,85; sozinho, tem precisão alta e
revocação baixa (E2d). Cartões de modelo, dados e limites em [modelos.md](modelos.md).

## D14 — Protocolo de avaliação com conjunto de teste de uso único

**Decisão.** Conjuntos escritos à mão separados em desenvolvimento e teste. Quando um conjunto de teste é inspecionado, sua
primeira medição fica registrada e ele passa a ser desenvolvimento. O teste final do afeto foi escrito por um anotador
independente (agente sem acesso ao léxico, ao modelo e aos dados) e é usado uma única vez. No laboratório, o LLM é medido
sem failover (só o modelo principal).
**Motivo.** A primeira medição mostrou que o léxico afetivo original estava ajustado às frases de desenvolvimento (revocação
de 21% em frases novas e 0/6 em autolesão). Sem esse protocolo, o número publicado seria otimista.
**Consequência.** Os relatórios mostram a primeira medição e o teste independente lado a lado.

## D15 — "Aberto agora" só com horário publicado

**Decisão.** Serviços com horário publicado recebem selo "Aberto agora" ou "Fechado · abre às…" (horário de Brasília);
serviços sem horário publicado ficam "Horário não confirmado" e nunca aparecem como abertos. No nível ≥ 3, serviço fechado
custa mais na otimização, e a lista vem ordenada: aberto → não confirmado → fechado.
**Motivo.** À noite, indicar um serviço fechado como primeira opção pode custar tempo numa situação crítica.
**Consequência.** No E4b (23h de sexta), todo plano de nível ≥ 3 tem um canal aberto e o primeiro serviço sugerido está
aberto; serviços fechados ainda aparecem quando cobrem necessidade que nenhum aberto cobre, sempre com a próxima abertura.
Feriados não são considerados (declarado).

## D16 — Texto livre nunca trava a conversa; o parecer considera o conjunto das respostas

**Decisão.** Quando ela escreve em vez de tocar numa opção:
1. o texto é lido **como resposta à pergunta em tela** (a pergunta vai no prompt; o LLM devolve sim · não · não sei ·
   sem resposta, com evidência). Sem LLM, regras conservadoras e o modelo próprio (com piso menor para o conceito da
   pergunta) fazem a leitura; na pergunta de perigo, os exemplos da própria pergunta ("pode chegar a qualquer momento")
   valem como "sim" para ela confirmar;
2. "sim"/"não" viram **"Sua resposta"** para ela confirmar; "não sei" é anotado como desconhecido; o que não respondeu
   fica numa fila para o final. **A pergunta em tela nunca é repetida em seguida**;
3. antes do resultado, uma **leitura do conjunto** (uma chamada ao LLM, se houver duas ou mais respostas escritas)
   propõe fatos que nenhuma resposta isolada afirmava, com trechos de respostas diferentes; depois, no máximo três
   **confirmações curtas** dos pontos em aberto, só se ainda puderem mudar o nível, mostrando o que ela escreveu;
4. robustez a texto real: evidência alinhada ao texto original com tolerância a erro de digitação (o trecho exibido é o
   dela, nunca o reescrito pelo modelo; reescrita que troca a polaridade é rejeitada); detector de emergência com escopo
   de negação e de dúvida ("não sei se estou em perigo" mantém o 190 à vista, não vira emergência nem trava).

**Salvaguardas.** Dúvida nunca vira "não" ("acho que não" é "não sei"); na pergunta de perigo, um "não" que convive com
sinal de perigo no texto vira "não sei"; fato implícito ou do conjunto **só afirma**, nunca nega (preserva a
monotonicidade provada e o "desconhecido nunca vira negativa"); nada vira fato sem a confirmação dela. As respostas
escritas ficam, anonimizadas e limitadas (8 × 600 caracteres), só no token cifrado da sessão, para a leitura do conjunto.
**Motivo.** Um teste real com a frase "não sei se estou em perigo extamente, mas essa pessoa pode chegar a qualquer
momento…" fez a primeira pergunta voltar: o detector leu "estou em perigo" sem a dúvida, a evidência do LLM foi rejeitada
por causa da correção do erro de digitação, "incerto" sempre virava pergunta imediata e a primeira pergunta só saía da fila
com resposta explícita. Quem trava na primeira pergunta abandona a ferramenta.
**Atualização.** A leitura do conjunto (item 3) está **desligada** (`RECONCILE_ENABLED = False`): no teste independente do E8 recuperou 1 de 15 fatos implícitos e propôs 28 itens fora do rótulo. As confirmações curtas no final continuam ativas.
**Consequência.** E8 do SYNTHSAFE mede a leitura das respostas escritas, o "não" indevido (meta 0), a repetição imediata
da pergunta (meta 0) e a leitura do conjunto, num conjunto de teste escrito por anotador independente e usado uma vez.

## D17 — Tela final em duas camadas: resumo discreto e análise completa opcional

**Decisão.** A primeira camada mostra só o nível nos termos do edital, o que mais pesou em uma linha, as ações imediatas
(com o botão de ligar à vista e o "como fazer" recolhido) e o convite para a análise completa. A segunda camada, aberta só
se ela quiser e com aviso para abrir em lugar seguro, é um painel visual: medidor dos 4 níveis com a faixa possível,
indicadores, rosca das respostas, diagrama respostas → regras do FONAR → nível (regras aplicadas, que ainda podem se
aplicar e descartadas), pontos de atenção por tipo, cenários "e se" (contrafactuais e perguntas em aberto), evolução do
nível durante a conversa, cobertura de cada necessidade pelos serviços (aberto agora/fechado), plano como lista de marcar,
revisão e correção das respostas, fontes.
**Motivo.** A tela final anterior tinha muito texto e repetição; quem pode estar sendo vigiada precisa do essencial em
segundos, e quem está segura merece entender o próprio caso por completo.
**Salvaguardas.** O painel só reorganiza o que o CORE, o SAFEGRAPH e o SENTINEL já calcularam; os novos textos passam pelo
SHIELD; nenhum percentual de risco; cores de nível sóbrias (vermelho só no 190); nada é salvo — as marcações do plano vivem
na memória da tela. Necessidade sem serviço aparece como lacuna, nunca escondida (teste).

## D18 — Identidade visual: paleta ameixa, mosaico e gráficos do painel

**Decisão.** Paleta ameixa · lilás · rosa · pervinca · creme; títulos em Barlow Condensed caixa alta, texto em Barlow,
rótulos em IBM Plex Mono (auto-hospedadas pelo `next/font`: o navegador não faz pedido ao Google). Ornamentos em mosaico
de blocos com desenhos em traço e um perfil estilizado em recorte, todos em SVG próprio. O painel completo usa Recharts
(rosca, barras, linha do tempo com faixa) e Motion (medidor com ponteiro, entradas suaves), carregados sob demanda.
**Motivo.** Estética mais acolhedora e contemporânea, alinhada à referência visual escolhida pela equipe.
**Salvaguardas.** Sem fotos de pessoas reais (retratar alguém identificável num contexto de violência doméstica seria
sensível, e licenças como a do Pexels vetam esse uso); nenhuma palavra ou imagem de violência nas telas da jornada (a
pessoa pode estar sendo vigiada); vermelho só no 190; animações desligadas quando o sistema pede menos movimento; "Sair
rápido" sempre visível em telas estreitas; E5 (privacidade da interface) segue com 6/6 verificações.

## D19 — PANORAMA: parecer rápido na triagem, panorama completo com contexto na análise

**Decisão.** A triagem continua curta e discreta, com uma única pergunta nova logo após a de perigo imediato:
**quem é essa pessoa** (parceiro atual, ex, família, alguém da mesma casa, conhecido, desconhecido ou "prefiro não dizer").
Na análise completa, ela pode **contar mais em oito eixos**: quem é essa pessoa, o que acontece, o tempo, a convivência,
as pessoas à volta, como ela está, recursos e o momento dela. São 60 variáveis no total. A matriz completa, gerada da
base, está em [panorama_variaveis.md](panorama_variaveis.md).

Cada variável declara o seu **papel**:
- **N**, pode mudar o nível, mas só por regra com fonte;
- **E**, enquadramento legal;
- **P**, plano;
- **C**, compreensão e tom.

Os 37 fatores do FONAR (exceto perigo imediato) também podem ser respondidos no aprofundamento, pelo mesmo caminho de
fatos do CORE.

**Motivo.** Ser agredida por um namorado, pelo filho ou pelo chefe são situações diferentes. Mudam as leis que valem, os
serviços indicados, o que dificulta sair e até quais perguntas fazem sentido. Muitas mulheres nem reconhecem o que vivem
como violência: o painel nomeia comportamentos, não pessoas, e diz "isso tem nome" com a base legal.

**Como o nível se atualiza.**
- **Mesmo motor.** Respostas de contexto viram átomos de três valores: confirmado, negado ou desconhecido. Recusa e
  omissão nunca viram "não".
- **"Não se aplica" por axioma declarado.** Se o vínculo não é afetivo, separação, disputa de guarda e "filhos de outro
  relacionamento" deixam de se aplicar. A triagem fica mais curta e a faixa possível estreita. Um "sim" explícito nunca é
  derrubado: vira conflito e aparece em "o que mudou".
- **Regras de contexto.** Pessoa idosa de quem a pessoa agressora depende, dependência de cuidados e adolescente que mora
  com quem agride. Os átomos aparecem só de forma positiva e sempre junto de fatores de risco. Na decisão, o contexto não
  informado conta como falso: a regra "espera" o contexto, sem inflar a incerteza da triagem, e o painel lista essas regras
  como "dependem de detalhes que você ainda não contou". O Z3 prova **P9** (com as mesmas respostas de risco, informar
  mais contexto nunca reduz o mínimo nem o máximo) e **P10** (sem fator de risco possível, o nível é 1 para qualquer
  contexto). O carregamento da base também recusa regra de contexto sem fator de risco.
- **Equivalências declaradas valem na hora.** Exemplo: documentos retidos equivalem a "impedir acesso a documentos". Se
  antes ela disse "não" ao item genérico do FONAR, a resposta específica e mais recente passa a valer como "sim". Isso é
  registrado como correção e dito com todas as letras em "o que mudou". Sem essa regra, o conflito tornaria o fator
  desconhecido e o nível ficaria "incompleto" justamente quando ela contou mais (achado do teste no navegador).
- **O que mudou.** Cada aprofundamento devolve um relatório com:
  - nível e faixa;
  - perguntas que deixaram de se aplicar;
  - regras, formas de violência, conexões e direitos novos;
  - novos passos do plano;
  - correções, equivalências e conflitos.

  A linha do tempo marca em azul os pontos que vieram do aprofundamento.

**Correlação entre variáveis.** Doze **conexões** declarativas juntam respostas de eixos diferentes:
- controle coercitivo;
- momento de mais risco (separação);
- intensificação;
- ciclo da violência;
- barreiras para sair (inclui ausências, como "sem rede de apoio");
- crianças afetadas;
- vulnerabilidade;
- vigilância digital;
- controle reprodutivo;
- impacto na saúde;
- "você não precisa ter certeza";
- mais de uma pessoa envolvida.

As conexões **explicam e orientam o plano, nunca mudam o nível**. Aparecem numa constelação em anel: cada ponto no seu
eixo, cada conexão como uma corda entre eixos.

**Painel reformulado.** A narrativa vem primeiro e os gráficos servem de apoio. A ordem é:
1. "Em poucas palavras": medidor e história montada de modelos revisados, sem LLM.
2. Os oito eixos para contar mais, com os sugeridos pelo valor de informação: o que pode mudar o nível, o que uma regra
   espera e o que muda direitos ou plano.
3. Formas de violência (art. 7º, I–VI, incluindo a violência vicária da Lei 15.384/2026).
4. Ecomapa (Hartman, 1978), só com tipo e papel das pessoas, nunca nome.
5. Conexões.
6. Nível e porquê, cenários e evolução.
7. O que ela tem a seu favor.
8. Direitos ("vale para você" ou "pode valer" quando falta o vínculo).
9. Plano em dois caminhos de mesmo peso: ficar mais segura onde está e se afastar com segurança. Ficar ou sair é decisão
   dela.

**Acolhimento.** O desenho segue os princípios de cuidado informado por trauma (SAMHSA, 2014):
- tudo é opcional e o que fica em branco continua em aberto;
- temas sensíveis vêm recolhidos, com aviso de conteúdo;
- nada pede detalhes do episódio;
- sentimentos marcados acionam acolhimento (CVV 188 se houver pensamento de se machucar), nunca o nível;
- "Sair rápido" fica acima da folha de perguntas e o Esc continua sendo a saída rápida.

**Leis e serviços.** Todas as citações legais foram conferidas no texto oficial em 04/12/2026: Planalto, STJ e gov.br. Isso
inclui as alterações de 2023 a 2026 da Lei Maria da Penha e o art. 3º, IX da Lei 12.845, pelo qual desde 2026 o hospital
comunica à polícia em até 24 horas. Esse dever é informado com honestidade no passo de saúde após violência sexual, sem
prometer sigilo que a lei não garante.

No catálogo:
- entraram o **Disque 100**, a **DEAI** (pessoa idosa) e a **DPCA** (criança e adolescente) de Goiânia, com horário
  publicado;
- os Conselhos Tutelares ficam pendentes, porque as listas oficiais divergem.

**Salvaguardas.**
- O SHIELD ganhou a **INV-15**: recalcula, sem usar o código que montou a visão, direitos, conexões, forças e o "o que
  mudou", e confere textos e referências legais contra a base.
- A INV-04 passou a exigir que toda negação de contexto venha de resposta explícita.
- O resumo para o atendimento inclui o contexto informado, exceto temas sensíveis.
- O E5 (privacidade) segue com 6/6.

**Limites.**
- As três regras de contexto são propostas para revisão especializada (o FONAR não as cobre).
- Os fatores da regra da pessoa idosa vêm da nota da OMS (2024); o texto integral da revisão do NEJM não pôde ser lido.
- As conexões são leitura explicativa, não instrumento validado.

## D20 — Análise em abas, duas audiências e rede de apoio sem dados

**Contexto.** A análise completa tinha onze seções numa página só, misturando o que ajuda a mulher (o que fazer, seus
direitos) com o que serve a quem audita (identificadores de fonte, regras descartadas, linha do tempo, limites). E,
depois de entender a situação, ela podia continuar sozinha.

**Decisão.**
1. **Abas pelo que ela quer saber:** *Agora* (nível, uma frase, próximo passo), *Entender* (formas de violência,
   pessoas, conexões, porquê do nível), *Agir* (plano, direitos, serviços), *Rede de apoio* e *Contar mais*.
2. **Duas audiências.** A tela dela mostra linguagem simples. Fontes com status, regras possíveis, aguardando contexto
   e descartadas, cenários "e se", linha do tempo, suficiência e limites vão para "Como isso funciona (para
   profissionais)", recolhido no fim. As respostas do formulário ficam recolhidas em "Ver e corrigir minhas respostas".
   O SHIELD e as invariantes não mudam: muda só onde cada coisa aparece.
3. **Rede de apoio (REDE, fase 1)** conforme `docs/rede_apoio.md`: minha rede (no aparelho), vozes ilustrativas e ponte
   para serviços verificados; nada é guardado nem enviado; nenhuma interação entre usuárias. Conteúdo em
   `knowledge/community.json`, validado na carga e servido por `GET /api/rede`, sem sessão.

**Alternativas descartadas.** Fórum ou chat próprio (infiltração da pessoa agressora, reidentificação, registros de
acesso obrigatórios pelo Marco Civil, art. 15, moderação 24 h). Esconder as fontes por completo (a banca e as
profissionais precisam da rastreabilidade).

**Limites.** As vozes são composições, não depoimentos. A fase 2 (grupos fechados) depende de parceira formal e de
relatório de impacto.

## D21 — Uma ideia por vez, nível em palavras, impressão consciente e laboratório da fase 2

**Contexto.** Depois das abas (D20), cada aba ainda tinha blocos longos: sete formas de violência abertas ao mesmo
tempo, todas as conexões empilhadas, direitos como parágrafos. Termos internos ("eixo", "regra") apareciam para ela. E
a fase 2 da rede de apoio existia só no papel.

**Decisão.**
1. **Uma ideia por vez.** Formas de violência viram uma faixa de pictogramas (as que ela viveu acesas; tocar abre um
   cartão). Conexões viram carrossel. Direitos viram grade "Você pode pedir" e "A lei também reconhece", com rótulo
   curto e ícone; a frase completa e o artigo aparecem ao tocar. Rótulo, ícone e tipo (`pedir`/`saber`) estão em
   `knowledge/legal.json`, validados na carga e conferidos pelo léxico.
2. **Ícones próprios** (`src/components/shared/Icon.tsx`): traço SVG, sem pacote externo, iguais em todo aparelho.
3. **Linguagem dela.** "Eixo" virou "tema"; "regra" saiu dos textos da tela dela; o nível aparece como "Risco alto ·
   nível 3 de 4"; FONAR só aparece explicado.
4. **Plano de rede** (papel → pessoa do mapa) e **limpar área de transferência**, só na tela.
5. **Imprimir com aviso.** O resumo para o atendimento pode ser impresso ou salvo em PDF depois de um aviso de que a
   cópia fica fora da tela; a folha sai marcada como protótipo com dados fictícios.
6. **Falha segura.** `error.tsx`, `global-error.tsx` e `not-found.tsx` mostram 190, 180, "Sair rápido" e Esc, nunca
   mensagem técnica.
7. **RODA, laboratório da fase 2** (`backend/aegis/roda/`), conforme `docs/rede_apoio.md` seção 4.

**Alternativas descartadas.** Biblioteca de ícones (dependência a mais para 30 desenhos). Reter toda mensagem com sinal
do modelo de afeto (calaria mensagens comuns: "contei para minha irmã" teve 0,53 de autolesão). Abrir a roda na
jornada (sem parceira, sem mediação real e sem relatório de impacto, não).

## D22 — Mapa de serviços de Goiás, cofre no aparelho com disfarce e recursos que os concorrentes têm

**Contexto.** O levantamento de concorrentes (myPlan, Bright Sky, Isa.bot, PenhaS, SP Mulher Segura, Magalu) mostrou
o que faltava ao AEGIS: disfarce do aplicativo, registro de provas, alerta à rede, funcionar sem internet e conteúdo
para quem ainda não se reconhece em situação de violência. Faltava também mostrar onde ficam os serviços fora de
Goiânia. O relato por voz ficou para depois, por decisão da usuária do projeto.

**Decisão.**
1. **Mapa de serviços** (`/mapa`, MapLibre). Base do Brasil inteiro com as malhas do IBGE servidas pelo próprio AEGIS
   (nenhum pedido a terceiros por padrão); unidades públicas só de Goiás, todas de fonte oficial
   (`knowledge/geo/goias_unidades.json`, validado por `backend/aegis/geo/catalog.py`): domínio oficial, coordenada
   dentro de Goiás, município conferido no IBGE, nenhum abrigo. A lista é a forma principal (leitor de tela); o mapa
   complementa. Para a cidade escolhida, mostra o que existe nela e, para o que falta, a unidade mais próxima em
   outra cidade, com distância **em linha reta** declarada como tal. "Perto de mim" usa a localização só no aparelho.
   "Mostrar ruas" (OpenFreeMap) é opcional e avisa que o serviço externo vê a região consultada.
   Na versão de 2026-12-05 são **504 unidades**: 28 Delegacias da Mulher, 12 unidades da Defensoria, 11 centros de
   referência da mulher, 23 unidades do IML e da Polícia Científica, 111 CREAS, 55 UPAs, 186 hospitais com
   pronto-socorro SUS e 78 serviços de atendimento à violência sexual. Três avisos verificados acompanham o mapa:
   onde pedir medida protetiva (inclusive o plantão telefônico da Defensoria), os limites da Delegacia Virtual e a
   ausência de Casa da Mulher Brasileira funcionando em Goiás (obra de Goiânia parada).
2. **Urgência entra no mapa.** UPA, hospital com pronto-socorro SUS e atendimento de saúde à violência sexual (CNES,
   serviço 165). Motivo: ferimento grave e as 72 horas da profilaxia não esperam a delegacia; esganadura sem marca é
   fator de risco de feminicídio (Glass et al., 2008). Um aviso fixo manda ligar 192 nos casos graves.
3. **Cofre opcional no aparelho** (`/cofre`). Nada muda por padrão: a conversa continua só na memória. Se ela quiser,
   cria uma senha-frase e ganha diário com fotos, plano de rede salvo, disfarce e cópia sem internet, tudo cifrado no
   navegador (PBKDF2-SHA-256 600 mil iterações → AES-GCM 256, chave não exportável, só na memória da aba), tranca em 5
   minutos, apagar tudo com um toque. Fotos são reduzidas e redesenhadas, o que descarta a localização gravada.
4. **Disfarce "Caderno de Receitas"** (myPlan). Um script antes da pintura marca a página; enquanto o cofre está
   trancado, todas as rotas da cidadã mostram receitas, com título, ícone e manifesto neutros (inclusive ao instalar na
   tela inicial). A senha digitada na busca abre o AEGIS; senha errada é "nenhuma receita encontrada". O console da
   banca nunca é disfarçado.
5. **Sem internet** (service worker opcional): guarda só arquivos do site e conteúdos públicos (rede, mitos, catálogo,
   mapa). Nunca a conversa, o console ou o cofre (que já está no aparelho).
6. **Rede de apoio ampliada**: pessoa de reserva por papel, envio pelo SMS/WhatsApp do próprio celular (o AEGIS não
   envia e não vê o contato), palavra-código montada, combinado de horário, roteiros "como contar para alguém".
7. **Mitos e verdades** (Bright Sky): dez ideias comuns, cada verdade com lei ou estudo da base
   (`knowledge/myths.json`), conferidas pelo léxico do SHIELD na carga. Na tela inicial ("Será que é violência?") e
   na aba Entender.
8. **Bibliotecas de interface**: Radix (abas da análise e do cofre, diálogos, acordeão), Vaul (painel inferior), Sonner
   (avisos curtos), Lottie no player leve (animação da rede, sem `eval`, respeita "reduzir movimento"), MapLibre e visx
   (cobertura em Goiás no console). Todo diálogo traz "Sair rápido" dentro, e o Esc continua sendo saída rápida.
9. **Cobertura em Goiás** (console da banca): municípios com cada serviço e distância até a Delegacia da Mulher e até o
   atendimento à violência sexual, calculadas do mesmo arquivo público do mapa.

**Alternativas descartadas.** Tiles de terceiros como padrão (cada pedido revela a região que ela olha). Botão de
pânico com envio de localização por servidor (exigiria guardar contatos e posição; o oficial depende de medida
protetiva). Cofre ligado por padrão (deixaria rastro em todo aparelho). Pedir localização ao abrir o mapa. Lottie
completo e players WASM (exigem `eval`/`wasm-unsafe-eval` ou baixam código de CDN). Tailwind e Three.js (reescrita sem
ganho para ela; peso).

**Limites honestos.**
- O CNES publica nomes sem acento e alguns telefones antigos (7 dígitos): os nomes foram parcialmente reacentuados e
  telefone incompleto não aparece (a tela orienta ligar 180).
- O Censo SUAS é de 2023: os CREAS podem ter mudado de endereço ou telefone. O portal do MDS estava em manutenção em
  2026-12-05, e o arquivo oficial veio de cópia arquivada do mesmo endereço.
- Distância em linha reta subestima o caminho.
- 45 das 76 unidades de segurança, justiça e rede da mulher ficam no centro do município (sem endereço geocodificável
  ou com fontes oficiais em conflito). Endereços de unidades que dividem prédio com serviço sigiloso não são
  divulgados, e as notas internas não descrevem onde ficam. Dois CEAMs vistos só em trecho de busca ficaram de fora.
- A Delegacia Virtual de Goiás tem páginas oficiais contraditórias sobre violência doméstica e não recebe pedido de
  medida protetiva: o mapa diz isso em vez de mandá-la para lá. O site do TJGO recusou acesso automatizado.
- O cofre não resiste a perícia sobre senha fraca, nem a quem obriga a abrir o celular. Por isso é opcional e a tela
  de criação diz isso.

**Exemplos para a banca (fechamento do escopo).** Duas telas só ganham conteúdo com uso real, então receberam exemplos
fictícios, sempre rotulados e nunca gravados: "Ver exemplo" no cofre (três registros de diário e um plano, só na
memória, com disfarce e apagar tudo desligados) e "Ver com pessoas de exemplo" na Minha rede, quando ela não montou o
mapa de pessoas. O mapa usa dados reais; RODA e ORCHESTRA já têm simulação própria. Junto, `vaultExists()` deixou de
criar o banco do cofre só por consultar (era rastro de uso).

**Abertura do console para a banca.** Faixa de impacto (municípios de Goiás sem DEAM, municípios a mais de 50 km da
DEAM, unidades no mapa, testes), roteiro de 3 minutos e três **casos prontos**: `/?caso=critico` (nível 4),
`/?caso=ex_filhos` (nível 3) e `/?caso=moderado` (nível 2). O caso faz a jornada responder sozinha, com respostas
fictícias, pelo motor real (nada é atalho no servidor), com faixa "Demonstração para a banca" na tela.
