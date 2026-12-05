# Modelos próprios — cartões de modelo

Três classificadores treinados pela equipe e servidos sem dependências de aprendizado de máquina em produção. O treino usa
scikit-learn; a inferência roda em Python puro a partir de artefatos JSON podados (vocabulário, IDF e pesos), o que cabe na
função serverless e permite auditar cada peso.

| Artefato | Tarefa | Tipo | Atributos | Tamanho |
|---|---|---|---|---|
| `fatos_conceito.json` | Qual conceito do FONAR uma oração menciona (37 classes + "nenhum") | Regressão logística multinomial | n-gramas de caracteres 2–5 (TF-IDF) | 1,8 MB |
| `fatos_polaridade.json` | A oração afirma ou nega o fato | Regressão logística binária | n-gramas de palavras 1–3 com escopo de negação | 0,4 MB |
| `afeto.json` | Sinais afetivos de quem escreve (6 sinais, multirrótulo) | Regressão logística um-contra-todos | n-gramas de caracteres 2–5 (TF-IDF) | 1,0 MB |

Reproduzir: `.venv/Scripts/python -m synthsafe.ml.generate_data` (gera frases; usa a cota do LLM) e
`.venv/Scripts/python -m synthsafe.ml.train` (treina, exporta para `backend/aegis/ml/artifacts/` e mede).

## Dados de treino

- 2.652 frases **sintéticas** em português, geradas por `gpt-oss-120b` (1.615) e, quando o 120b recusou ou estava no
  limite, por `gpt-oss-20b` (1.037). Nenhum relato real. As frases passam pela anonimização e por deduplicação.
- Fatos: para cada conceito extraível, frases que afirmam e (para os fatores de risco) frases que negam.
- Afeto: duas gerações. A primeira pedia o sinal de forma genérica; a segunda pede **facetas** de cada sinal (ex.: autolesão
  → desejo passivo de morrer, ideação ativa, meio sem detalhes, autoagressão, sentir-se um peso, sem motivo para viver) e
  **negativos difíceis** (ameaça do agressor, suicídio do agressor, expressões como "morri de vergonha", sair de casa,
  relatos factuais, perguntas práticas).
- Limpeza: 7 negativos gerados que o léxico clínico reconhecia como afeto (ex.: "morri de medo") saíram do treino. As frases
  afetivas da segunda geração não entram como "nenhum conceito" no modelo de fatos, porque algumas contêm fatos.

## Protocolo de avaliação

| Conjunto | Origem | Uso |
|---|---|---|
| Validação | 20% das frases sintéticas, estratificado | Escolha de limiares por classe |
| `affect_eval.json` (42 frases) | Escrito à mão pela equipe | Desenvolvimento |
| `affect_test.json` (36 frases) | Escrito à mão, separado | Nasceu como teste; **primeira medição registrada** e depois virou desenvolvimento |
| `affect_test_v2.json` (150 frases, 42 negativas difíceis) | Anotador independente: agente sem acesso ao léxico, ao modelo e aos dados de treino | **Teste**, usado uma única vez (E6 do SYNTHSAFE) |
| 78 relatos do SYNTHSAFE | Gerador de paráfrases sobre os 40 casos-base | Extração de fatos (E2b, E2d, E2e) |

A escolha do tipo de modelo do afeto (multinomial × um-contra-todos; caracteres × palavras × ambos; C ∈ {1, 4, 10}) foi
feita só com os conjuntos de desenvolvimento.

## Cartão 1 — `fatos_conceito` + `fatos_polaridade` (extrator local do PRISM)

**Uso previsto.** Propor candidatos a fatos a partir do texto livre, **sempre** sujeitos à confirmação da usuária. Em modo
híbrido (produção) só acrescenta candidatos com confiança ≥ 0,85 ao que o LLM encontrou; sem LLM (fora do ar ou sem chave),
assume sozinho com os limiares calibrados (piso de 0,35).

**Resultados.**

| Medida | Valor |
|---|---|
| Acurácia de conceito na validação sintética (n = 365, 37 classes) | 84,4% |
| Polaridade na validação (n = 265): modelo × regra de negação | 100% × 74,0% |
| Concordância da inferência em Python puro com o scikit-learn | 99% (conceito) · 100% (polaridade) |
| E2d — extração só com o modelo local, 39 relatos (uma variação por caso) | precisão 92,1% · revocação 57,4% · negações 3/5 |
| E2d com duas variações por caso (78 relatos) | precisão 92,4% · revocação 59,8% · negações 6/10 · consistência entre paráfrases 59% |

**Limitações.** Revocação baixa em relatos longos e indiretos; as paráfrases do mesmo caso nem sempre produzem os mesmos
fatos. Serve como rede de segurança quando o LLM falha, não como substituto. Como nada vira fato sem confirmação, o efeito de
um erro é uma pergunta a mais ou a menos, nunca um nível diferente.

## Cartão 2 — `afeto` (acolhimento)

**Uso previsto.** Adaptar o acolhimento: escolher o cartão de apoio (autolesão → CVV 188; medo, culpa, ambivalência,
desesperança, angústia → texto de validação). **Nunca** entra no CORE, nunca pontua risco nem credibilidade, nunca aparece
no resumo para o profissional.

**Detecção em produção.** União de três fontes, porque o erro mais caro é deixar passar autolesão (o custo de um falso
alarme é um cartão de apoio a mais):

1. léxico por categorias clínicas (C-SSRS, sinais de alerta da OMS/Ministério da Saúde, teoria interpessoal do suicídio e
   respostas emocionais descritas na literatura sobre violência por parceiro íntimo);
2. este modelo, por oração;
3. o LLM, na mesma chamada da extração, com evidência literal obrigatória.

**Limiares** (escolhidos na validação; autolesão exige revocação ≥ 0,9 na validação): autolesão 0,50 · medo 0,30 ·
angústia 0,45 · desesperança 0,55 · culpa 0,60 · ambivalência 0,40.

**Resultados.**

| Medida | Valor |
|---|---|
| Validação sintética (n = 315): acerto exato do conjunto de sinais | 76,8% |
| F1 por sinal na validação | autolesão 0,80 · medo 0,69 · angústia 0,77 · desesperança 0,81 · culpa 0,86 · ambivalência 0,84 |
| Primeira medição no teste v1 (léxico + modelo multinomial anterior) | precisão 0,69 · revocação 0,39 · **autolesão 0/6** |
| **Teste v2**, só o modelo | precisão 0,69 · revocação 0,51 · autolesão 10/35 · alarme em 10/42 negativas |
| **Teste v2**, léxico + modelo (produção sem LLM) | precisão 0,76 · revocação 0,76 · autolesão 20/35 · alarme em 10/42 negativas |
| **Teste v2**, só o LLM (`gpt-oss-20b`) | precisão 0,98 · revocação 0,41 · autolesão 23/35 sem falso alarme · alarme em 0/42 negativas · nunca marcou ambivalência |
| **Teste v2**, produção completa (léxico + modelo + LLM) | precisão 0,77 · revocação 0,81 · **autolesão 26/35** (precisão 0,84) · alarme em 10/42 negativas |

O LLM foi medido com o `gpt-oss-20b`, o modelo de contingência, no cenário em que os fatos já foram respondidos (lista
mínima de conceitos, mesmas instruções de afeto). O limite gratuito de 200 mil tokens por dia do `gpt-oss-120b` não
comportava as 150 chamadas com o prompt completo. O número é, portanto, um limite inferior para o modelo principal.

**O que a primeira medição ensinou.** O léxico original fora ajustado a frases específicas e generalizou mal (revocação de
21% no teste v1). A correção foi estrutural: léxico organizado por categorias clínicas em vez de frases, dados de treino por
facetas, modelo um-contra-todos (os sinais coexistem e não devem disputar uma única softmax) e o LLM como terceira fonte.

**Leitura dos números.** As três fontes são complementares: o léxico é preciso, o LLM é ainda mais preciso e entende
paráfrases, e o modelo acrescenta revocação ao custo de falsos alarmes (ele dispara nas 10 negativas com alarme; o léxico,
em 2 delas; o LLM, em nenhuma). A união
privilegia não deixar passar autolesão, porque o custo de um falso alarme é um cartão de apoio a mais.

**Limitações.** No teste v2, cerca de 1 em cada 4 expressões de autolesão escritas por outra pessoa passa despercebida com o
LLM, e 4 em cada 10 sem ele. Por isso o canal CVV 188 e o 192 ficam sempre acessíveis na página de ajuda, independentemente de detecção. Os
conjuntos de avaliação são escritos à mão ou por IA; não há validação com relatos reais nem com profissionais de saúde mental.
