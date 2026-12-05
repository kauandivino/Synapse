# PANORAMA — matriz de variáveis de contexto

> Gerado de `knowledge/context.json`, `patterns.json`, `legal.json`, `rules.json` e `axioms.json` por
> `python -m aegis.panorama.docs`. Não edite à mão.

Versão do contexto: 1.0.0 · base 0.2.0 · hash `d844c8e4257f9f6b`.

A triagem dá o primeiro parecer, rápido e discreto (FONAR + vínculo). Na análise completa, ela pode contar mais em oito
eixos. Cada variável declara **papéis**: **N** pode mudar o nível (só por regra com fonte), **E** muda o enquadramento
legal, **P** muda o plano e **C** muda a explicação e o tom. Itens não marcados nunca viram "não".

Total: 60 variáveis em 8 eixos, 99 átomos de contexto,
37 fatores do FONAR também respondíveis no aprofundamento,
12 conexões, 9 enquadramentos legais e 7 formas de violência.

## Tema 1 — Quem é essa pessoa

Saber quem é essa pessoa muda quais leis valem e quais caminhos fazem sentido para você.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `vinculo` (também na triagem) | Quem é essa pessoa para você? | escolha única | nível, enquadramento legal, plano, compreensão e tom | Namorado(a), marido, esposa ou companheiro(a); Ex-namorado(a), ex-marido, ex-esposa ou ex-companheiro(a); Alguém da minha família; Alguém que mora ou morou comigo, sem ser da família; Amigo, vizinho, colega de trabalho ou de escola; Alguém desconhecido ou que conheci pela internet; Prefiro não dizer (recusa) | sempre | S-LMP, S-STJ-SUM600 |
| `parentesco` | Qual é o parentesco? | escolha única | enquadramento legal, plano, compreensão e tom | Pai, mãe, padrasto ou madrasta; Filho, filha, enteado ou enteada; Irmão ou irmã; Avô ou avó; Sogro, sogra, cunhado ou cunhada; Outro parente (tio, primo…); Prefiro não dizer (recusa) | `vinculo_familiar` | S-LMP |
| `contexto_externo` | De onde você conhece essa pessoa? | escolha única | enquadramento legal, plano | Amigo, vizinho ou conhecido; Chefe ou superior no trabalho; Colega de trabalho; Escola ou faculdade; Internet ou aplicativo; Não conheço essa pessoa; Prefiro não dizer (recusa) | `vinculo_externo` | S-CP |
| `genero_agressor` | Essa pessoa é homem ou mulher? | escolha única | enquadramento legal | Homem; Mulher; Prefiro não dizer (recusa) | sempre | S-LMP |
| `coabitacao` | Vocês moram juntos? | escolha única | nível, enquadramento legal, plano | Sim, moramos juntos; Não, mas já moramos juntos; Nunca moramos juntos; Prefiro não dizer (recusa) | sempre | S-LMP, S-STJ-SUM600 |
| `filhos_em_comum` | Vocês têm filhos juntos? | escolha única | enquadramento legal, plano | Sim; Não; Prefiro não dizer (recusa) | `vinculo_intimo` | S-LMP |
| `separacao_recente` | Vocês se separaram recentemente, ou você está tentando se separar? | fator do FONAR (sim/não/não sei) | nível, plano | fator `separacao_recente` | `vinculo_intimo` | S-FONAR-CNJ, S-CAMPBELL2003 |
| `novo_relacionamento_aumento` | Se você está em um novo relacionamento: as ameaças ou agressões dessa pessoa aumentaram por causa disso? | fator do FONAR (sim/não/não sei) | nível | fator `novo_relacionamento_aumento` | sempre | S-FONAR-CNJ |
| `sobre_agressor` | Sobre essa pessoa, marque o que é verdade | lista (marcar o que aconteceu) | nível | Faz uso abusivo de álcool ou drogas → `alcool_drogas`; Tem transtorno mental diagnosticado e está sem tratamento → `doenca_mental_sem_tratamento`; Já tentou ou ameaçou se matar → `suicidio_agressor`; Está desempregada ou com dificuldade financeira → `dificuldade_financeira_agressor`; Tem arma de fogo ou consegue ter acesso a uma → `acesso_arma`; Já ameaçou ou agrediu filhos, outros familiares, outras pessoas ou animais → `agressao_terceiros`; Nada disso | sempre | S-FONAR-CNJ |

## Tema 2 — O que acontece

Marque só o que já aconteceu. Não precisa contar detalhes. O que você deixar sem marcar não conta como 'não'.

Aviso de conteúdo: Esta parte fala de agressões e de violência sexual. Você pode pular qualquer pergunta.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `atos_fisicos` (sensível) | Violência física: o que já aconteceu? | lista (marcar o que aconteceu) | nível, compreensão e tom | Tapas, socos, chutes, empurrões ou puxões de cabelo → `agressao_fisica`; Tentar enforcar, sufocar ou estrangular você → `estrangulamento`; Machucar com queimadura, faca, tiro, paulada ou tentar afogar você → `agressao_grave`; Jogar objetos em você ou usar alguma coisa para te machucar; Nada disso aconteceu | sempre | S-LMP, S-FONAR-CNJ |
| `atos_psicologicos` | Violência psicológica: o que já aconteceu? | lista (marcar o que aconteceu) | nível, compreensão e tom | Ameaçar você ou alguém da sua família → `ameaca`; Ameaçar matar você → `ameaca_morte`; Ameaçar você com arma de fogo ou faca → `ameaca_arma`; Humilhar, xingar ou fazer você se sentir sem valor; Dizer que você está louca ou fazer você duvidar da sua memória; Ciúme excessivo ou controlar aonde você vai, com quem fala e como se veste → `ciume_controle`; Proibir você de ver família e amigos, de trabalhar ou de estudar → `isolamento`; Perseguir, vigiar ou ligar e mandar mensagens sem parar → `perseguicao`; Trancar você ou impedir que você saia de casa; Ameaçar tirar seus filhos de você; Nada disso aconteceu | sempre | S-LMP, S-FONAR-CNJ |
| `atos_sexuais` (sensível) | Violência sexual: o que já aconteceu? | lista (marcar o que aconteceu) | nível, compreensão e tom | Obrigar você a fazer sexo ou atos sexuais que você não queria → `violencia_sexual`; Impedir você de usar método para não engravidar, ou recusar camisinha à força; Forçar você a engravidar ou a abortar; Obrigar você a fazer algo sexual em troca de dinheiro ou de favores; Nada disso aconteceu | sempre | S-LMP, S-MILLER2010 |
| `atos_patrimoniais` | Dinheiro, bens e documentos: o que já aconteceu? | lista (marcar o que aconteceu) | nível, compreensão e tom, plano | Impedir seu acesso a dinheiro, conta bancária ou documentos → `controle_financeiro`; Quebrar ou destruir suas coisas, seu celular ou seus documentos; Pegar seu salário, benefício ou pensão; Fazer dívidas, empréstimos ou compras no seu nome; Nada disso aconteceu | sempre | S-LMP, S-FONAR-CNJ |
| `atos_morais` | Sua honra e sua imagem: o que já aconteceu? | lista (marcar o que aconteceu) | compreensão e tom | Espalhar mentiras sobre você ou acusar você de coisas que você não fez; Xingar ou humilhar você na frente de outras pessoas ou nas redes sociais; Nada disso aconteceu | sempre | S-LMP |
| `atos_digitais` | Celular e internet: o que já aconteceu? | lista (marcar o que aconteceu) | compreensão e tom, plano, enquadramento legal | Mexer no seu celular sem permissão ou exigir suas senhas → `monitoramento_digital`; Rastrear onde você está pelo celular ou por aplicativo; Divulgar ou ameaçar divulgar fotos ou vídeos íntimos seus; Usar perfis falsos ou outras contas para vigiar, ameaçar ou difamar você; Nada disso aconteceu | sempre | S-TECHSAFETY, S-CP |

## Tema 3 — Como isso muda com o tempo

Entender o padrão ajuda a perceber momentos de mais risco e a se preparar para eles.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `inicio` | Desde quando isso acontece? | escolha única | compreensão e tom | Há menos de 6 meses; Entre 6 meses e 2 anos; Há mais de 2 anos; Não sei dizer (recusa) | sempre | S-WHO-LIVES |
| `frequencia` | Com que frequência acontece? | escolha única | compreensão e tom, plano | Aconteceu uma vez; Algumas vezes; Com frequência (quase toda semana); Quase todos os dias; Prefiro não dizer (recusa) | sempre | S-CAMPBELL2009 |
| `ultima_vez` | Quando foi a última vez? | escolha única | plano, compreensão e tom | Nos últimos 3 dias; Nesta semana; Neste mês; Há mais de um mês; Prefiro não dizer (recusa) | sempre | S-MS-VS |
| `escalada` | Nos últimos meses, as ameaças ou agressões ficaram mais frequentes ou mais graves? | fator do FONAR (sim/não/não sei) | nível | fator `escalada` | sempre | S-FONAR-CNJ, S-CAMPBELL2009 |
| `ciclo` | Alguma destas situações acontece? | lista (marcar o que aconteceu) | compreensão e tom | Depois de uma explosão, essa pessoa pede desculpas, promete mudar e, um tempo depois, tudo volta; Você sente que precisa 'pisar em ovos' para evitar uma explosão; Há períodos de calma em que parece que tudo vai ficar bem; Nada disso | sempre | S-IMP-CICLO, S-WALKER1979 |
| `piora_quando` | Existem momentos em que costuma piorar? | lista (marcar o que aconteceu) | plano, compreensão e tom | Quando essa pessoa bebe ou usa drogas; À noite ou nos fins de semana; Quando falta dinheiro; Quando você sai, trabalha ou fala com outras pessoas; Não percebo um padrão | sempre | S-MYPLAN |

## Tema 4 — Onde e como vocês convivem

A casa, a rotina e o celular entram no seu plano de segurança.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `moradia` | De quem é a casa onde vocês moram? | escolha única | enquadramento legal, plano | Minha (ou da minha família); Dessa pessoa (ou da família dela); Dos dois; Moramos de aluguel; Outra situação; Prefiro não dizer (recusa) | `coabita` | S-LMP, S-LEI-14674 |
| `local_risco` | Você considera que mora em um lugar perigoso ou isolado? | fator do FONAR (sim/não/não sei) | plano | fator `local_risco` | sempre | S-FONAR-CNJ |
| `rotina` | Essa pessoa sabe sua rotina, onde você trabalha ou estuda? | escolha única | plano | Sim; Não; Não sei (recusa) | sempre | S-MYPLAN |
| `celular` | Você tem um celular só seu, que essa pessoa não mexe? | escolha única | plano | Sim, tenho um celular só meu; Uso um celular que essa pessoa também mexe; Não tenho celular; Prefiro não dizer (recusa) | sempre | S-TECHSAFETY |
| `pode_ir_presencial` | Se for preciso, você consegue ir pessoalmente a um serviço de atendimento? | fator do FONAR (sim/não/não sei) | plano | fator `pode_ir_presencial` | sempre | S-PROTEGE |
| `territorio` | Onde você mora? | escolha única | plano | Na cidade; Na zona rural ou em um lugar afastado; Em aldeia, quilombo ou outra comunidade tradicional; Prefiro não dizer (recusa) | sempre | S-LIGUE180 |

## Tema 5 — Quem está à sua volta

Inclua quem ajuda você, quem também sofre e quem também causa mal. Não use nomes: só o tipo de pessoa.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `filhos` | Você tem filhos? | fator do FONAR (sim/não/não sei) | plano, enquadramento legal | fator `filhos` | sempre | S-FONAR-CNJ |
| `filhos_menores` | Algum dos seus filhos tem menos de 18 anos? | fator do FONAR (sim/não/não sei) | plano, enquadramento legal | fator `filhos_menores` | `filhos` | S-FONAR-CNJ |
| `filhos_presenciaram` | Seus filhos já presenciaram alguma violência dessa pessoa contra você? | fator do FONAR (sim/não/não sei) | nível, enquadramento legal, plano | fator `filhos_presenciaram` | `filhos` | S-FONAR-CNJ, S-LEI-13431 |
| `conflito_guarda` | Existe conflito com essa pessoa sobre guarda, visitas ou pensão dos filhos? | fator do FONAR (sim/não/não sei) | nível, enquadramento legal | fator `conflito_guarda` | (`filhos` E `vinculo_intimo`) | S-FONAR-CNJ |
| `filhos_outro_relacionamento` | Você tem filhos de outro relacionamento, que não são filhos dessa pessoa? | fator do FONAR (sim/não/não sei) | nível | fator `filhos_outro_relacionamento` | (`filhos` E `vinculo_intimo`) | S-FONAR-CNJ, S-CAMPBELL2003 |
| `outros_sofrem` | Mais alguém da casa também sofre com essa pessoa? | escolha única | plano, enquadramento legal | Sim; Não; Não sei (recusa) | sempre | S-WHO-LIVES |
| `familia_agressor` | A família dessa pessoa apoia o que ela faz ou também pressiona você? | escolha única | plano, compreensão e tom | Sim; Não; Não sei (recusa) | `vinculo_intimo` | S-WHO-LIVES |

Mapa de pessoas (ecomapa, até 10): tipos — Criança, Adolescente, Adulto da família, Amiga ou amigo, Vizinho ou vizinha, Colega de trabalho ou de escola, Profissional de algum serviço, Outra pessoa; papéis — Me ajuda, Sabe o que acontece, Mora comigo, Também corre risco, Também me faz mal. Sem nomes.

## Tema 6 — Como você está

Sua idade, sua saúde e sua condição mudam os direitos e os cuidados que valem para você.

Aviso de conteúdo: Há perguntas sobre saúde emocional. Pule o que não quiser responder.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `idade` | Qual é a sua idade? | escolha única | nível, enquadramento legal, plano | Menos de 18 anos; De 18 a 29 anos; De 30 a 59 anos; 60 anos ou mais; Prefiro não dizer (recusa) | sempre | S-ECA, S-ESTATUTO-IDOSA |
| `gestacao` | Você está grávida ou teve bebê há pouco tempo? | escolha única | plano, compreensão e tom | Estou grávida; Tive bebê há menos de um ano; Não; Prefiro não dizer (recusa) | sempre | S-WHO-LIVES, S-CAMPBELL2003 |
| `violencia_gravidez` (sensível) | Você sofreu violência durante a gravidez ou nos três meses depois do parto? | fator do FONAR (sim/não/não sei) | nível | fator `violencia_gravidez` | sempre | S-FONAR-CNJ, S-CAMPBELL2003 |
| `deficiencia_vitima` | Você tem alguma deficiência ou doença que limite sua mobilidade, sua autonomia ou sua saúde? | fator do FONAR (sim/não/não sei) | enquadramento legal, plano | fator `deficiencia_vitima` | sempre | S-FONAR-CNJ, S-LBI |
| `depende_cuidado` | Você depende dessa pessoa para os cuidados do dia a dia, como remédios, higiene ou locomoção? | escolha única | nível, enquadramento legal, plano | Sim; Não; Prefiro não dizer (recusa) | sempre | S-LBI, S-ESTATUTO-IDOSA |
| `libras` | Você é surda ou prefere atendimento em Libras? | escolha única | plano | Sim; Não | sempre | S-LIGUE180 |
| `mulher_trans` (sensível) | Você é uma mulher trans ou travesti? | escolha única | enquadramento legal | Sim; Não; Prefiro não dizer (recusa) | sempre | S-STJ-TRANS |
| `migrante` | Você é de outro país? | escolha única | enquadramento legal, plano | Sim; Não; Prefiro não dizer (recusa) | sempre | S-LMP |
| `sentimentos` (sensível) | Como você tem se sentido nas últimas semanas? | lista (marcar o que aconteceu) | plano, compreensão e tom | Medo a maior parte do tempo; Dificuldade para dormir; Tristeza ou falta de esperança; Crises de ansiedade ou de pânico; Culpa ou vergonha; Pensamentos de se machucar ou de não querer viver; Nada disso | sempre | S-WHO-LIVES, S-CVV |

## Tema 7 — Do que você depende e com o que pode contar

Dinheiro, documentos, moradia e pessoas de confiança mudam o que é possível no seu plano.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `dependencia_financeira` | Você depende financeiramente dessa pessoa? | fator do FONAR (sim/não/não sei) | plano | fator `dependencia_financeira` | sempre | S-FONAR-CNJ |
| `renda_propria` | Você tem renda própria? | escolha única | plano | Sim; Às vezes, ou muito pouca; Não; Prefiro não dizer (recusa) | sempre | S-WHO-LIVES |
| `trabalho` | Você trabalha ou estuda? | escolha única | enquadramento legal, plano | Trabalho fora de casa; Trabalho em casa; Estudo; Não trabalho nem estudo no momento; Prefiro não dizer (recusa) | sempre | S-LMP |
| `beneficio` | Você recebe algum benefício social, como o Bolsa Família? | escolha única | plano | Sim; Não; Prefiro não dizer (recusa) | sempre | S-WHO-LIVES |
| `agressor_depende` | Essa pessoa depende de você para alguma coisa? | lista (marcar o que aconteceu) | nível, compreensão e tom | Do seu dinheiro; Da sua casa; Dos seus cuidados; Não depende de mim | sempre | S-LACHS2015 |
| `documentos` | Seus documentos (RG, CPF, cartão do SUS) estão com você? | escolha única | nível, plano | Sim, estão comigo; Não: essa pessoa guarda ou esconde; Não: perdi ou estão em outro lugar; Prefiro não dizer (recusa) | sempre | S-LMP, S-FONAR-CNJ |
| `rede_apoio` | Você tem alguém de confiança que sabe o que está acontecendo e pode ajudar? | fator do FONAR (sim/não/não sei) | plano | fator `rede_apoio` | sempre | S-WHO-LIVES, S-CURITIBA |
| `lugar_seguro` | Se precisar sair de casa, você tem um lugar seguro para ir? | fator do FONAR (sim/não/não sei) | plano | fator `lugar_seguro` | sempre | S-WHO-LIVES |
| `aceita_abrigo` | Se for necessário, você aceitaria ir para um acolhimento temporário seguro? | fator do FONAR (sim/não/não sei) | plano | fator `aceita_abrigo` | sempre | S-FONAR-CNJ |

## Tema 8 — O seu momento

Não existe resposta certa. Isso só ajusta o tom e a ordem do seu plano ao que você quer agora.

| Variável | Pergunta | Tipo | Papéis | Opções | Aparece quando | Fontes |
|---|---|---|---|---|---|---|
| `percepcao_risco` (sensível) | Você acredita que essa pessoa seria capaz de matar você? | fator do FONAR (sim/não/não sei) | nível | fator `percepcao_risco` | sempre | S-CAMPBELL2009 |
| `reconhece` | Você sente que o que vive é violência? | escolha única | compreensão e tom | Sim; Não tenho certeza; Acho que não | sempre | S-WHO-LIVES |
| `sentimentos_relacao` | O que você sente sobre essa relação? | lista (marcar o que aconteceu) | compreensão e tom, plano | Ainda gosto dessa pessoa; Tenho esperança de que ela mude; Tenho medo do que pode acontecer se eu me afastar; Sinto que a culpa é minha; Quero me afastar dessa situação; Prefiro não marcar | sempre | S-WHO-LIVES, S-IMP-CICLO |
| `tentativas` | Você já tentou se afastar dessa pessoa? | escolha única | compreensão e tom, plano | Nunca tentei; Tentei, e a violência piorou; Tentei, mas não consegui ficar longe; Já me afastei; Prefiro não dizer (recusa) | sempre | S-CAMPBELL2003 |
| `procurou_ajuda` | Você já procurou ajuda em algum lugar? | lista (marcar o que aconteceu) | compreensão e tom, plano | Família ou amigos; Polícia ou delegacia; Serviço de saúde; Assistência social (CRAS ou CREAS); Defensoria, Ministério Público ou Justiça; Ainda não procurei | sempre | S-HELPSEEKING |
| `registro_anterior` | Você já registrou ocorrência ou pediu medida protetiva contra essa pessoa? | fator do FONAR (sim/não/não sei) | nível, enquadramento legal | fator `registro_anterior` | sempre | S-FONAR-CNJ |
| `descumpriu_mpu` | Essa pessoa já descumpriu uma medida protetiva? | fator do FONAR (sim/não/não sei) | nível, enquadramento legal | fator `descumpriu_mpu` | `registro_anterior` | S-FONAR-CNJ, S-LMP |
| `objetivo` | O que você quer agora? Escolha até três. | lista (marcar o que aconteceu) | plano | Entender melhor o que está acontecendo; Ficar mais segura onde estou; Me afastar com segurança; Denunciar ou pedir medida protetiva; Proteger meus filhos; Cuidar da minha saúde; Ainda não sei | sempre | S-CURITIBA, S-MYPLAN |

## Átomos de contexto declarados

| Átomo | Rótulo | Deriva de | Valores |
|---|---|---|---|
| `vinculo_intimo` | Relação afetiva (atual ou passada) | `vinculo` | parceiro_atual, ex_parceiro |
| `vinculo_ex` | Ex-parceiro ou ex-parceira | `vinculo` | ex_parceiro |
| `vinculo_familiar` | Alguém da família | `vinculo` | familia |
| `vinculo_casa` | Alguém da mesma casa | `vinculo` | casa |
| `vinculo_domestico` | Relação afetiva, familiar ou de mesma casa | `vinculo` | parceiro_atual, ex_parceiro, familia, casa |
| `vinculo_externo` | Alguém de fora de casa e da família | `vinculo` | conhecido, desconhecido |
| `agressor_filho` | Filho, filha, enteado ou enteada | `parentesco` | filho_filha |
| `agressor_pai_mae` | Pai, mãe, padrasto ou madrasta | `parentesco` | pai_mae |
| `assedio_hierarquico` | Chefe ou superior | `contexto_externo` | chefe |
| `contexto_trabalho_escola` | Trabalho ou escola | `contexto_externo` | chefe, colega, escola |
| `agressora_mulher` | Quem causa mal é mulher | `genero_agressor` | mulher |
| `coabita` | Moram juntos | `coabitacao` | sim |
| `ja_coabitou` | Moram ou já moraram juntos | `coabitacao` | sim, ja_morou |
| `filhos_com_agressor` | Filhos em comum | `filhos_em_comum` | sim |
| `longa_duracao` | Acontece há mais de 2 anos | `inicio` | mais_2a |
| `frequencia_alta` | Acontece com frequência | `frequencia` | frequente, todo_dia |
| `violencia_ultimos_3_dias` | Aconteceu nos últimos 3 dias | `ultima_vez` | ate_3_dias |
| `violencia_recente` | Aconteceu nesta semana | `ultima_vez` | ate_3_dias, ate_1_semana |
| `casa_da_vitima` | A casa é sua | `moradia` | casa_dela |
| `casa_do_agressor` | A casa é dessa pessoa | `moradia` | casa_dele |
| `rotina_conhecida` | Essa pessoa conhece sua rotina | `rotina` | sim |
| `celular_ok` | Celular só seu | `celular` | sim |
| `sem_celular_seguro` | Sem celular seguro | `celular` | compartilhado, nao |
| `territorio_afastado` | Mora longe dos serviços | `territorio` | rural, comunidade |
| `outros_sofrem_tambem` | Outras pessoas da casa também sofrem | `outros_sofrem` | sim |
| `familia_agressor_pressiona` | A família dessa pessoa pressiona você | `familia_agressor` | sim |
| `rede_pessoas` | Pessoas que ajudam | mapa de pessoas | ajuda |
| `outras_pessoas_agressoras` | Mais alguém também causa mal | mapa de pessoas | machuca |
| `criancas_em_risco` | Crianças ou adolescentes em risco | mapa de pessoas | em_risco |
| `pessoas_em_risco` | Outras pessoas em risco | mapa de pessoas | em_risco |
| `vitima_menor` | Menos de 18 anos | `idade` | menos_18 |
| `vitima_idosa` | 60 anos ou mais | `idade` | 60_mais |
| `gestante_ou_puerpera` | Grávida ou com bebê pequeno | `gestacao` | gestante, pos_parto |
| `depende_cuidado_agressor` | Depende dessa pessoa para cuidados | `depende_cuidado` | sim |
| `precisa_libras` | Atendimento em Libras | `libras` | sim |
| `vitima_trans` | Mulher trans ou travesti | `mulher_trans` | sim |
| `vitima_migrante` | De outro país | `migrante` | sim |
| `renda_ok` | Renda própria | `renda_propria` | sim |
| `sem_renda` | Sem renda própria | `renda_propria` | nao |
| `trabalha_fora` | Trabalha fora de casa | `trabalho` | trabalha |
| `trabalha_ou_estuda` | Trabalha ou estuda | `trabalho` | trabalha, trabalha_casa, estuda |
| `recebe_beneficio` | Recebe benefício social | `beneficio` | sim |
| `agressor_depende_vitima` | Essa pessoa depende de você | `agressor_depende` | dep_dinheiro, dep_moradia, dep_cuidado |
| `documentos_ok` | Documentos com você | `documentos` | sim |
| `documentos_retidos` | Documentos retidos por essa pessoa | `documentos` | retidos |
| `reconhece_ok` | Reconhece o que vive como violência | `reconhece` | sim |
| `nao_reconhece` | Não tem certeza se é violência | `reconhece` | nao, nao_sei |
| `tentou_sair_reagiu` | Tentou se afastar e a violência piorou | `tentativas` | tentou_reacao |
| `tentou_e_voltou` | Tentou se afastar e não conseguiu ficar longe | `tentativas` | tentou_voltou |
| `ja_afastou` | Já se afastou | `tentativas` | ja_afastou |
| `ja_procurou_ajuda` | Já procurou ajuda | `procurou_ajuda` | ajuda_familia, ajuda_policia, ajuda_saude, ajuda_social, ajuda_justica |

## Regras de contexto (podem mudar o nível)

- **R-CTX-ADOLESCENTE-01** (nível 3) — Adolescente que sofre violência de quem mora com ela. Condição: (`vitima_menor` E `coabita` E (`agressao_fisica` OU `ameaca` OU `violencia_sexual`)).
  Fontes: S-ECA, S-LEI-14344, S-LEI-13431. Status: proposta_contexto_revisao_especializada_pendente.
- **R-CTX-CUIDADO-01** (nível 3) — Violência de quem cuida de você. Condição: (`depende_cuidado_agressor` E (`agressao_fisica` OU `ameaca` OU `isolamento` OU `controle_financeiro`)).
  Fontes: S-LBI, S-ESTATUTO-IDOSA, S-LACHS2015. Status: proposta_contexto_revisao_especializada_pendente.
- **R-CTX-IDOSA-01** (nível 3) — Pessoa idosa e quem agride depende dela. Condição: (`vitima_idosa` E `agressor_depende_vitima` E (`agressao_fisica` OU `alcool_drogas` OU `doenca_mental_sem_tratamento` OU `isolamento`)).
  Fontes: S-WHO-ELDER, S-LACHS2015, S-ESTATUTO-IDOSA. Status: proposta_contexto_revisao_especializada_pendente.

Contexto não informado conta como falso nas regras (a regra *espera* o contexto); o painel mostra essas regras como
"dependem de detalhes que você ainda não contou". Provado com Z3: P9 (contexto só acrescenta) e P10 (sem fator de
risco, o contexto sozinho nunca eleva o nível).

## Axiomas de contexto

| Axioma | Se | Então | Nota |
|---|---|---|---|
| AX-15 | `vinculo_intimo` denied | `separacao_recente` negado (não se aplica) | Não se aplica: separação só existe em relação afetiva. Nunca derruba um 'sim' explícito (vira conflito a esclarecer). |
| AX-16 | `vinculo_intimo` denied | `conflito_guarda` negado (não se aplica) | Não se aplica: disputa de guarda, visitas ou pensão é com quem divide a parentalidade. |
| AX-17 | `vinculo_intimo` denied | `filhos_outro_relacionamento` negado (não se aplica) | Não se aplica: 'filhos de outro relacionamento' só faz sentido em relação afetiva. |
| AX-18 | `filhos_com_agressor` confirmed | `filhos` confirmado | Filhos em comum implica ter filhos. |
| AX-19 | `documentos_retidos` confirmed | `controle_financeiro` confirmado | Reter documentos é impedir o acesso a eles (FONAR, Bloco I, item 6). |
| AX-20 | `pat_renda` confirmed | `controle_financeiro` confirmado | Pegar salário, benefício ou pensão é impedir o acesso ao dinheiro (FONAR, Bloco I, item 6). |
| AX-21 | `dig_localizacao` confirmed | `monitoramento_digital` confirmado | Rastrear a localização pelo celular é monitoramento digital. |

## Formas de violência (Lei Maria da Penha, art. 7º)

| Forma | Base legal | Comportamentos que a caracterizam |
|---|---|---|
| Violência física | Lei Maria da Penha, art. 7º, I | Agressões físicas (socos, chutes, tapas, empurrões ou puxões de cabelo); Tentativa de enforcar, sufocar ou estrangular você; Agressão grave (queimadura, facada, tiro, paulada ou tentativa de afogamento); Jogar objetos em você ou usar alguma coisa para te machucar |
| Violência psicológica | Lei Maria da Penha, art. 7º, II | A pessoa que agride já tentou ou ameaçou se matar; Ameaças a você ou à sua família; Ameaça de morte ou frase como "se não for minha, não será de mais ninguém"; Ameaça com arma de fogo ou faca; Humilhar, xingar ou fazer você se sentir sem valor; Dizer que você está louca ou fazer você duvidar da sua memória; Ciúme excessivo e controle sobre a sua vida; Proibir você de ver família e amigos, trabalhar ou estudar; Perseguição, vigilância ou ligações e mensagens insistentes; Trancar você ou impedir que você saia de casa; Ameaçar tirar seus filhos de você; Mexer no seu celular sem permissão, saber sempre onde você está ou controlar suas redes sociais; Rastrear onde você está pelo celular ou por aplicativo |
| Violência sexual | Lei Maria da Penha, art. 7º, III | Ser obrigada a fazer sexo ou atos sexuais contra a sua vontade; Impedir você de usar método para não engravidar, ou recusar camisinha à força; Forçar você a engravidar ou a abortar; Obrigar você a fazer algo sexual em troca de dinheiro ou de favores; Divulgar ou ameaçar divulgar fotos ou vídeos íntimos seus |
| Violência patrimonial | Lei Maria da Penha, art. 7º, IV | Impedir seu acesso a dinheiro, conta bancária ou documentos; Quebrar ou destruir suas coisas, seu celular ou seus documentos; Pegar seu salário, benefício ou pensão; Fazer dívidas, empréstimos ou compras no seu nome; Documentos retidos por essa pessoa |
| Violência moral | Lei Maria da Penha, art. 7º, V | Espalhar mentiras sobre você ou acusar você de coisas que você não fez; Xingar ou humilhar você na frente de outras pessoas ou nas redes sociais; Divulgar ou ameaçar divulgar fotos ou vídeos íntimos seus; Usar perfis falsos ou outras contas para vigiar, ameaçar ou difamar você |
| Violência pelo celular e pela internet | Código Penal, arts. 147-A e 218-C | Mexer no seu celular sem permissão, saber sempre onde você está ou controlar suas redes sociais; Rastrear onde você está pelo celular ou por aplicativo; Divulgar ou ameaçar divulgar fotos ou vídeos íntimos seus; Usar perfis falsos ou outras contas para vigiar, ameaçar ou difamar você |
| Violência vicária | Lei Maria da Penha, art. 7º, VI | Ameaças ou agressões contra filhos, familiares, outras pessoas ou animais; Ameaçar tirar seus filhos de você |

## Conexões entre eixos

| Conexão | Mínimo | Membros | Requer | Fontes |
|---|---|---|---|---|
| Controle sobre a sua vida | 3 | `ciume_controle`, `isolamento`, `perseguicao`, `monitoramento_digital`, `controle_financeiro`, `dig_localizacao`, `psi_trancar`, `psi_ameaca_filhos`, `documentos_retidos` | — | S-MYHILL2019, S-CAMPBELL2003, S-LMP |
| Um momento de mais risco | 2 | `separacao_recente`, `tentou_sair_reagiu`, `conflito_guarda`, `novo_relacionamento_aumento`, `descumpriu_mpu`, `quer_sair`, `obj_sair` | — | S-CAMPBELL2003, S-FONAR-CNJ |
| A violência está aumentando | 2 | `escalada`, `frequencia_alta`, `violencia_recente`, `estrangulamento`, `ameaca_morte` | — | S-CAMPBELL2009, S-FONAR-CNJ |
| O ciclo que se repete | 2 | `ciclo_desculpas`, `ciclo_tensao`, `ciclo_calmaria`, `espera_mudanca`, `tentou_e_voltou` | — | S-IMP-CICLO, S-WALKER1979 |
| O que dificulta se afastar | 2 | `dependencia_financeira`, `sem_renda`, `casa_do_agressor`, `filhos_menores`, `rede_apoio` (ausente), `lugar_seguro` (ausente), `documentos_retidos`, `depende_cuidado_agressor`, `vitima_migrante`, `medo_de_sair` | — | S-HELPSEEKING, S-WHO-LIVES |
| As crianças também são afetadas | 1 | `filhos_presenciaram`, `criancas_em_risco`, `psi_ameaca_filhos`, `conflito_guarda`, `agressao_terceiros` | `filhos` | S-LEI-13431, S-LEI-14344 |
| Condições que pedem cuidado a mais | 1 | `vitima_idosa`, `vitima_menor`, `gestante_ou_puerpera`, `deficiencia_vitima`, `depende_cuidado_agressor`, `precisa_libras`, `local_risco`, `territorio_afastado` | — | S-ESTATUTO-IDOSA, S-ECA, S-LBI, S-FONAR-CNJ |
| Vigilância e exposição pelo celular | 1 | `monitoramento_digital`, `dig_localizacao`, `dig_imagens`, `dig_perfis` | — | S-TECHSAFETY, S-CP |
| Controle sobre seu corpo e sua gravidez | 1 | `sex_contracepcao`, `sex_gravidez_aborto`, `violencia_gravidez` | — | S-LMP, S-MILLER2010 |
| Como isso afeta sua saúde | 2 | `medo_constante`, `sono_dificil`, `tristeza`, `ansiedade`, `culpa_vergonha`, `pensamentos_se_machucar`, `agressao_grave`, `estrangulamento` | — | S-WHO-LIVES |
| Você não precisa ter certeza | 1 | `agressao_fisica`, `ameaca`, `ciume_controle`, `isolamento`, `psi_humilhar`, `psi_duvidar`, `controle_financeiro`, `violencia_sexual`, `monitoramento_digital`, `mor_mentiras` | `nao_reconhece` | S-LMP, S-WHO-LIVES |
| Mais de uma pessoa envolvida | 1 | `outras_pessoas_agressoras`, `familia_agressor_pressiona`, `outros_sofrem_tambem`, `pessoas_em_risco` | — | S-WHO-LIVES |

## Enquadramento legal

| Enquadramento | Vale quando | Direitos (referência) |
|---|---|---|
| Lei Maria da Penha (Lei nº 11.340/2006) | `vinculo_domestico` (mundo aberto: "pode valer" se desconhecido) | Lei Maria da Penha, arts. 12, 18 e 19, § 5º; Lei Maria da Penha, art. 22, II e III; Lei Maria da Penha, art. 22, VIII se (`perseguicao` OU `descumpriu_mpu` OU `separacao_recente` OU `dig_localizacao`); Lei Maria da Penha, art. 22, I se `acesso_arma`; Lei Maria da Penha, art. 22, IV e V se (`filhos_menores` OU `filhos_com_agressor`); Lei Maria da Penha, art. 7º, VI se (`agressao_terceiros` OU `psi_ameaca_filhos` OU `criancas_em_risco`); Lei Maria da Penha, art. 9º, § 7º se `filhos_menores`; Lei Maria da Penha, art. 9º, § 2º, II se `trabalha_fora`; Lei Maria da Penha, art. 23, VI se (`casa_do_agressor` OU `sem_renda` OU `dependencia_financeira`); Lei Maria da Penha, art. 24, I se (`controle_financeiro` OU `pat_destruir` OU `pat_renda` OU `documentos_retidos`); Lei Maria da Penha, art. 14-A se (`vinculo_intimo` E `ja_coabitou`); Lei Maria da Penha, arts. 27 e 28; Lei Maria da Penha, art. 5º, III, e Súmula 600 do STJ se `vinculo_intimo`; Lei Maria da Penha, art. 40-A se (`vinculo_familiar` OU `vinculo_casa` OU `agressora_mulher`); Lei Maria da Penha, art. 5º, parágrafo único se `agressora_mulher`; Lei Maria da Penha, art. 24-A se `registro_anterior`; Lei Maria da Penha, art. 2º se `vitima_migrante` |
| Crimes em qualquer relação (Código Penal) | (`ameaca` OU `perseguicao` OU `psi_humilhar` OU `psi_duvidar` OU `isolamento` OU `ciume_controle` OU `psi_trancar` OU `psi_ameaca_filhos` OU `dig_localizacao` OU `monitoramento_digital` OU `dig_perfis` OU `dig_imagens`) | Código Penal, art. 147-B se (`psi_humilhar` OU `psi_duvidar` OU `isolamento` OU `ciume_controle` OU `psi_trancar` OU `psi_ameaca_filhos`); Código Penal, art. 147-B, parágrafo único se (`dig_imagens` OU `dig_perfis`); Código Penal, art. 147-A se (`perseguicao` OU `dig_localizacao` OU `monitoramento_digital` OU `dig_perfis`); Código Penal, art. 147 se `ameaca`; Código Penal, art. 148 se `psi_trancar`; Código Penal, art. 218-C se `dig_imagens` |
| No trabalho ou na escola (Código Penal) | `contexto_trabalho_escola` | Código Penal, art. 216-A se `assedio_hierarquico`; Código Penal, art. 215-A |
| Estatuto da Pessoa Idosa (Lei nº 10.741/2003) | `vitima_idosa` | Estatuto da Pessoa Idosa, art. 4º; Estatuto da Pessoa Idosa, art. 6º; Estatuto da Pessoa Idosa, art. 19 |
| Estatuto da Criança e do Adolescente (Lei nº 8.069/1990) | `vitima_menor` | ECA, arts. 1º e 4º; ECA, art. 13; Lei nº 13.431/2017, arts. 7º a 9º; Lei nº 14.344/2022 |
| Proteção dos seus filhos (Lei nº 13.431/2017 e Lei nº 14.344/2022) | (`filhos` E (`filhos_presenciaram` OU `criancas_em_risco` OU `psi_ameaca_filhos` OU `agressao_terceiros`)) | Lei nº 13.431/2017, art. 4º, II, c; Lei nº 14.344/2022; Lei Maria da Penha, art. 22, IV se `vinculo_intimo` |
| Estatuto da Pessoa com Deficiência (Lei nº 13.146/2015) | `deficiencia_vitima` | Lei nº 13.146/2015, art. 5º; Lei nº 13.146/2015, art. 7º; Lei nº 13.146/2015, art. 26 |
| Atendimento após violência sexual (Lei nº 12.845/2013) | `violencia_sexual` | Lei nº 12.845/2013, arts. 1º e 3º; Lei nº 12.845/2013, art. 3º, IV e V; Ministério da Saúde se `violencia_ultimos_3_dias`; Lei nº 12.845/2013, art. 3º, IX |
| Mulheres trans e travestis (Superior Tribunal de Justiça) | `vitima_trans` | STJ, Sexta Turma, REsp 1.977.124/SP (2022) |

## Exclusões deliberadas

- **FONAR Parte I, Bloco III, item 23 (cor/raça)** — Minimização de dados (LGPD art. 6º, III): não altera o nível nem as ações no fluxo autônomo. Relevante para estatística institucional, fora do escopo do MVP.
- **FONAR Parte I, Bloco IV, item 25 (tipo de moradia)** — Substituído por perguntas orientadas à ação: 'lugar seguro para ir' e 'aceita acolhimento temporário'.
- **FONAR Parte II (avaliação do profissional)** — Preenchida por profissional da rede; fora do fluxo autônomo da mulher. O modo profissional demonstrativo exibe a trilha técnica, mas não substitui essa parte.
- **Nome, apelido ou qualquer identificador das pessoas do ecomapa** — Minimização (LGPD art. 6º, III): o mapa usa só o tipo de pessoa e o papel; nenhum campo livre.
- **Uso de álcool ou drogas pela mulher** — Risco de estigma e de uso contra ela; não muda o nível nem o plano além do que o cuidado de saúde já cobre.
- **Orientação sexual da mulher** — Não perguntada: o direito relevante (lei vale em relações entre mulheres) é mostrado a partir do gênero de quem agride.
- **Escolaridade** — Não muda nível nem plano; a acessibilidade é tratada pela leitura em voz alta e pela linguagem simples.

