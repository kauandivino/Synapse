"""Gera o deck do pitch da ROSA (HTML 1920×1080 → PDF) com a identidade do resumo e do vídeo."""

import base64
import io
import json
import math
import sys
from pathlib import Path

import segno
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
URL = "https://synapse-topaz-seven.vercel.app"
sys.path.insert(0, str(ROOT / "entregaveis" / "video"))
from palco import goias_map, logo  # noqa: E402

geo = json.loads((ROOT / "public/geo/go_unidades.json").read_text(encoding="utf-8"))


def img(name: str) -> str:
    p = HERE / "img" / name
    mime = "image/png" if p.suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}"


def qr(size=220) -> str:
    buf = io.BytesIO()
    segno.make(URL + "/demo", error="m").save(buf, kind="svg", scale=6, border=2, dark="#2b1645", light="#ffffff", xmldecl=False, svgns=True)
    return buf.getvalue().decode().replace("<svg", f'<svg class="qr" style="width:{size}px;height:{size}px"', 1)


def phone(name: str, w=400) -> str:
    return f'<div class="phone" style="width:{w}px"><img src="{img(name)}" alt=""></div>'


LOGO = logo.replace("<svg", '<svg class="logo"', 1)
MAP = goias_map()

CSS = """
@page { size: 1920px 1080px; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Segoe UI", Arial, sans-serif; color: #fff; }
.s { width: 1920px; height: 1080px; position: relative; overflow: hidden; page-break-after: always; padding: 120px 140px 100px;
  background: radial-gradient(1400px 1000px at 25% 35%, #3b1f57 0%, #2b1645 48%, #1a0b29 100%); }
.s::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 10px;
  background: linear-gradient(90deg, #ad3479 0 20%, #cbb2ee 20% 40%, #9aa9f2 40% 60%, #f19ccd 60% 80%, #6a3fb0 80%); }
.mark { position: absolute; right: 140px; top: 46px; display: flex; gap: 12px; align-items: center; font-weight: 800; letter-spacing: .24em; font-size: 22px; color: #e6d7f5; }
.mark svg { width: 38px; height: 38px; }
.crit { position: absolute; left: 140px; top: 52px; font-size: 19px; letter-spacing: .16em; text-transform: uppercase; color: #cbb2ee; font-weight: 700; }
.crit::before { content: "●"; color: #f19ccd; margin-right: 10px; }
.num { position: absolute; right: 140px; bottom: 44px; font-size: 18px; color: #8f7aa8; }
.src { position: absolute; left: 140px; bottom: 44px; font-size: 18px; color: #9d89b5; max-width: 1400px; }
h1 { font-size: 78px; line-height: 1.04; font-weight: 800; letter-spacing: -.015em; margin: 0; max-width: 1300px; }
h1 em, .hl { font-style: normal; color: #f19ccd; }
.lead { font-size: 34px; line-height: 1.4; color: #e6d7f5; margin-top: 28px; max-width: 1050px; }
.phone { border-radius: 46px; background: #0b0612; padding: 12px; box-shadow: 0 40px 90px rgba(0,0,0,.5), inset 0 0 0 2px #3c2a4f; }
.phone img { width: 100%; display: block; border-radius: 36px; }
.qr { border-radius: 16px; display: block; }
.row { display: flex; align-items: center; }

/* 1 capa */
.cover { display: flex; flex-direction: column; justify-content: center; }
.cover .logo { width: 210px; height: 210px; }
.cover .w { font-size: 170px; font-weight: 800; letter-spacing: .26em; line-height: 1; margin-top: 30px; }
.cover .f { font-size: 40px; color: #e6d7f5; margin-top: 14px; }
.cover .t { font-size: 54px; font-weight: 700; margin-top: 70px; }
.cover .ev { position: absolute; left: 140px; bottom: 56px; font-size: 22px; color: #b9a6cf; letter-spacing: .04em; }

/* 2 número */
.giant { font-size: 330px; font-weight: 800; letter-spacing: -.04em; line-height: .9; }
.giant-sub { font-size: 48px; color: #e6d7f5; margin-top: 26px; }
.giant-sub b { color: #f19ccd; }
.second { margin-top: 90px; font-size: 44px; color: #fff; }
.second b { font-size: 80px; color: #f19ccd; margin-right: 14px; }

/* 3 linha do tempo */
.tl { position: relative; display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 110px; }
.tl::before { content: ""; position: absolute; left: 0; right: 12%; top: 19px; height: 3px; background: linear-gradient(90deg, #cbb2ee, #f19ccd 70%, rgba(241,156,205,.15)); }
.tl div { position: relative; padding-right: 50px; }
.tl i { display: block; width: 40px; height: 40px; border-radius: 50%; background: #2b1645; border: 4px solid #f19ccd; margin-bottom: 34px; }
.tl .gap i { border-style: dashed; border-color: #8f7aa8; }
.tl b { display: block; font-size: 40px; font-weight: 800; }
.tl span { display: block; font-size: 28px; color: #d9c8ee; margin-top: 12px; line-height: 1.35; }
.tl .gap b { color: #8f7aa8; }
.tl .end b { color: #f19ccd; }
.aside { position: absolute; right: 140px; top: 220px; text-align: right; }
.aside b { display: block; font-size: 150px; font-weight: 800; color: #f19ccd; line-height: 1; }
.aside span { font-size: 26px; color: #e6d7f5; display: block; max-width: 420px; margin-left: auto; margin-top: 8px; }

/* 4 mapa */
.mapwrap { position: absolute; left: 110px; top: 150px; }
.mapwrap .gomap { height: 830px; width: auto; }
.gomap .m { fill: #e9dcf5; stroke: #2b1645; stroke-width: .9; }
.gomap .m.d { fill: #ad3479; }
.maptxt { position: absolute; left: 1060px; top: 280px; }
.maptxt .big { font-size: 210px; font-weight: 800; line-height: .9; letter-spacing: -.03em; }
.maptxt .big small { font-size: 90px; color: #cbb2ee; }
.maptxt .lab { font-size: 44px; line-height: 1.25; margin-top: 20px; color: #e6d7f5; }
.maptxt .sub { font-size: 32px; color: #f19ccd; margin-top: 46px; }
.legend { font-size: 22px; color: #cbb2ee; margin-top: 50px; }
.legend i { display: inline-block; width: 20px; height: 20px; border-radius: 5px; vertical-align: -3px; margin: 0 10px 0 0; }

/* 5 jornada */
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 60px; margin-top: 120px; }
.steps div { border-top: 3px solid #f19ccd; padding-top: 34px; }
.steps div:nth-child(2) { border-color: #cbb2ee; } .steps div:nth-child(3) { border-color: #9aa9f2; } .steps div:nth-child(4) { border-color: #ad3479; }
.steps em { font-style: normal; display: block; font-size: 100px; font-weight: 800; color: rgba(241,156,205,.9); line-height: 1; }
.steps b { display: block; font-size: 42px; margin-top: 22px; }
.steps span { display: block; font-size: 28px; color: #d9c8ee; margin-top: 14px; line-height: 1.35; }

/* 6 demo */
.demo { display: flex; align-items: center; gap: 120px; height: 100%; }
.demo .k { font-size: 26px; letter-spacing: .2em; text-transform: uppercase; color: #f19ccd; font-weight: 800; }
.demo h1 { font-size: 110px; margin-top: 20px; }
.demo .url { font-size: 30px; color: #e6d7f5; margin-top: 50px; display: flex; gap: 30px; align-items: center; }
.demo .url b { color: #fff; font-size: 34px; }
.demo .q { font-size: 34px; margin-top: 46px; color: #e6d7f5; font-style: italic; max-width: 900px; line-height: 1.4; }

/* 7 IA */
.flow { display: flex; align-items: flex-start; margin-top: 90px; width: 1080px; }
.flow div { flex: 1; position: relative; padding-right: 70px; }
.flow div:not(:last-child)::after { content: "→"; position: absolute; right: 18px; top: 6px; font-size: 44px; color: #8f7aa8; }
.flow b { display: block; font-size: 40px; font-weight: 800; }
.flow .ai b { color: #f19ccd; }
.flow .rule b { color: #9aa9f2; }
.flow span { display: block; font-size: 25px; color: #d9c8ee; margin-top: 14px; line-height: 1.35; }
.right-phone { position: absolute; right: 140px; top: 120px; }
.claim { margin-top: 90px; font-size: 36px; line-height: 1.45; color: #e6d7f5; max-width: 1020px; }
.claim b { color: #fff; }

/* 8 segurança */
.safe { display: grid; grid-template-columns: repeat(2, 470px); column-gap: 80px; row-gap: 58px; margin-top: 90px; }
.safe > div { display: flex; gap: 24px; align-items: flex-start; }
.safe svg { flex: none; width: 54px; height: 54px; stroke: #f19ccd; fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
.safe b { display: block; font-size: 34px; }
.safe span { display: block; font-size: 25px; color: #d9c8ee; margin-top: 6px; line-height: 1.35; }

/* 9 evidências */
.ev4 { display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 140px; }
.ev4 div { padding-right: 40px; }
.ev4 div + div { border-left: 2px solid rgba(203,178,238,.25); padding-left: 50px; }
.ev4 b { display: block; font-size: 104px; font-weight: 800; letter-spacing: -.03em; line-height: 1; }
.ev4 div:first-child b { color: #f19ccd; }
.ev4 span { display: block; font-size: 29px; color: #e6d7f5; margin-top: 22px; line-height: 1.35; }

/* 10 três usuários */
.three { display: flex; gap: 90px; align-items: flex-end; margin-top: 60px; }
.three figure { margin: 0; }
.three figcaption { margin-top: 30px; }
.three figcaption b { display: block; font-size: 38px; }
.three figcaption span { display: block; font-size: 25px; color: #d9c8ee; margin-top: 8px; }
.laptop { border-radius: 20px; background: #0b0612; padding: 12px 12px 22px; box-shadow: 0 40px 90px rgba(0,0,0,.5), inset 0 0 0 2px #3c2a4f; width: 820px; }
.laptop img { width: 100%; display: block; border-radius: 10px; }

/* 11 viável */
.facts { margin-top: 80px; width: 1640px; }
.facts div { display: grid; grid-template-columns: 330px 1fr; padding: 30px 0; border-bottom: 1px solid rgba(203,178,238,.22); }
.facts div:first-child { border-top: 1px solid rgba(203,178,238,.22); }
.facts b { font-size: 34px; color: #f19ccd; }
.facts span { font-size: 32px; color: #f3ecfa; line-height: 1.4; }

/* 12 fecho */
.close { display: flex; flex-direction: column; justify-content: center; height: 100%; }
.close .ask { font-size: 30px; letter-spacing: .2em; text-transform: uppercase; color: #f19ccd; font-weight: 800; }
.close h1 { font-size: 92px; margin-top: 24px; max-width: 1350px; }
.close .bottom { display: flex; align-items: center; gap: 60px; margin-top: 90px; }
.close .logo { width: 150px; height: 150px; }
.close .w { font-size: 64px; font-weight: 800; letter-spacing: .26em; }
.close .t { font-size: 30px; color: #e6d7f5; }
.close .qrbox { margin-left: auto; display: flex; gap: 30px; align-items: center; font-size: 26px; color: #e6d7f5; }
"""

ICON = {
    "sair": '<svg viewBox="0 0 24 24"><path d="M15 4h4v16h-4M10 8l-4 4 4 4M6 12h10"/></svg>',
    "disfarce": '<svg viewBox="0 0 24 24"><path d="M4 5h11a3 3 0 0 1 3 3v12H7a3 3 0 0 1-3-3z"/><path d="M8 9h6M8 13h6"/></svg>',
    "nuvem": '<svg viewBox="0 0 24 24"><path d="M7 18a4 4 0 0 1-.5-8A6 6 0 0 1 18 9a4.5 4.5 0 0 1 0 9z"/><path d="M4 4l16 16"/></svg>',
    "cadeado": '<svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>',
    "selo": '<svg viewBox="0 0 24 24"><path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6z"/><path d="M9 12l2 2 4-4"/></svg>',
    "pessoas": '<svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0"/><path d="M16 5l5 5M21 5l-5 5"/></svg>',
}


def slide(n: int, body: str, crit: str = "", src: str = "", mark: bool = True) -> str:
    return (f'<section class="s">{f"<div class=crit>{crit}</div>" if crit else ""}'
            f'{f"<div class=mark>{logo}ROSA</div>" if mark else ""}{body}'
            f'{f"<div class=src>{src}</div>" if src else ""}<div class="num">{n:02d}</div></section>')


S = []
S.append(f"""<section class="s cover">{LOGO}<div class="w">ROSA</div><div class="f">Rede de Orientação e Suporte Antiviolência</div>
<div class="t">Uma conversa por vez, <span class="hl">até a rede certa.</span></div>
<div class="ev">1º IA Med Challenge 2026 · Trilha 2 · Desafio PROTEGE</div></section>""")

S.append(slide(2, """<div style="margin-top:60px"><div class="giant">1.571</div>
<div class="giant-sub">feminicídios no Brasil em 2025 — <b>quatro por dia</b>.</div>
<div class="second"><b>4.189</b>tentativas: mulheres que ainda podiam ser alcançadas.</div></div>""",
               crit="Impacto", src="Fórum Brasileiro de Segurança Pública, Anuário 2026 (dados de 2025)."))

S.append(slide(3, """<h1>O risco aparece <em>antes</em>.<br>O caminho até a rede, não.</h1>
<div class="tl">
<div><i></i><b>O sinal</b><span>ameaça de morte, esganadura, separação recente</span></div>
<div><i></i><b>A porta de entrada</b><span>UBS, UPA, CRAS ou delegacia</span></div>
<div class="gap"><i></i><b>O vazio</b><span>sem estratificação, sem próximo passo concreto</span></div>
<div class="end"><i></i><b>O desfecho</b><span>que poderia ter sido evitado</span></div></div>
<div class="aside" style="top:auto;bottom:150px"><b>≈ 7×</b><span>mais chance de feminicídio após uma esganadura</span></div>""",
               crit="Impacto", src="Glass et al., J Emerg Med 2008 (razão de chances 7,48)."))

S.append(slide(4, f"""<div class="mapwrap">{MAP}</div>
<div class="maptxt"><div class="big">219 <small>de 246</small></div><div class="lab">municípios de Goiás<br>sem Delegacia da Mulher</div>
<div class="sub">120 deles a mais de 50 km da mais próxima</div>
<div class="legend"><i style="background:#ad3479"></i>com Delegacia da Mulher &nbsp;&nbsp; <i style="background:#e9dcf5"></i>sem</div></div>""",
               crit="Impacto", src="Cálculo da ROSA sobre as 504 unidades oficiais do catálogo (SSP-GO, CNES, IBGE); distâncias em linha reta."))

S.append(slide(5, """<h1>Da primeira conversa ao <em>serviço certo</em>.</h1>
<div class="steps">
<div><em>1</em><b>Conversa</b><span>uma pergunta por vez, ou o texto dela, do jeito dela</span></div>
<div><em>2</em><b>Nível 1 a 4</b><span>os níveis do PROTEGE, com o porquê de cada um</span></div>
<div><em>3</em><b>Plano</b><span>ações do nível, direitos e rede de apoio</span></div>
<div><em>4</em><b>Serviço</b><span>a unidade oficial mais próxima, no mapa</span></div></div>""", crit="Solução"))

S.append(slide(6, f"""<div class="demo"><div style="flex:1"><div class="k">Demonstração ao vivo</div>
<h1>Vamos ver <em>funcionando</em>.</h1>
<div class="q">“Ontem ele apertou meu pescoço e disse que se eu for embora ele me mata.”</div>
<div class="url">{qr(170)}<div><b>synapse-topaz-seven.vercel.app</b><br>casos prontos para a banca em /demo</div></div></div>
{phone("resultado.jpg", 400)}</div>""", crit="MVP"))

S.append(slide(7, f"""<h1>A IA entende.<br><em>Regras auditáveis</em> decidem.</h1>
<div class="flow">
<div><b>Texto dela</b><span>nomes e telefones removidos antes</span></div>
<div class="ai"><b>Entender</b><span>LLM aberto extrai fatos com o trecho literal</span></div>
<div class="rule"><b>Decidir</b><span>regras do FONAR, 8 propriedades provadas (Z3)</span></div>
<div><b>Proteger</b><span>SHIELD barra confronto, culpa e contato inventado</span></div></div>
<div class="claim"><b>Nada conta sem ela confirmar.</b> Aqui, a IA leu “perigo agora”; ela corrigiu.</div>
<div class="right-phone">{phone("confirm.jpg", 390)}</div>""", crit="Inteligência artificial"))

S.append(slide(8, f"""<h1>Segura por <em>concepção</em>.</h1>
<div class="safe">
<div>{ICON["sair"]}<div><b>Sair rápido</b><span>botão e tecla Esc em toda tela</span></div></div>
<div>{ICON["disfarce"]}<div><b>Disfarce</b><span>abre como “Caderno de Receitas”</span></div></div>
<div>{ICON["nuvem"]}<div><b>Nada no servidor</b><span>sem cadastro; sessão cifrada só na memória</span></div></div>
<div>{ICON["cadeado"]}<div><b>Cofre no aparelho</b><span>diário e fotos com AES-256, opcional</span></div></div>
<div>{ICON["selo"]}<div><b>Só fonte oficial</b><span>contato não verificado nunca aparece</span></div></div>
<div>{ICON["pessoas"]}<div><b>LGPD, art. 11</b><span>dado sensível minimizado; sem conversa entre usuárias</span></div></div></div>
<div class="right-phone">{phone("disfarce.jpg", 390)}</div>""", crit="Segurança, ética e LGPD"))

S.append(slide(9, """<h1>Medido, <em>não prometido</em>.</h1>
<div class="ev4">
<div><b>95%</b><span>de acerto em teste cego com 120 respostas escritas</span></div>
<div><b>360/360</b><span>falhas injetadas bloqueadas antes da tela</span></div>
<div><b>339</b><span>testes automatizados, com prova formal</span></div>
<div><b>−59%</b><span>telas frente ao formulário linear, mesma conclusão</span></div></div>""",
               crit="Evidência", src="Casos sintéticos: conformidade e robustez computacional, não validação clínica. Regras de contexto aguardam revisão especializada."))

S.append(slide(10, f"""<h1>Uma base, <em>três usuários</em>.</h1>
<div class="three">
<figure>{phone("seguranca.jpg", 300)}<figcaption><b>A mulher</b><span>orientação no tempo dela</span></figcaption></figure>
<figure>{phone("profissional.jpg", 300)}<figcaption><b>O profissional</b><span>resumo pelos blocos do FONAR</span></figcaption></figure>
<figure><div class="laptop"><img src="{img("gestor.png")}" alt=""></div><figcaption><b>O gestor</b><span>onde a rede falta, município a município</span></figcaption></figure></div>""",
               crit="Impacto · Viabilidade"))

S.append(slide(11, """<h1>Pronta para um <em>piloto</em>.</h1>
<div class="facts">
<div><b>Quem opera</b><span>Secretaria da Mulher ou da Saúde; textos, regras e serviços editáveis sem programar</span></div>
<div><b>Custo</b><span>roda no navegador, sem instalar; hospedagem comum ou servidor do estado com LLM local</span></div>
<div><b>Escala</b><span>nova cidade = novo catálogo oficial; o mapa já cobre o Brasil</span></div>
<div><b>Piloto, 90 dias</b><span>um serviço de Goiânia: nível registrado, tempo até o primeiro serviço, encaminhamentos efetivados</span></div></div>""",
               crit="Viabilidade · Escalabilidade"))

S.append(f"""<section class="s"><div class="close"><div class="ask">O nosso pedido</div>
<h1>Um piloto com um serviço da rede de <em>Goiânia</em>.</h1>
<div class="bottom">{LOGO}<div><div class="w">ROSA</div><div class="t">Uma conversa por vez, até a rede certa.</div></div>
<div class="qrbox">{qr(190)}<div><b style="color:#fff">synapse-topaz-seven.vercel.app</b><br>github.com/kauandivino/Synapse</div></div></div></div>
<div class="num">12</div></section>""")

html = f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>ROSA — Pitch</title><style>{CSS}</style></head><body>{"".join(S)}</body></html>'
(HERE / "ROSA_pitch.html").write_text(html, encoding="utf-8")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1920, "height": 1080})
    p.goto((HERE / "ROSA_pitch.html").as_uri())
    p.wait_for_timeout(500)
    p.pdf(path=str(HERE.parent / "ROSA_pitch.pdf"), width="1920px", height="1080px", print_background=True)
    for i, el in enumerate(p.query_selector_all("section.s")):
        el.screenshot(path=str(HERE / "img" / f"_s{i + 1:02d}.png"))
    b.close()
print("ok")
