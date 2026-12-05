"""Monta o palco 1920×1080 do vídeo (build/palco.html): celular com o app real em iframe, painel de bastidores,
legendas, cartelas de abertura/evidências/fecho. Tudo com a identidade do papel timbrado da ROSA."""

import io
import json
import math
from pathlib import Path

import segno

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = HERE / "build"
URL = "https://synapse-topaz-seven.vercel.app"

geo = json.loads((ROOT / "public/geo/go_unidades.json").read_text(encoding="utf-8"))
munis = json.loads((ROOT / "public/geo/go_municipios.geojson").read_text(encoding="utf-8"))
logo = (ROOT / "public/icon.svg").read_text(encoding="utf-8")
logo = logo[logo.index("<svg"):]
deam = {u["ibge"] for u in geo["units"] if u["kind"] == "deam"}
n_units = len(geo["units"])
n_munis = len(geo["municipalities"])


def goias_map() -> str:
    def rings(g):
        return [g["coordinates"][0]] if g["type"] == "Polygon" else [p[0] for p in g["coordinates"]]

    lon0, lon1, lat0, lat1 = 180.0, -180.0, 90.0, -90.0
    for f in munis["features"]:
        for r in rings(f["geometry"]):
            for x, y in r:
                lon0, lon1, lat0, lat1 = min(lon0, x), max(lon1, x), min(lat0, y), max(lat1, y)
    kx = math.cos(math.radians((lat0 + lat1) / 2))
    s = 700 / (lat1 - lat0)

    def pt(x, y):
        return f"{(x - lon0) * kx * s:.1f},{(lat1 - y) * s:.1f}"

    paths = []
    order = 0
    for f in munis["features"]:
        d = " ".join("M" + " L".join(pt(x, y) for x, y in r) + "Z" for r in rings(f["geometry"]))
        if f["properties"]["ibge"] in deam:
            paths.append(f'<path class="m d" style="--i:{order}" d="{d}"/>')
            order += 1
        else:
            paths.append(f'<path class="m" d="{d}"/>')
    w, h = (lon1 - lon0) * kx * s, (lat1 - lat0) * s
    return f'<svg class="gomap" viewBox="0 0 {w:.0f} {h:.0f}" xmlns="http://www.w3.org/2000/svg">{"".join(paths)}</svg>'


def qr_svg() -> str:
    buf = io.BytesIO()
    segno.make(URL + "/demo", error="m").save(buf, kind="svg", scale=6, border=2, dark="#2b1645", light="#ffffff", xmldecl=False, svgns=True)
    return buf.getvalue().decode()


CSS = """
* { box-sizing: border-box; }
html, body { margin: 0; width: 1920px; height: 1080px; overflow: hidden; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #fff; background: radial-gradient(1200px 900px at 22% 45%, #3b1f57 0%, #2b1645 45%, #1c0d2c 100%); }
.stripe { position: absolute; left: 0; right: 0; top: 0; height: 8px; display: flex; z-index: 50; }
.stripe i { flex: 1; } .stripe i:nth-child(1){background:#ad3479} .stripe i:nth-child(2){background:#cbb2ee} .stripe i:nth-child(3){background:#9aa9f2} .stripe i:nth-child(4){background:#f19ccd} .stripe i:nth-child(5){background:#6a3fb0}
.tag { position: absolute; left: 150px; top: 30px; font-size: 19px; color: #d9c8ee; letter-spacing: .02em; display: flex; gap: 10px; align-items: center; }
.tag b { width: 10px; height: 10px; border-radius: 50%; background: #f19ccd; display: inline-block; box-shadow: 0 0 0 4px rgba(241,156,205,.25); }
.brand { position: absolute; right: 80px; top: 26px; display: flex; gap: 12px; align-items: center; font-weight: 800; letter-spacing: .22em; font-size: 24px; }
.brand svg { width: 42px; height: 42px; }

/* celular */
.phone { position: absolute; left: 150px; top: 78px; width: 445px; height: 935px; border-radius: 58px; background: #0b0612; padding: 12px;
  box-shadow: 0 40px 90px rgba(0,0,0,.55), inset 0 0 0 2px #3c2a4f; transition: opacity .5s; }
.phone .screen { width: 421px; height: 911px; border-radius: 46px; overflow: hidden; background: #fff; position: relative; }
.phone iframe { border: 0; width: 421px; height: 911px; display: block; background: #fff; position: absolute; left: 0; top: 0; opacity: 0; pointer-events: none; transition: opacity .35s; }
.phone iframe.on { opacity: 1; pointer-events: auto; }
.phone .dim { position: absolute; inset: 0; background: #fff; opacity: 0; transition: opacity .35s; pointer-events: none; }
.phone.loading .dim { opacity: 1; }
body.laptop .phone { opacity: 0; }

/* notebook (painel do gestor) */
.laptop { position: absolute; left: 90px; top: 170px; width: 1104px; height: 650px; border-radius: 22px; background: #0b0612; padding: 12px 12px 24px;
  box-shadow: 0 40px 90px rgba(0,0,0,.55), inset 0 0 0 2px #3c2a4f; opacity: 0; transform: translateX(60px) scale(.96); transition: opacity .6s, transform .6s; }
.laptop .screen { width: 1080px; height: 608px; overflow: hidden; border-radius: 10px; background: #fff; }
.laptop img { display: block; width: 1080px; height: 608px; object-fit: cover; object-position: top; transform-origin: 30% 20%; }
body.laptop .laptop img { animation: kb 4s ease-out forwards; } @keyframes kb { from { transform: scale(1); } to { transform: scale(1.06); } }
.laptop { pointer-events: none; } body.laptop .laptop { opacity: 1; transform: none; }
body.laptop .phone { pointer-events: none; }

/* painel de bastidores */
.panel { position: absolute; left: 700px; top: 150px; width: 1110px; transition: left .6s, width .6s; }
body.laptop .panel { left: 1250px; width: 600px; }
.kicker { color: #f19ccd; font-weight: 800; letter-spacing: .18em; font-size: 23px; text-transform: uppercase; }
.title { font-size: 58px; font-weight: 800; line-height: 1.08; margin: 14px 0 34px; letter-spacing: -.01em; }
body.laptop .title { font-size: 48px; }
.title em { font-style: normal; color: #f19ccd; }
.items { display: flex; flex-direction: column; gap: 16px; }
.item { background: rgba(255,255,255,.07); border: 1px solid rgba(203,178,238,.22); border-radius: 18px; padding: 18px 24px; font-size: 27px; line-height: 1.3; color: #efe6f8;
  display: flex; gap: 16px; align-items: flex-start; opacity: 0; transform: translateY(18px); transition: opacity .45s, transform .45s, background .4s, border-color .4s; }
.item.on { opacity: 1; transform: none; }
.item .n { flex: none; width: 38px; height: 38px; border-radius: 50%; background: #ad3479; color: #fff; font-weight: 800; font-size: 21px; display: grid; place-items: center; margin-top: 1px; }
.item.fact { background: rgba(255,255,255,.96); color: #23132f; border-color: transparent; }
.item.fact .lbl { font-weight: 700; font-size: 24px; }
.item.fact .q { display: block; margin-top: 6px; font-size: 23px; color: #5c4d6a; }
.item.fact mark { background: #f8d4e8; color: #6d1240; padding: 0 6px; border-radius: 6px; font-weight: 700; }
.item.fact .st { margin-left: auto; flex: none; font-size: 20px; font-weight: 800; padding: 6px 12px; border-radius: 999px; background: #efe6f8; color: #6a3fb0; align-self: center; }
.item.fact.ok .st { background: #d9f2e3; color: #17663a; }
.item.fact.no { background: rgba(255,255,255,.55); }
.item.fact.no .lbl { text-decoration: line-through; }
.item.fact.no .st { background: #fde2e2; color: #9b1c1c; }
.item.big { font-size: 30px; font-weight: 700; color: #fff; background: rgba(173,52,121,.35); border-color: rgba(241,156,205,.5); }
.badge { position: absolute; right: 80px; top: 92px; font-size: 20px; font-weight: 700; color: #2b1645; background: #cbb2ee; border-radius: 999px; padding: 8px 18px;
  opacity: 0; transform: translateY(-8px); transition: opacity .4s, transform .4s; }
.badge.on { opacity: 1; transform: none; }

/* legenda */
.cap { position: absolute; left: 700px; width: 1110px; bottom: 54px; min-height: 120px; display: flex; z-index: 45; align-items: flex-end; transition: left .6s, width .6s; }
body.laptop .cap { left: 1250px; width: 600px; }
body.full .cap { left: 260px; width: 1400px; justify-content: center; text-align: center; }
.cap span { display: inline-block; font-size: 33px; line-height: 1.32; font-weight: 600; color: #fff; background: rgba(15,6,24,.72); padding: 10px 20px; border-radius: 12px;
  box-decoration-break: clone; -webkit-box-decoration-break: clone; opacity: 0; transition: opacity .18s; }
.cap span.on { opacity: 1; }

/* toque e destaque */
.tap { position: absolute; width: 56px; height: 56px; margin: -28px 0 0 -28px; border-radius: 50%; background: rgba(173,52,121,.35); border: 3px solid #ad3479; z-index: 40;
  pointer-events: none; animation: tap .7s ease-out forwards; }
@keyframes tap { 0% { transform: scale(.4); opacity: 1; } 60% { opacity: .9; } 100% { transform: scale(1.5); opacity: 0; } }
.spot { position: absolute; border: 4px solid #f19ccd; border-radius: 16px; z-index: 39; pointer-events: none; box-shadow: 0 0 0 8px rgba(241,156,205,.25);
  animation: spot 1s ease-in-out infinite alternate; transition: opacity .3s; }
@keyframes spot { from { box-shadow: 0 0 0 4px rgba(241,156,205,.35); } to { box-shadow: 0 0 0 14px rgba(241,156,205,.08); } }

/* cartelas de tela cheia */
.card { position: absolute; inset: 0; z-index: 30; background: radial-gradient(1300px 900px at 50% 40%, #3b1f57 0%, #2b1645 50%, #1a0b29 100%);
  opacity: 0; pointer-events: none; transition: opacity .55s; display: flex; align-items: center; justify-content: center; }
.card.on { opacity: 1; }
.src { position: absolute; left: 0; right: 0; bottom: 205px; text-align: center; font-size: 19px; color: #b9a6cf; }
#c-abertura .num { font-size: 230px; font-weight: 800; letter-spacing: -.03em; line-height: 1; color: #fff; text-align: center; }
#c-abertura .sub { font-size: 40px; color: #e6d7f5; text-align: center; margin-top: 12px; }
#c-abertura .sub b { color: #f19ccd; }
#c-abertura .two { margin-top: 46px; font-size: 44px; text-align: center; color: #fff; opacity: 0; transform: translateY(16px); transition: opacity .6s, transform .6s; }
#c-abertura .two.on { opacity: 1; transform: none; }
#c-abertura .two b { color: #f19ccd; font-size: 64px; }
#c-goias { justify-content: flex-start; padding-left: 230px; gap: 110px; }
.gomap { height: 760px; width: auto; }
.gomap .m { fill: #4a3166; stroke: #2b1645; stroke-width: .9; transition: fill .5s; }
.gomap.lit .m { fill: #e9dcf5; }
.gomap.lit .m.d { fill: #ad3479; transition-delay: calc(var(--i) * 28ms); }
#c-goias .txt { max-width: 640px; opacity: 0; transition: opacity .6s; }
#c-goias .txt.on { opacity: 1; }
#c-goias .big { font-size: 150px; font-weight: 800; line-height: 1; letter-spacing: -.02em; }
#c-goias .big small { font-size: 70px; color: #cbb2ee; }
#c-goias .lab { font-size: 40px; color: #e6d7f5; margin-top: 16px; line-height: 1.25; }
#c-goias .leg { margin-top: 40px; display: flex; gap: 28px; font-size: 24px; color: #d9c8ee; }
#c-goias .leg i { display: inline-block; width: 22px; height: 22px; border-radius: 5px; vertical-align: -3px; margin-right: 8px; }
#c-goias .src { bottom: 205px; }
#c-marca { flex-direction: column; }
#c-marca svg { width: 260px; height: 260px; transform: scale(.85); opacity: 0; transition: transform 1s cubic-bezier(.2,.8,.2,1), opacity .8s; }
#c-marca .w { font-size: 120px; font-weight: 800; letter-spacing: .3em; margin: 26px 0 0 .3em; opacity: 0; transition: opacity .8s .25s; }
#c-marca .f { font-size: 40px; color: #e6d7f5; margin-top: 8px; opacity: 0; transition: opacity .8s .6s; }
#c-marca.on svg { transform: none; opacity: 1; } #c-marca.on .w, #c-marca.on .f { opacity: 1; }
#c-evid { flex-direction: column; gap: 46px; }
#c-gestor { justify-content: flex-start; padding-left: 90px; gap: 60px; background: radial-gradient(1200px 900px at 22% 45%, #3b1f57 0%, #2b1645 45%, #1c0d2c 100%); }
#c-gestor .lap { width: 1104px; height: 650px; border-radius: 22px; background: #0b0612; padding: 12px 12px 24px; box-shadow: 0 40px 90px rgba(0,0,0,.55), inset 0 0 0 2px #3c2a4f; overflow: hidden; }
#c-gestor .lap img { display: block; width: 1080px; height: 608px; object-fit: cover; object-position: top; border-radius: 10px; transform-origin: 30% 20%; }
#c-gestor.on .lap img { animation: kb 4s ease-out forwards; }
#c-gestor .gtxt { width: 600px; } #c-gestor .title { font-size: 50px; } #c-gestor .item { margin-bottom: 16px; font-size: 26px; }
#c-gestor .gbadge { position: absolute; right: 80px; top: 92px; font-size: 20px; font-weight: 700; color: #2b1645; background: #cbb2ee; border-radius: 999px; padding: 8px 18px; }
#c-evid h2 { margin: 0; font-size: 30px; color: #f19ccd; letter-spacing: .18em; text-transform: uppercase; }
#c-evid .tiles { display: grid; grid-template-columns: repeat(4, 360px); gap: 28px; }
#c-evid .t { background: rgba(255,255,255,.07); border: 1px solid rgba(203,178,238,.3); border-radius: 26px; padding: 34px 30px; min-height: 270px;
  opacity: 0; transform: translateY(24px); transition: opacity .5s, transform .5s; }
#c-evid .t.on { opacity: 1; transform: none; }
#c-evid .t b { display: block; font-size: 92px; line-height: 1; font-weight: 800; letter-spacing: -.02em; }
#c-evid .t span { display: block; margin-top: 18px; font-size: 27px; line-height: 1.3; color: #e6d7f5; }
#c-evid .t:nth-child(1) b { color: #f19ccd; }
#c-evid .note { font-size: 21px; color: #b9a6cf; }
#c-fecho { flex-direction: column; }
#c-fecho .row { display: flex; align-items: center; gap: 70px; }
#c-fecho svg.logo { width: 230px; height: 230px; }
#c-fecho .w { font-size: 110px; font-weight: 800; letter-spacing: .28em; }
#c-fecho .f { font-size: 30px; color: #e6d7f5; margin-top: 4px; }
#c-fecho .tl { font-size: 50px; font-weight: 700; margin-top: 60px; }
#c-fecho .tl em { font-style: normal; color: #f19ccd; }
#c-fecho .bottom { margin-top: 56px; display: flex; align-items: center; gap: 34px; font-size: 28px; color: #e6d7f5; }
#c-fecho .bottom .qr svg { width: 150px; height: 150px; border-radius: 14px; display: block; }
#c-fecho .bottom b { color: #fff; font-size: 34px; }
"""

JS = r"""
const $ = (s) => document.querySelector(s);
const timers = [];
const later = (ms, fn) => timers.push(setTimeout(fn, ms));
window.stage = {
  card(id) {
    document.querySelectorAll('.card').forEach((c) => c.classList.toggle('on', c.id === 'c-' + id));
    document.body.classList.toggle('full', !!id);
    if (id === 'abertura') {
      const el = $('#c-abertura .num'); const t0 = performance.now();
      const step = (t) => { const k = Math.min(1, (t - t0) / 1700); const e = 1 - Math.pow(1 - k, 3);
        el.textContent = Math.round(1571 * e).toLocaleString('pt-BR'); if (k < 1) requestAnimationFrame(step); };
      requestAnimationFrame(step);
    }
    if (id === 'goias') later(350, () => $('.gomap').classList.add('lit'));
    if (id === 'evid') document.querySelectorAll('#c-evid .t').forEach((t, i) => later(250 + i * 380, () => t.classList.add('on')));
  },
  show(sel) { $(sel).classList.add('on'); },
  panel(kicker, title, badge) {
    const p = $('.panel');
    $('.kicker').textContent = kicker; $('.title').innerHTML = title; $('.items').innerHTML = '';
    p.animate([{ opacity: 0, transform: 'translateY(10px)' }, { opacity: 1, transform: 'none' }], { duration: 420, easing: 'ease-out' });
    const b = $('.badge'); b.classList.remove('on');
    if (badge) setTimeout(() => { b.textContent = badge; b.classList.add('on'); }, 500);
  },
  item(html, cls = '', id = '') {
    const d = document.createElement('div'); d.className = 'item ' + cls; if (id) d.id = id; d.innerHTML = html;
    $('.items').appendChild(d); requestAnimationFrame(() => requestAnimationFrame(() => d.classList.add('on')));
  },
  setItem(id, cls, status) { const d = document.getElementById(id); if (!d) return; d.classList.add(cls); const st = d.querySelector('.st'); if (st && status) st.textContent = status; },
  captions(lines) {
    const box = $('.cap'); box.innerHTML = '';
    lines.forEach((l) => {
      const s = document.createElement('span'); s.textContent = l.caption; box.appendChild(s); s.style.display = 'none';
      later(l.start * 1000, () => { box.querySelectorAll('span').forEach((o) => { o.classList.remove('on'); o.style.display = 'none'; }); s.style.display = 'inline-block'; requestAnimationFrame(() => s.classList.add('on')); });
      later((l.start + l.dur + 0.15) * 1000, () => s.classList.remove('on'));
    });
  },
  tap(x, y) { const d = document.createElement('div'); d.className = 'tap'; d.style.left = x + 'px'; d.style.top = y + 'px'; document.body.appendChild(d); setTimeout(() => d.remove(), 900); },
  spot(b, ms) { const d = document.createElement('div'); d.className = 'spot'; const pad = 8;
    Object.assign(d.style, { left: (b.x - pad) + 'px', top: (b.y - pad) + 'px', width: (b.width + 2 * pad) + 'px', height: (b.height + 2 * pad) + 'px' });
    document.body.appendChild(d); setTimeout(() => { d.style.opacity = 0; setTimeout(() => d.remove(), 350); }, ms); },
  screen(id) { document.querySelectorAll('.phone iframe').forEach((f) => f.classList.toggle('on', f.id === id)); },
  loading(on) { $('.phone').classList.toggle('loading', on); },
  laptop(on) { document.body.classList.toggle('laptop', on); },
};
"""


def build() -> Path:
    BUILD.mkdir(parents=True, exist_ok=True)
    pct = lambda n: f"{n:,}".replace(",", ".")  # noqa: E731
    html = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>ROSA — vídeo</title><style>{CSS}</style></head><body>
<div class="stripe"><i></i><i></i><i></i><i></i><i></i></div>
<div class="tag"><b></b>Gravação real do protótipo · dados fictícios</div>
<div class="brand">{logo.replace('<svg', '<svg aria-hidden="true"', 1)}ROSA</div>
<div class="badge"></div>
<div class="phone"><div class="screen"><iframe id="app" class="scr on" allow="geolocation; clipboard-write"></iframe><iframe id="app2" class="scr" allow="geolocation; clipboard-write"></iframe><iframe id="app3" class="scr" allow="geolocation; clipboard-write"></iframe><div class="dim"></div></div></div>

<div class="panel"><div class="kicker"></div><div class="title"></div><div class="items"></div></div>
<div class="cap"></div>

<section class="card" id="c-abertura"><div>
  <div class="num">0</div>
  <div class="sub">feminicídios no Brasil em 2025 · <b>≈ 4 por dia</b></div>
  <div class="two"><b>4.189</b> tentativas: mulheres que ainda podiam ser alcançadas</div>
</div><div class="src">Fonte: Fórum Brasileiro de Segurança Pública, Anuário 2026 (dados de 2025)</div></section>

<section class="card" id="c-goias">{goias_map()}
  <div class="txt"><div class="big">219 <small>de {n_munis}</small></div><div class="lab">municípios de Goiás <b>sem Delegacia da Mulher</b></div>
  <div class="leg"><span><i style="background:#ad3479"></i>com Delegacia da Mulher</span><span><i style="background:#e9dcf5"></i>sem</span></div></div>
  <div class="src">Cálculo da ROSA sobre as unidades oficiais do catálogo (SSP-GO, CNES, IBGE)</div></section>

<section class="card" id="c-marca">{logo}<div class="w">ROSA</div><div class="f">Rede de Orientação e Suporte Antiviolência</div></section>

<section class="card" id="c-gestor"><div class="lap"><img src="gestor.png" alt=""></div><div class="gtxt"><div class="kicker">Para o gestor</div><div class="title">Onde a <em>rede falta</em></div><div class="item on"><span class="n">1</span><span>Cobertura por município, a partir do catálogo oficial</span></div><div class="item on"><span class="n">2</span><span>Distância até a Delegacia da Mulher e a saúde</span></div></div><div class="gbadge">Critério · Viabilidade</div></section>
<section class="card" id="c-evid"><h2>Medido, não prometido</h2><div class="tiles">
  <div class="t"><b>95%</b><span>de acerto em teste cego com 120 respostas escritas</span></div>
  <div class="t"><b>360/360</b><span>falhas injetadas bloqueadas antes da tela</span></div>
  <div class="t"><b>339</b><span>testes automatizados, com prova formal (Z3)</span></div>
  <div class="t"><b>−59%</b><span>telas frente ao formulário linear, mesma conclusão</span></div>
</div><div class="note">Casos sintéticos: conformidade e robustez computacional, não validação clínica.</div></section>

<section class="card" id="c-fecho"><div class="row">{logo.replace('<svg', '<svg class="logo"', 1)}<div><div class="w">ROSA</div><div class="f">Rede de Orientação e Suporte Antiviolência</div></div></div>
  <div class="tl">Uma conversa por vez, <em>até a rede certa.</em></div>
  <div class="bottom"><div class="qr">{qr_svg()}</div><div><b>synapse-topaz-seven.vercel.app</b><br>console da banca com casos prontos em /demo<br>1º IA Med Challenge 2026 · Trilha 2 · Desafio PROTEGE</div></div></section>
<script>{JS}</script></body></html>"""
    out = BUILD / "palco.html"
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build(), n_units, n_munis, n_munis - len(deam))
