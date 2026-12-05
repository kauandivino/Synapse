# Matriz de requisitos e evidências

Situação em 03/12/2026. "Implementado" significa código executável com teste automatizado; "demonstrativo" significa
simulação com dados fictícios, sem integração real.

## Requisitos obrigatórios do PROTEGE (documento do desafio)

| ID | Requisito | Situação | Implementação | Evidência |
|---|---|---|---|---|
| R01 | Entrevista acolhedora, objetiva, estruturada, sem culpabilização | Implementado | PRISM: uma pergunta por vez ou lista de marcação para fatores contextuais (−58,9% de telas, mesma conclusão), linguagem simples, opção de pular, "não sei", "prefiro não responder", texto livre com confirmação, validações acolhedoras (LIVES) e cartão de acolhimento conforme o que ela escreve (medo, culpa, autolesão → CVV 188); SHIELD bloqueia culpabilização, inclusive por dupla negação | `knowledge/questions.json`, `knowledge/texts.json`, `affect/`, `tests/test_api.py`, `tests/test_affect.py`, `tests/test_shield.py` |
| R02 | Instrumentos reconhecidos e literatura, com destaque para o FONAR | Implementado (revisão especializada pendente) | 37 conceitos mapeados à Parte I do FONAR (Blocos I–IV) ou marcados como complementares; regras com fontes verificadas no PubMed | `docs/mapa_fonar_regras.md`, `knowledge/sources.json` |
| R03 | Fatores que aumentaram ou reduziram o risco | Implementado | Resultado lista "o que mais pesou" (fatores decisivos por contrafactual: sem ele, o nível cairia), fatores que aumentaram, fatores de proteção, sinais graves negados explicitamente, vulnerabilidades e perguntas pendentes; desconhecido nunca vira negativo | `core/engine.py`, `core/explain.py`, `tests/test_core.py` |
| R04 | Exatamente quatro níveis | Implementado | Níveis 1–4 do PROTEGE; suficiência separada ("avaliação incompleta" não é quinta faixa); propriedade P8 provada com Z3 | `knowledge/levels.json`, `shield/formal.py` |
| R05 | Explicação em linguagem simples | Implementado | Resumo gerado por modelo de texto revisado (sem LLM) a partir da trilha regra → conceito → fonte | `core/explain.py` |
| R06 | Orientações e ações específicas por nível | Implementado | Catálogo revisado com categorias mínimas por nível (INV-07); até três prioritárias + "mais opções", uma por categoria; ações condicionais (arma, violência sexual, estrangulamento, filhos, descumprimento de MPU, monitoramento digital, sinal de autolesão → CVV) e de contexto pelo PANORAMA (pessoa idosa e adolescente com Disque 100, crianças expostas, 72 h após violência sexual, moradia e auxílio-aluguel, emprego, imagens íntimas, Libras); plano em dois caminhos (ficar com segurança / se afastar com segurança) em lista de marcar só na memória | `knowledge/actions.json`, `safegraph/planner.py` |
| R07 | Acesso rápido à rede e à emergência | Implementado | Barra fixa 190/180 em todas as telas (188 quando há sinal de autolesão); "Ajuda agora" sem depender do servidor; perigo imediato leva à emergência na hora; serviços de Goiânia verificados com selo "aberto agora / abre às…" e abertos primeiro à noite (E4b); CVV 188 e 180 em Libras no diretório; resumo "Para mostrar no atendimento" | `src/components/citizen/`, `knowledge/services.json`, `safegraph/schedule.py`, `summary.py` |
| R08 | Privacidade, minimização e proteção contra exposição | Implementado | Sessão cifrada só em memória, expiração em 15 min, saída rápida (botão e Esc), sem cadastro, cookies, analytics ou armazenamento local; remoção de identificadores (inclusive prenomes) antes do LLM; modelo próprio que roda sem enviar texto a terceiros; logs sem conteúdo; leitura em voz alta desligada por padrão, com aviso | `fortress/`, `ml/`, `tests/test_fortress.py`, E5 do SYNTHSAFE |

## Requisitos técnicos do pré-projeto (seção 26)

| ID | Requisito | Situação | Evidência |
|---|---|---|---|
| T01 | Contratos versionados e validação de schemas | Implementado | `contracts/` (Pydantic, `extra="forbid"`), `src/lib/contracts.ts` |
| T02 | Fluxo completo em navegador móvel | Implementado | PWA mobile-first; jornada testada de ponta a ponta (`test_api.py`) |
| T03 | Emergência independente do NLP | Implementado | Canais embutidos na interface; detector de emergência sem LLM; `test_llm_fora_do_ar_mantem_fluxo` |
| T04 | Respostas críticas só do catálogo revisado | Implementado | INV-05 e INV-06; E3: 360/360 falhas injetadas bloqueadas |
| T05 | Sessão privada e sem persistência indevida | Implementado | Servidor sem estado; E5 (token cifrado, `no-store`, logs sem relato, sem armazenamento no navegador) |
| T06 | Tempo de resposta adequado (p95 ≤ 5 s no texto livre) | Parcial | Mediana medida de 0,5 s na extração; p95 não medido sob carga |
| T07 | Interface acessível e responsiva | Parcial | Alvos de toque ≥ 44 px, foco visível, foco gerenciado por tela, `aria-live`, sem dependência de cor, tamanho do texto ajustável (até 150%), leitura em voz alta opcional, 180 em Libras no diretório; auditoria WCAG não realizada |
| T08 | Reprodutibilidade | Implementado | Dependências fixadas, semente fixa, hash da base em cada avaliação, cache de LLM |
| T09 | Isolamento do modo demo | Implementado | Faixa "protótipo" em todas as telas; `/demo` exige código em produção; somente casos sintéticos |
| T10 | Falha segura e observabilidade mínima | Implementado | Falha de verificação = bloqueio; erros sem eco de conteúdo; visão segura com canais oficiais |
| T11 | Curadoria e fontes auditáveis | Implementado | Versão e hash da base; data e nota de verificação por serviço e fonte |
| T12 | Segregação de perfis | Implementado | Jornada da mulher não expõe trilha técnica; console separado com acesso restrito |

## Critérios de julgamento do edital (item 19)

| Critério | Peso | Onde o AEGIS responde |
|---|---|---|
| Relevância e impacto em saúde | 20 | Avaliação conectada a ações e serviços reais de Goiânia; cuidados de saúde após estrangulamento e violência sexual |
| Qualidade e funcionamento do MVP | 20 | Jornada ponta a ponta + console técnico; 339 testes; build de produção |
| Uso adequado da IA | 15 | LLM aberto só extrai (esquema estrito, evidência literal, confirmação); modelos próprios treinados pela equipe (funcionam sem LLM); afeto só para acolhimento; inferência simbólica; valor de informação exato; comparação com formulário linear, com LLM classificando sozinho e protocolo de teste de uso único |
| Viabilidade de implantação | 15 | Monólito modular, base de conhecimento editável sem código, LLM trocável (Groq → vLLM/Ollama na VPS), deploy no Vercel |
| Segurança, ética, LGPD e risco ao paciente | 15 | SHIELD (léxico + invariantes + Z3), FORTRESS, limites declarados, sem uso real |
| Escalabilidade e sustentabilidade | 10 | Catálogo por município, simulação de rede (ORCHESTRA), modelo GovTech no pré-projeto |
| Pitch e respostas | 5 | Números medidos no SYNTHSAFE, inclusive os desfavoráveis |
