# Componentes declarados (Edital nº 01/2026, item 12)

## Modelos de IA e APIs

| Componente | Uso no AEGIS | Observação |
|---|---|---|
| `openai/gpt-oss-120b` (pesos abertos, Apache 2.0) via API Groq | Extração de candidatos a fatos do texto livre, em JSON | Somente dados sintéticos no MVP; nunca decide o nível nem gera orientação |
| `openai/gpt-oss-20b` via API Groq | Reserva automática (failover) | Mesma função e mesmas barreiras |
| Nenhum modelo treinado pela equipe | — | Não há treino com dados de vítimas |

## Bibliotecas e frameworks (preexistentes)

| Camada | Componentes |
|---|---|
| Backend | Python 3.11/3.12, FastAPI, Starlette, Pydantic, httpx, cryptography (AES-GCM), SimPy |
| Verificação e testes | pytest, Hypothesis, Z3 (z3-solver), OR-Tools (CP-SAT, apenas para validar o solucionador) |
| Frontend | Next.js 16, React 19, TypeScript 5 |
| Infraestrutura | Vercel (Next.js + função Python) |

## Fontes de dados e conhecimento

| Fonte | Uso |
|---|---|
| Documento do Desafio PROTEGE e Edital nº 01/2026 | Níveis, respostas mínimas, canais 190/180, critérios |
| FONAR (Resolução Conjunta CNJ/CNMP nº 5/2020; Lei 14.149/2021; Guia 2025) | Itens da Parte I mapeados a conceitos (revisão da versão vigente pendente) |
| Literatura conferida no PubMed (Campbell 2003, Glass 2008, Spencer & Stith 2020, Campbell 2009, revisões sistemáticas) | Justificativa qualitativa das regras; nenhum peso numérico foi copiado |
| Lei Maria da Penha, Lei 12.845/2013, LGPD | Ações (medidas protetivas, direitos, atendimento de saúde) e princípios de privacidade |
| Páginas oficiais (gov.br, goias.gov.br, goiania.go.gov.br, DPE-GO, MPGO) consultadas em 03/12/2026 | Catálogo de serviços de Goiânia, com nota de verificação por item |
| Casos, relatos e parâmetros de simulação sintéticos, escritos pela equipe | Testes, demonstração e simulação; não derivam de pessoas reais |

## Desenvolvido durante a competição (02–05/12/2026)

Toda a base de conhecimento (`knowledge/`), o pacote `aegis` (CORE, PRISM, SENTINEL, SAFEGRAPH, SHIELD, FORTRESS,
ORCHESTRA, API), o laboratório SYNTHSAFE, a interface Next.js e a documentação deste repositório. O pré-projeto técnico
(`AEGIS_Pre_Projeto_Tecnico.pdf`) foi elaborado no início da competição e orientou a implementação.

Ferramentas de IA para programação assistida foram usadas no desenvolvimento, conforme permitido pelo item 11 do edital.
A equipe revisou o código, as fontes e os textos.
