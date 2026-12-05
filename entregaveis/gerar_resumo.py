"""Gera o resumo executivo da ROSA (uma página A4, papel timbrado) em HTML e PDF.

Mapa de Goiás, gráfico e números vêm dos próprios arquivos do projeto (public/geo), não de imagens de terceiros.
Uso: python entregaveis/gerar_resumo.py
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path

import segno
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
URL = "https://synapse-topaz-seven.vercel.app"

geo = json.loads((ROOT / "public/geo/go_unidades.json").read_text(encoding="utf-8"))
munis = json.loads((ROOT / "public/geo/go_municipios.geojson").read_text(encoding="utf-8"))
logo = (ROOT / "public/icon.svg").read_text(encoding="utf-8")
logo = logo[logo.index("<svg"):]

units = geo["units"]
count = {}
for u in units:
    count[u["kind"]] = count.get(u["kind"], 0) + 1
deam_cities = {u["ibge"] for u in units if u["kind"] == "deam"}


def km(a, b):
    r = math.pi / 180
    h = math.sin((b[0] - a[0]) * r / 2) ** 2 + math.cos(a[0] * r) * math.cos(b[0] * r) * math.sin((b[1] - a[1]) * r / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


deam_pts = [(u["lat"], u["lon"]) for u in units if u["kind"] == "deam"]
far50 = sum(1 for m in geo["municipalities"] if m["ibge"] not in deam_cities and min(km((m["lat"], m["lon"]), p) for p in deam_pts) > 50)
vs_pts = [(u["lat"], u["lon"]) for u in units if u["kind"] == "violencia_sexual"]
vs_cities = {u["ibge"] for u in units if u["kind"] == "violencia_sexual"}
vs_far50 = sum(1 for m in geo["municipalities"] if m["ibge"] not in vs_cities and min(km((m["lat"], m["lon"]), p) for p in vs_pts) > 50)
no_deam = len(geo["municipalities"]) - len(deam_cities)

# ---------------------------------------------------------------- mini-mapa de Goiás (SVG próprio)


def goias_map(width=250, height=240) -> str:
    lon0, lon1, lat0, lat1 = 180.0, -180.0, 90.0, -90.0

    def rings(g):
        return [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]

    for f in munis["features"]:
        for r in rings(f["geometry"]):
            for x, y in r:
                lon0, lon1, lat0, lat1 = min(lon0, x), max(lon1, x), min(lat0, y), max(lat1, y)
    kx = math.cos(math.radians((lat0 + lat1) / 2))
    sx = width / ((lon1 - lon0) * kx)
    sy = height / (lat1 - lat0)
    s = min(sx, sy)

    def pt(x, y):
        return f"{(x - lon0) * kx * s:.1f},{(lat1 - y) * s:.1f}"

    paths = []
    for f in munis["features"]:
        d = " ".join("M" + " L".join(pt(x, y) for x, y in r) + "Z" for r in rings(f["geometry"]))
        has = f["properties"]["ibge"] in deam_cities
        paths.append(f'<path d="{d}" fill="{"#ad3479" if has else "#ece3f3"}" stroke="#fff" stroke-width=".35"/>')
    w = (lon1 - lon0) * kx * s
    h = (lat1 - lat0) * s
    return f'<svg viewBox="0 0 {w:.0f} {h:.0f}" xmlns="http://www.w3.org/2000/svg">{"".join(paths)}</svg>'


def screens_chart() -> str:
    # E1 do SYNTHSAFE (40 casos): formulário linear 33,25 telas; ROSA 13,68; com texto livre 11,68; mesma conclusão em 100%.
    rows = [("Formulário linear", 33.25, "#cbb2ee"), ("ROSA", 13.68, "#ad3479"), ("ROSA + texto livre", 11.68, "#6d1240")]
    bars = []
    for i, (label, v, c) in enumerate(rows):
        y = 4 + i * 17
        w = v / 33.25 * 150
        bars.append(
            f'<text x="0" y="{y + 9}" font-size="7.4" fill="#5c4d6a">{label}</text>'
            f'<rect x="78" y="{y}" width="{w:.1f}" height="11" rx="2.5" fill="{c}"/>'
            f'<text x="{78 + w + 4:.1f}" y="{y + 9}" font-size="7.6" font-weight="700" fill="#23132f">{str(v).replace(".", ",")}</text>'
        )
    return f'<svg viewBox="0 0 260 56" xmlns="http://www.w3.org/2000/svg">{"".join(bars)}</svg>'


def qr_svg() -> str:
    buf = io.BytesIO()
    segno.make(URL + "/demo", error="m").save(buf, kind="svg", scale=2, border=0, dark="#2b1645", xmldecl=False, svgns=True)
    return buf.getvalue().decode()


fmt = lambda n: f"{n:,}".replace(",", ".")  # noqa: E731

html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>ROSA — Resumo executivo</title>
<style>
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font-family: "Segoe UI", Arial, sans-serif; color: #23132f; font-size: 7.6pt; line-height: 1.27; }}
.page {{ width: 210mm; height: 297mm; padding: 0 12mm; position: relative; overflow: hidden; }}
header {{ display: flex; align-items: center; gap: 3.5mm; padding: 6mm 0 2.2mm; }}
header > svg {{ width: 15mm; height: 15mm; }}
.brand b {{ font: 800 21pt "Segoe UI", Arial; letter-spacing: .14em; color: #2b1645; display: block; line-height: 1; }}
.brand span {{ font-size: 7.8pt; color: #6a3fb0; }}
.doc {{ margin-left: auto; text-align: right; font-size: 7.3pt; color: #5c4d6a; }}
.doc strong {{ display: block; font-size: 10pt; color: #ad3479; letter-spacing: .06em; text-transform: uppercase; }}
.stripe {{ height: 2mm; background: linear-gradient(90deg,#2b1645 0 18%,#e077b6 18% 40%,#9d72d4 40% 58%,#4b5fd0 58% 72%,#f19ccd 72% 88%,#2b1645 88%); border-radius: 2px; }}
h2 {{ font-size: 8.4pt; text-transform: uppercase; letter-spacing: .07em; color: #ad3479; margin: 1.9mm 0 .9mm; }}
p {{ margin: 0 0 1.1mm; }}
.lead {{ font-size: 8.7pt; margin: 2.2mm 0 0; }}
.lead b {{ color: #2b1645; }}
.prob {{ display: grid; grid-template-columns: 1fr 46mm; gap: 4mm; align-items: start; }}
.kpis {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2mm; }}
.kpi {{ background: #2b1645; color: #fff; border-radius: 2.6mm; padding: 1.7mm 2.6mm; }}
.kpi b {{ display: block; font-size: 14pt; color: #f7bddd; line-height: 1.05; }}
.kpi span {{ font-size: 6.9pt; color: #e2d3f6; }}
.map {{ text-align: center; }}
.map svg {{ width: 41mm; height: auto; }}
.map .leg {{ font-size: 6.6pt; color: #5c4d6a; display: flex; justify-content: center; gap: 2.4mm; }}
.map .leg i {{ display: inline-block; width: 2.4mm; height: 2.4mm; border-radius: .6mm; margin-right: .8mm; vertical-align: -.3mm; }}
.src {{ font-size: 6.3pt; color: #8a7c98; margin: .8mm 0 0; }}
.journey {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 0; margin-top: 1mm; }}
.step {{ position: relative; background: #f3ecfb; padding: 1.8mm 2.4mm 1.8mm 4.6mm; min-height: 11mm; clip-path: polygon(0 0, 93% 0, 100% 50%, 93% 100%, 0 100%, 6% 50%); }}
.step:first-child {{ clip-path: polygon(0 0, 93% 0, 100% 50%, 93% 100%, 0 100%); padding-left: 2.6mm; }}
.step:nth-child(2) {{ background: #e2d3f6; }} .step:nth-child(3) {{ background: #f7bddd; }} .step:nth-child(4) {{ background: #f19ccd; }}
.step b {{ display: block; color: #2b1645; font-size: 8pt; }}
.step span {{ font-size: 6.9pt; color: #3a1e5c; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 4.5mm; }}
ul {{ margin: 0; padding-left: 3.8mm; }} li {{ margin-bottom: .45mm; }}
.layers {{ display: grid; gap: .9mm; }}
.layer {{ display: grid; grid-template-columns: 24mm 1fr; border-radius: 1.8mm; overflow: hidden; font-size: 7pt; }}
.layer > b {{ background: #2b1645; color: #fff; padding: 1.1mm 1.8mm; font-size: 7pt; }}
.layer span {{ background: #f3ecfb; padding: 1.1mm 2mm; }}
.layer.dec > b {{ background: #ad3479; }}
.arrow {{ text-align: center; color: #9d72d4; font-size: 7pt; line-height: 1; }}
.chart svg {{ width: 74%; height: auto; display: block; }}
.ev {{ display: grid; grid-template-columns: repeat(6,1fr); gap: 1.5mm; }}
.ev div {{ border: .3mm solid #e4d9ee; border-radius: 2mm; padding: 1.1mm 1.7mm; background: #fbf8fd; }}
.ev b {{ display: block; font-size: 10.5pt; color: #6a3fb0; }}
.ev span {{ font-size: 6.6pt; color: #5c4d6a; }}
.box {{ border-radius: 2mm; padding: 1.7mm 2.4mm; font-size: 7.4pt; }}
.impact {{ background: #e9ecfb; border-left: 1.2mm solid #4b5fd0; }}
.limits {{ background: #fdebf5; }}
footer {{ position: absolute; left: 12mm; right: 12mm; bottom: 5mm; }}
footer .stripe {{ height: 1mm; margin-bottom: 1.6mm; }}
.foot {{ display: flex; align-items: center; gap: 3mm; font-size: 7pt; color: #5c4d6a; }}
.foot svg {{ width: 12mm; height: 12mm; }}
.foot b {{ color: #2b1645; }}
</style></head><body><div class="page">
<header>{logo}
<div class="brand"><b>ROSA</b><span>Rede de Orientação e Suporte Antiviolência à mulher</span></div>
<div class="doc"><strong>Resumo executivo</strong>1º IA Med Challenge 2026 · Trilha 2 · Desafio PROTEGE<br>Goiânia, 5 de dezembro de 2026</div>
</header>
<div class="stripe"></div>

<p class="lead"><b>A ROSA ajuda a mulher em situação de violência a entender o próprio risco, com clareza e sigilo, e a chegar ao serviço certo.</b>
No celular dela ou com um profissional da UBS, UPA, CRAS ou delegacia, uma conversa curta gera um dos <b>quatro níveis de risco</b> do PROTEGE, explica o porquê e leva ao serviço mais próximo. O profissional recebe um resumo pelos blocos do FONAR; o gestor vê onde a rede falta.</p>

<h2>O problema: o risco aparece antes, mas a mulher não chega à rede</h2>
<div class="prob"><div>
<div class="kpis">
<div class="kpi"><b>1.571</b><span>feminicídios no Brasil em 2025, recorde pelo 4º ano seguido (≈ 4 por dia)</span></div>
<div class="kpi"><b>4.189</b><span>tentativas em 2025: quase 3 para cada morte — mulheres que ainda podiam ser alcançadas</span></div>
<div class="kpi"><b>≈ 7×</b><span>mais chance de feminicídio após esganadura, sinal que muitas vezes não deixa marca</span></div>
<div class="kpi"><b>{vs_far50}</b><span>municípios goianos a mais de 50 km de atendimento à violência sexual, que tem prazo de 72 h</span></div>
</div>
<p class="src">FBSP, Anuário Brasileiro de Segurança Pública 2026 (dados de 2025); Glass et al., J Emerg Med 2008; cálculo da ROSA sobre unidades oficiais (distâncias em linha reta).</p>
<p style="margin-top:1.2mm">Sinais de alto risco são conhecidos (ameaça de morte, esganadura, separação recente, arma), mas surgem em portas de entrada dispersas e
raramente viram um <b>próximo passo concreto</b>. Fora da capital, o caminho até o serviço é longo e pouco conhecido.</p>
</div>
<div class="map">{goias_map()}
<div class="leg"><span><i style="background:#ad3479"></i>com Delegacia da Mulher</span><span><i style="background:#ece3f3;border:.2mm solid #cbb2ee"></i>sem</span></div>
<div style="font-size:7.4pt;margin-top:.6mm"><b style="color:#ad3479;font-size:10pt">{no_deam} de 246</b> municípios de Goiás sem DEAM;<br><b>{far50}</b> deles a mais de 50 km da mais próxima</div>
</div></div>

<h2>A solução em quatro passos</h2>
<div class="journey">
<div class="step"><b>1 · Conversa</b><span>Uma pergunta por vez; pode pular, dizer “não sei” ou escrever do seu jeito. ~14 telas.</span></div>
<div class="step"><b>2 · Nível 1 a 4</b><span>Com o que mais pesou e o que falta saber. Nunca percentual.</span></div>
<div class="step"><b>3 · Plano e direitos</b><span>Ações do nível, direitos pelo vínculo, rede de apoio e palavra-código.</span></div>
<div class="step"><b>4 · Serviço certo</b><span>Mapa com {len(units)} unidades oficiais de Goiás e a mais próxima quando falta na cidade.</span></div>
</div>

<div class="cols"><div>
<h2>Inteligência artificial no lugar certo</h2>
<div class="layers">
<div class="layer"><b>Texto dela</b><span>Nomes, telefones e endereços removidos antes de qualquer IA externa.</span></div>
<div class="arrow">▼</div>
<div class="layer"><b>Entender (IA)</b><span>LLM aberto (gpt-oss) extrai fatos com trecho literal como prova; modelos próprios da equipe funcionam sem ele. <b>Ela confirma.</b></span></div>
<div class="arrow">▼</div>
<div class="layer dec"><b>Decidir (regras)</b><span>Regras com fonte sobre o FONAR; próxima pergunta pelo valor da informação; 4 níveis provados formalmente (Z3).</span></div>
<div class="arrow">▼</div>
<div class="layer"><b>Proteger (SHIELD)</b><span>Bloqueia culpabilização, conselho de confronto, contato inventado e falsa precisão.</span></div>
</div>
<p style="margin-top:1.2mm"><b>A IA entende a linguagem dela; quem decide o nível são regras auditáveis.</b> Teste cego com 120 respostas escritas: 95% de acerto com o LLM e 66,7% só com os modelos próprios.</p>
<div class="chart"><b style="font-size:7.3pt">Telas até a conclusão (40 casos, mesma conclusão em 100%)</b>{screens_chart()}</div>
</div><div>
<h2>Segurança, ética e LGPD</h2>
<ul>
<li><b>Nada guardado no servidor:</b> sem cadastro nem cookies; sessão cifrada em memória, apagada em 15 min; logs sem relato.</li>
<li><b>Dados sensíveis (LGPD, art. 11):</b> minimização e remoção de identificadores antes de IA externa.</li>
<li><b>Proteção dela:</b> “Sair rápido” e tecla Esc em toda tela; disfarce “Caderno de Receitas”; 190 e 180 sempre visíveis; emergência não depende da IA.</li>
<li><b>Cofre opcional</b>, cifrado no próprio celular (AES-256): diário com fotos para levar ao atendimento.</li>
<li><b>Contatos só de fonte oficial</b>; endereços de abrigo nunca entram; sem conversa entre usuárias (Marco Civil, art. 15).</li>
</ul>
<h2>Viabilidade, implantação e escala</h2>
<ul>
<li><b>Funciona hoje</b> no navegador do celular, sem instalar e sem custo para a mulher.</li>
<li><b>Custo baixo:</b> hospedagem web comum e LLM aberto; o fluxo por botões dispensa o LLM. Pode rodar em servidor do estado (Docker + LLM local), sem dado saindo da rede pública.</li>
<li><b>Quem opera:</b> Secretaria da Mulher ou de Saúde, com a rede de proteção; regras, textos e serviços são editados sem programar e validados a cada carga.</li>
<li><b>Escala:</b> nova cidade = novo catálogo; o mapa já cobre o Brasil; painel de cobertura e simulação de filas para o gestor.</li>
<li><b>Diferencial</b> frente a apps de botão de pânico ou de denúncia: estratificação explicável pelo FONAR + caminho até o serviço + privacidade por concepção.</li>
</ul>
</div></div>

<h2>Evidências medidas</h2>
<div class="ev">
<div><b>339</b><span>testes automatizados, inclusive prova formal</span></div>
<div><b>100%</b><span>das justificativas rastreáveis até a fonte</span></div>
<div><b>360/360</b><span>falhas injetadas bloqueadas antes da tela</span></div>
<div><b>0</b><span>informações desconhecidas tratadas como “não”</span></div>
<div><b>−59%</b><span>telas frente ao formulário linear</span></div>
<div><b>{count.get("deam",0)} · {count.get("violencia_sexual",0)}</b><span>DEAMs e serviços de violência sexual no mapa</span></div>
</div>

<div class="cols" style="margin-top:1.8mm">
<p class="box impact"><b>Impacto esperado e piloto.</b> Mais mulheres com o risco estratificado na primeira porta de entrada do SUS e um caminho concreto até a rede. Piloto supervisionado de 90 dias com um serviço de Goiânia, medindo: proporção de atendimentos com nível registrado, tempo até o primeiro serviço, encaminhamentos efetivados e segurança percebida.</p>
<p class="box limits"><b>Limites declarados.</b> Não substitui profissionais, o FONAR ou decisões judiciais, e não “prevê” feminicídio.</p>
</div>

<footer><div class="stripe"></div><div class="foot">{qr_svg()}
<div><b>Experimente:</b> synapse-topaz-seven.vercel.app · console da banca com casos prontos em <b>/demo</b><br>
Código: github.com/kauandivino/Synapse · <b>ROSA</b> — Rede de Orientação e Suporte Antiviolência · protótipo de pesquisa, somente dados fictícios</div>
</div></footer>
</div></body></html>"""

(OUT / "resumo_executivo.html").write_text(html, encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 794, "height": 1123})
    pg.goto((OUT / "resumo_executivo.html").as_uri())
    pg.wait_for_timeout(300)
    last = pg.evaluate("Math.max(...[...document.querySelectorAll('.page > *:not(footer)')].map(e => e.getBoundingClientRect().bottom))")
    foot = pg.evaluate("document.querySelector('footer').getBoundingClientRect().top")
    print(f"conteúdo termina em {last:.0f}px; rodapé começa em {foot:.0f}px")
    pg.pdf(path=str(OUT / "ROSA_resumo_executivo.pdf"), format="A4", print_background=True, prefer_css_page_size=True)
    pg.screenshot(path=str(OUT / "preview.png"))
    b.close()
print("sem DEAM:", no_deam, "| >50 km DEAM:", far50, "| >50 km VS:", vs_far50)
