"""Roteiro do vídeo de demonstração da ROSA: cenas, falas (texto para a voz e texto da legenda)."""

VOICE = "pt-BR-ThalitaMultilingualNeural"
RATE = "+10%"

# Cada cena: id, falas [(texto falado, legenda)], folga antes e depois (s), duração mínima (s).
SCENES = [
    {"id": "abertura", "lead": 0.6, "tail": 0.5, "lines": [
        ("Em 2025, o Brasil registrou mil quinhentos e setenta e um feminicídios.", "Em 2025, o Brasil registrou 1.571 feminicídios."),
        ("E mais de quatro mil tentativas: mulheres que ainda podiam ser alcançadas.", "E mais de 4 mil tentativas: mulheres que ainda podiam ser alcançadas."),
    ]},
    {"id": "goias", "lead": 0.3, "tail": 0.6, "lines": [
        ("Os sinais de risco aparecem antes.", "Os sinais de risco aparecem antes."),
        ("Mas, em Goiás, duzentos e dezenove dos duzentos e quarenta e seis municípios não têm delegacia da mulher.", "Mas, em Goiás, 219 dos 246 municípios não têm Delegacia da Mulher."),
    ]},
    {"id": "marca", "lead": 0.2, "tail": 0.5, "lines": [
        ("Esta é a Rosa: Rede de Orientação e Suporte Antiviolência.", "Esta é a ROSA: Rede de Orientação e Suporte Antiviolência."),
    ]},
    {"id": "seguranca", "lead": 0.3, "tail": 0.3, "lines": [
        ("Primeiro, ela confirma se é seguro usar o celular agora.", "Primeiro, ela confirma se é seguro usar o celular agora."),
        ("E pode sair num toque, a qualquer momento.", "E pode sair num toque, a qualquer momento."),
    ]},
    {"id": "texto", "lead": 0.2, "tail": 0.4, "min": 19.0, "lines": [
        ("Ela escreve do jeito dela.", "Ela escreve do jeito dela."),
        ("A inteligência artificial extrai os fatos e mostra o trecho de onde tirou cada um.", "A inteligência artificial extrai os fatos e mostra o trecho de onde tirou cada um."),
        ("Mas nada conta sem ela confirmar, e ela pode corrigir qualquer leitura.", "Mas nada conta sem ela confirmar, e ela pode corrigir qualquer leitura."),
    ]},
    {"id": "perguntas", "lead": 0.2, "tail": 0.3, "lines": [
        ("Depois, só as perguntas que faltam.", "Depois, só as perguntas que faltam."),
        ("Não sei é sempre aceito, e nunca vira não.", "“Não sei” é sempre aceito, e nunca vira “não”."),
    ]},
    {"id": "resultado", "lead": 0.2, "tail": 0.4, "lines": [
        ("Em cinco telas, nível quatro: crítico.", "Em 5 telas, nível 4: crítico."),
        ("Cada motivo vem das regras do Fonar, com a fonte.", "Cada motivo vem das regras do FONAR, com a fonte."),
        ("A IA entende; quem decide são regras auditáveis, verificadas formalmente.", "A IA entende; quem decide são regras auditáveis, verificadas formalmente."),
    ]},
    {"id": "rede", "lead": 0.2, "tail": 0.4, "lines": [
        ("Na rede de apoio, ela combina uma palavra-código com quem confia, pelo próprio celular.", "Na rede de apoio, ela combina uma palavra-código com quem confia, pelo próprio celular."),
        ("A Rosa não envia nada.", "A ROSA não envia nada."),
    ]},
    {"id": "profissional", "lead": 0.2, "tail": 0.4, "lines": [
        ("Na UBS, na UPA ou no CRAS, ela mostra ao profissional um resumo pelos blocos do Fonar, sem repetir a história.", "Na UBS, na UPA ou no CRAS, ela mostra ao profissional um resumo pelos blocos do FONAR, sem repetir a história."),
    ]},
    {"id": "mapa", "lead": 0.2, "tail": 0.6, "lines": [
        ("E chega ao serviço certo: quinhentas e quatro unidades oficiais de Goiás, com a mais próxima calculada no próprio celular.", "E chega ao serviço certo: 504 unidades oficiais de Goiás, com a mais próxima calculada no próprio celular."),
    ]},
    {"id": "sair", "lead": 0.2, "tail": 0.5, "lines": [
        ("Se alguém se aproximar, Sair rápido troca a tela na hora.", "Se alguém se aproximar, “Sair rápido” troca a tela na hora."),
        ("Com o disfarce ligado, a Rosa abre como um caderno de receitas. E nada fica no servidor.", "Com o disfarce ligado, a ROSA abre como um caderno de receitas. E nada fica no servidor."),
    ]},
    {"id": "gestor", "lead": 0.2, "tail": 0.5, "lines": [
        ("Para o gestor, um painel mostra onde a rede falta.", "Para o gestor, um painel mostra onde a rede falta."),
    ]},
    {"id": "evidencias", "lead": 0.2, "tail": 0.5, "lines": [
        ("Medido: noventa e cinco por cento de acerto em teste cego, e trezentas e sessenta falhas injetadas, todas bloqueadas.", "Medido: 95% de acerto em teste cego, e 360 falhas injetadas, todas bloqueadas."),
    ]},
    {"id": "fecho", "lead": 0.3, "tail": 1.8, "lines": [
        ("Rosa. Uma conversa por vez, até a rede certa.", "ROSA. Uma conversa por vez, até a rede certa."),
    ]},
]

GAP = 0.22  # pausa entre falas da mesma cena
