# REDE — especificação da rede de apoio ("Você não está sozinha")

> Decisões técnicas D20 e D21. Status: fase 1 na jornada; fase 2 como **laboratório** no console de demonstração
> (dados fictícios, fora da jornada). Abrir de verdade depende de entidade parceira.

## 1. Problema

Depois da triagem e da análise, a mulher sabe onde está, mas pode continuar sozinha. Isolamento é ao mesmo tempo
consequência e fator de manutenção da violência (o PANORAMA já mede "barreiras" e "rede de apoio"). Apoio de pares é um
dos seis princípios do cuidado informado pelo trauma (SAMHSA, 2014). Mas uma comunidade de vítimas é um alvo: a pessoa
agressora pode se infiltrar, relatos podem reidentificar alguém, e uma plataforma que guarda conversa passa a guardar
dados sensíveis e registros de acesso.

## 2. Princípios (invioláveis)

| # | Princípio | Consequência no desenho |
|---|---|---|
| P1 | **Nada novo no servidor.** | A fase 1 não cria conta, perfil, mensagem, curtida nem contador. A API da rede é estática (mesmo conteúdo para todas). |
| P2 | **Ninguém fala com ninguém pela plataforma.** | Sem chat, fórum, mensagem direta ou comentário. Conexão com pessoas só por serviços verificados ou pela rede que ela já tem. |
| P3 | **Rede dela, no aparelho dela.** | Mensagens prontas e palavra-código são montadas na tela; nada é enviado pelo AEGIS. Ela escolhe se copia. |
| P4 | **Vozes não são pessoas reais.** | Histórias ilustrativas compostas, sinalizadas como tal, sem cidade, idade exata ou detalhes identificáveis; passam pelo léxico do SHIELD. |
| P5 | **Só contato verificado.** | Grupos e acompanhamento vêm do catálogo de serviços, filtrados por capacidade e `verificado`. |
| P6 | **Sair rápido sempre.** | A rede vive dentro do painel; o botão "Sair rápido" e o Esc continuam valendo. |
| P7 | **Proteção de menores.** | Conteúdo dirigido a maiores de 18; para adolescentes, a rede aponta Disque 100 e serviços do ECA. |

## 3. Fase 1 (implementada): três partes

### A. Minha rede (pessoas em quem ela confia)
- Parte do **mapa de pessoas** do PANORAMA: quem foi marcado como "me ajuda" aparece como ponto de partida.
- **Papéis de apoio** ("o que pedir a quem"): guardar uma cópia de documentos, receber os filhos, ficar com uma mala,
  ligar se ela não der notícia, acompanhar ao atendimento. Cada papel tem um exemplo de pedido.
- **Mensagens prontas** em linguagem neutra (pedir conversa, combinar um sinal, pedir companhia ao serviço). Mostradas
  para ler; copiar é opcional e há aviso de que a área de transferência guarda o texto.
- **Palavra-código**: como combinar um sinal com alguém de confiança, com exemplos neutros. Nada é registrado.
- **D22, pessoa de reserva**: cada papel aceita uma pessoa principal e uma reserva ("se essa pessoa não puder").
- **D22, enviar pelo próprio celular**: cada mensagem pronta tem botões SMS e WhatsApp que abrem o aplicativo do
  aparelho com o texto escrito (`sms:` e `wa.me/?text=`). Ela escolhe o contato; o AEGIS não envia nada e não vê o
  número. Aviso: a mensagem fica no histórico do aplicativo.
- **D22, palavra-código montada**: ela escreve a palavra (só na tela) e escolhe o que a pessoa deve fazer (ligar, ir até
  ela, ligar 190); sai uma mensagem pronta para combinar.
- **D22, combinar um horário**: "se eu não der notícia até X, me liga; se eu não atender, chama ajuda e liga 190".
  Sem alarme e sem registro: o combinado fica entre ela e a pessoa.
- **D22, como contar para alguém**: roteiros curtos por tipo de pessoa (família, amizade, vizinhança, trabalho,
  profissional), validados contra os tipos do mapa de pessoas; os do mapa dela aparecem primeiro.
- **D22, guardar o plano**: só se ela tiver criado o cofre (cifrado no aparelho, seção 3D). Sem cofre, o plano some
  ao sair, como antes.

### B. Vozes (leitura)
- Histórias curtas, compostas (não são pessoas reais), uma por vez, sobre: perceber, contar para alguém, ficar com
  segurança, sair com segurança, cuidar dos filhos, recomeçar. Cada uma termina em "o que ajudou".
- Ordem: as que conversam com o vínculo informado aparecem primeiro, sem nunca expor esse vínculo.

### C. Grupos e acompanhamento (ponte)
- Serviços verificados com capacidades `apoio_social`, `rede_especializada`, `apoio_emocional`, `orientacao_juridica`.
- Explica o que cada tipo de lugar oferece (acompanhamento psicossocial, grupos em centros de referência, orientação).
- Entidades novas só entram no catálogo depois de verificação, como qualquer serviço.

### D. Cofre no aparelho (D22, opcional)
- Criado só se ela quiser, com uma senha-frase (mínimo 8 caracteres). Tudo é cifrado no navegador (PBKDF2-SHA-256,
  600 mil iterações → AES-GCM 256) e guardado no IndexedDB com nomes neutros. O servidor nunca recebe nada.
- **Diário de acontecimentos**: data, o que aconteceu, tipos de violência, machucados, quem viu, atendimento e até 12
  fotos (reduzidas e redesenhadas, o que descarta a localização gravada pela câmera). Impressão com aviso.
- **Plano de rede salvo**, palavra-código e com quem combinou horário.
- **Disfarce** "Caderno de Receitas" e **cópia sem internet**, ambos desligados por padrão.
- Tranca após 5 minutos sem uso; "Apagar tudo deste aparelho" remove cofre, fotos, preferências e cópia offline.
- Limite honesto: protege de quem abre o celular e olha; não resiste a perícia sobre senha fraca; quem pode obrigá-la
  a abrir o celular pode obrigá-la a abrir o cofre. Por isso o cofre é opcional e a tela de criação diz isso.

### Compromissos visíveis
A tela diz o que a rede **nunca** faz: pedir nome, guardar o que ela escreveu, mostrar quem mais está usando, mandar
mensagem em nome dela.

## 4. Fase 2: grupos fechados com parceira (laboratório implementado, operação real depende de parceira)

Só com termo de cooperação com entidade da rede de enfrentamento, que passa a ser a controladora dos dados.

1. **Entrada por convite** emitido por um serviço (código de uso único), nunca cadastro aberto.
2. **Apelido gerado pelo sistema**, sem foto, sem localização, sem lista de participantes.
3. **Mediação humana** treinada, com escala de plantão; grupo fechado quando não há mediadora.
4. **Filtro de saída** do SHIELD: bloqueia telefone, endereço, nomes e placas antes de publicar.
5. **Detecção de crise** (o mesmo detector de afeto do AEGIS) que leva a 188/190 e chama a mediadora.
6. **Apagar tudo** com um toque; retenção mínima.
7. **LGPD**: dado sensível (art. 11) com consentimento específico e destacado; relatório de impacto (RIPD) antes de
   abrir; encarregada nomeada. **Marco Civil, art. 15**: provedor de aplicação guarda registros de acesso por 6 meses;
   isso precisa ser dito na entrada, e é a principal razão de a fase 1 não hospedar conversa.

### Laboratório RODA (D21)
Os itens 1 a 6 funcionam no console de demonstração (aba "Rede de apoio, fase 2"), com participantes fictícias:

| Garantia | Como o laboratório faz | Código |
|---|---|---|
| Convite de uso único | Código de 12 caracteres sem letras ambíguas; o servidor guarda só o SHA-256, o prazo (72 h) e o serviço; resgatar apaga o registro; erro único para inválido, expirado ou usado | `backend/aegis/roda/invites.py` |
| Só serviço habilitado convida | Verificado e com acompanhamento (`rede_especializada`, `apoio_social`, `orientacao_juridica`); 190 e serviços pendentes não convidam | `roda/lab.py` |
| Apelido e anonimato | Apelido gerado ("Ipê 27"); a participante é um token aleatório guardado só como hash, sem serviço de origem, IP ou aparelho | `roda/lab.py` |
| Sem mediadora, nada publica | A mensagem volta com "sala fechada" e os canais 180/188/190; nada é guardado | `roda/lab.py` |
| Filtro de saída | Telefone, e-mail, CPF, CEP, endereço, nomes (depurador da FORTRESS), links, perfis, placas e bairro bloqueiam; a autora recebe uma versão sem os identificadores; o original nunca é guardado | `roda/guard.py` |
| Crise | Perigo agora (190) e autolesão com evidência no léxico (188) retêm a mensagem e alertam a mediadora; sinal só do modelo estatístico publica com 188 para a autora e alerta leve (não cala ninguém por sinal fraco) | `roda/guard.py` |
| Conselho arriscado | Léxico do SHIELD (confronto, culpa da vítima) retém para a mediadora | `roda/guard.py` |
| Apagar tudo | Sair remove a participante e todas as mensagens dela, publicadas e retidas | `roda/lab.py` |
| Retenção mínima | Só memória; mensagens expiram (2 h no laboratório); inativas saem em 24 h; limite de 12 participantes | `roda/lab.py` |

As rotas `/api/demo/roda/*` só existem com o acesso de demonstração (em produção sem código, 404). Testes:
`backend/tests/test_roda.py` (27).

## 5. O que fica de fora, de propósito
Fórum aberto, mensagem entre usuárias, perfis, mapa de usuárias, "quem está online", avaliação de serviços por usuárias
(risco de identificação e de difamação), qualquer recurso que exija conta. Também de fora: botão de pânico que envia
localização por servidor do AEGIS (exigiria guardar contatos e posição; o botão oficial depende de medida protetiva e
da polícia) e encontros presenciais sem confirmação do serviço que os realiza.

## 6. Verificação
- Carga da base: `community.json` validado; capacidades existentes; fontes existentes; todos os textos pelo léxico.
- Testes: a rota `/api/rede` não depende de sessão, só lista serviço verificado, e o conteúdo é idêntico entre chamadas.
- Interface: nenhuma chamada de rede ao montar mensagem ou palavra-código.
- D22: roteiros com tipo de pessoa inexistente e combinado sem `{hora}` são recusados na carga (`backend/tests/test_d22.py`);
  no navegador, o cofre cifra, decifra com a senha certa, recusa a errada sem dizer por quê, e "Apagar tudo" zera o
  armazenamento do site.

## 7. Fontes
SAMHSA (2014) — apoio de pares no cuidado informado pelo trauma; barreiras à busca de ajuda
(Robinson et al., 2021, S-HELPSEEKING); myPlan (S-MYPLAN); LGPD (Lei 13.709/2018, art. 11); Marco Civil da Internet (Lei 12.965/2014, art. 15, conferido no texto oficial em
2026-12-04: registros de acesso guardados sob sigilo por 6 meses; entrega só com autorização judicial).
