"""Grava o vídeo: o palco (build/palco.html) com o app REAL rodando no iframe (servidor local, motor e LLM de verdade).
Captura quadro a quadro pelo screencast do Chromium e registra o início de cada cena para sincronizar a narração.

Uso: python gravar.py   (precisa do `next dev` na porta 3000 e da API na 8000)
"""

import asyncio
import base64
import functools
import http.server
import json
import shutil
import sys
import threading
import time
from pathlib import Path

from playwright.async_api import async_playwright

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
FRAMES = BUILD / "quadros"
APP = "http://localhost:3000"
STAGE_PORT = 3999
PHRASE = "Ontem ele apertou meu pescoço e disse que se eu for embora ele me mata."
GOIANIA = {"latitude": -16.6799, "longitude": -49.2550}

plan = {s["id"]: s for s in json.loads((BUILD / "plano.json").read_text(encoding="utf-8"))}

NEUTRAL = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><body style="margin:0;font-family:Arial,sans-serif;background:#fff;color:#202124">
<div style="padding:18px 16px 10px;border-bottom:1px solid #e3e3e3"><div style="border:1px solid #dadce0;border-radius:24px;padding:12px 18px;font-size:17px">previsão do tempo</div></div>
<div style="padding:22px 18px"><div style="font-size:15px;color:#5f6368">Goiânia, GO · sábado</div>
<div style="display:flex;align-items:center;gap:16px;margin-top:12px"><div style="font-size:58px">☀️</div><div style="font-size:52px">31°C</div></div>
<div style="color:#5f6368;font-size:15px;margin-top:6px">Ensolarado · chuva 10% · umidade 38%</div>
<div style="display:flex;justify-content:space-between;margin-top:26px;font-size:14px;color:#3c4043">
<span>sáb<br>☀️ 31°</span><span>dom<br>⛅ 29°</span><span>seg<br>🌦️ 27°</span><span>ter<br>🌧️ 25°</span><span>qua<br>⛅ 28°</span></div></div></body></html>"""


def serve_stage() -> None:
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(BUILD))
    handler.log_message = lambda *a, **k: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", STAGE_PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()


async def main() -> None:
    serve_stage()
    if FRAMES.exists():
        for f in FRAMES.glob("*.jpg"):
            f.unlink()
    FRAMES.mkdir(parents=True, exist_ok=True)
    log = {"frames": [], "scenes": [], "cuts": []}

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--hide-scrollbars", "--font-render-hinting=none", "--disable-features=LocalNetworkAccessChecks,BlockInsecurePrivateNetworkRequests,PrivateNetworkAccessSendPreflights"])
        ctx = await browser.new_context(
            viewport={"width": 1920, "height": 1080}, device_scale_factor=1, locale="pt-BR", timezone_id="America/Sao_Paulo",
            geolocation=GOIANIA, permissions=["geolocation"],
        )
        # Só na gravação: o app proíbe ser emoldurado (frame-ancestors/X-Frame-Options); tiramos esses cabeçalhos aqui.
        async def strip(route):
            if route.request.resource_type != "document":
                await route.continue_()
                return
            resp = await route.fetch()
            headers = {k: v for k, v in resp.headers.items() if k.lower() not in ("x-frame-options", "content-security-policy")}
            await route.fulfill(response=resp, headers=headers)

        await ctx.route(f"{APP}/**", strip)
        # "Sair rápido" leva a uma busca de previsão do tempo; na gravação, uma página neutra local faz esse papel.
        await ctx.route("https://www.google.com/**", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=NEUTRAL))
        # Disfarce ligado só quando o endereço pede (cena "sair").
        await ctx.add_init_script("try{if(location.search.indexOf('disfarce')>=0)localStorage.setItem('caderno.ui','1')}catch(e){}")

        # Aquece as rotas do next dev (compilação) fora da gravação.
        warm = await ctx.new_page()
        for path in ("/", "/mapa", "/demo", "/cofre"):
            await warm.goto(APP + path, wait_until="networkidle", timeout=120_000)
        # Painel do gestor: captura da tela real (o mapa WebGL dele trava o screencast se ficar ao vivo no palco).
        await warm.set_viewport_size({"width": 1440, "height": 810})
        await warm.goto(APP + "/demo", wait_until="networkidle")
        await warm.get_by_role("button", name="Cobertura em Goiás (mapa)").click(timeout=60_000)
        await warm.evaluate("document.querySelector('nav.tabs').scrollIntoView({block: 'start'})")
        await warm.wait_for_timeout(4000)
        await warm.screenshot(path=str(BUILD / "gestor.png"))
        await warm.close()

        page = await ctx.new_page()
        page.on("console", lambda m: m.type == "error" and print("console:", m.text[:200]))
        await page.goto(f"http://127.0.0.1:{STAGE_PORT}/palco.html")
        app_el = await page.query_selector("#app")
        await page.evaluate(f"document.querySelector('#app').src = '{APP}/'")
        await page.evaluate(f"document.querySelector('#app2').src = '{APP}/mapa'")
        await page.wait_for_timeout(500)
        app = await app_el.content_frame()
        mapa = await (await page.query_selector("#app2")).content_frame()
        disfarce = await (await page.query_selector("#app3")).content_frame()
        await mapa.get_by_role("button", name="Perto de mim").wait_for(timeout=60_000)
        await app.get_by_role("button", name="Quero conversar").wait_for(timeout=60_000)
        await page.wait_for_timeout(2500)
        await page.evaluate("stage.card('abertura'); document.querySelector('#c-abertura .num').textContent='0'")
        await page.wait_for_timeout(300)

        # ------------------------------------------------------------ captura
        cdp = await ctx.new_cdp_session(page)

        def on_frame(p):
            i = len(log["frames"])
            (FRAMES / f"{i:05d}.jpg").write_bytes(base64.b64decode(p["data"]))
            log["frames"].append(p["metadata"]["timestamp"])
            asyncio.ensure_future(cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]}))

        cdp.on("Page.screencastFrame", on_frame)
        await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
        await asyncio.sleep(0.6)

        t_start = time.time()
        log["t_start"] = t_start

        async def tap(loc, click=True, pause=0.14):
            await visible(loc)
            b = await loc.bounding_box()
            await page.evaluate(f"stage.tap({b['x'] + b['width'] / 2}, {b['y'] + b['height'] / 2})")
            await asyncio.sleep(pause)
            if click:
                await loc.click()

        async def visible(loc, block="center"):
            await loc.wait_for(state="visible", timeout=45_000)
            b = await loc.bounding_box()
            if b is None or b["y"] < 150 or b["y"] + b["height"] > 960:
                await loc.evaluate(f"(el) => el.scrollIntoView({{behavior: 'smooth', block: '{block}'}})")
                await asyncio.sleep(0.75)

        async def spot(loc, ms=1400):
            await visible(loc)
            b = await loc.bounding_box()
            await page.evaluate(f"stage.spot({json.dumps(b)}, {ms})")

        async def scroll(dy, smooth=True):
            await app.evaluate(f"window.scrollBy({{top: {dy}, behavior: '{'smooth' if smooth else 'instant'}'}})")

        def esc(s):
            return json.dumps(s, ensure_ascii=False)

        for sid in ["abertura", "goias", "marca", "seguranca", "texto", "perguntas", "resultado", "rede", "profissional", "mapa", "sair", "gestor", "evidencias", "fecho"]:
            sc = plan[sid]
            if False and sid == "gestor":
                # Cenas finais num palco limpo (sem os apps ao vivo, que deixam o screencast irregular); o intervalo é cortado na montagem.
                cut0 = time.time()
                await cdp.send("Page.stopScreencast")
                page2 = await ctx.new_page()
                await page2.goto(f"http://127.0.0.1:{STAGE_PORT}/palco.html")
                await page2.bring_to_front()
                await page2.wait_for_function("document.querySelector('#gestor').complete")
                await page2.evaluate("document.querySelectorAll('.laptop,.phone,.panel,.cap,.badge').forEach((e) => e.style.transition = 'none');"
                                     "document.body.classList.add('laptop'); stage.panel('Para o gestor', 'Onde a <em>rede falta</em>', 'Critério · Viabilidade')")
                await page2.wait_for_timeout(700)
                await page.close()
                page = page2
                cdp = await ctx.new_cdp_session(page)
                cdp.on("Page.screencastFrame", on_frame)
                await cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 1080, "everyNthFrame": 1})
                await asyncio.sleep(0.5)
                await page.evaluate("document.querySelectorAll('.laptop,.phone,.panel,.cap,.badge').forEach((e) => e.style.transition = '')")
                log["cuts"].append([cut0 - t_start, time.time() - t_start])
            s0 = time.time()
            log["scenes"].append({"id": sid, "start": s0 - t_start})
            L = [ln["start"] for ln in sc["lines"]]

            async def at(t, s0=s0):
                d = s0 + t - time.time()
                if d > 0:
                    await asyncio.sleep(d)

            await page.evaluate(f"stage.captions({json.dumps(sc['lines'], ensure_ascii=False)})")
            print(f"[{s0 - t_start:6.2f}] {sid}")

            if sid == "abertura":
                await page.evaluate("stage.card('abertura')")
                await at(L[1])
                await page.evaluate("stage.show('#c-abertura .two')")
            elif sid == "goias":
                await page.evaluate("stage.card('goias')")
                await at(L[1] - 0.2)
                await page.evaluate("stage.show('#c-goias .txt')")
            elif sid == "marca":
                await page.evaluate("stage.card('marca')")
            elif sid == "seguranca":
                await page.evaluate("stage.card(null); stage.panel('Segurança primeiro', 'Antes de qualquer <em>pergunta</em>', 'Critério · Segurança')")
                await at(0.9)
                await tap(app.get_by_role("button", name="Quero conversar"))
                await page.evaluate("stage.item('<span class=n>1</span><span>Pergunta de segurança antes de tudo</span>')")
                await at(L[1] - 0.1)
                await spot(app.get_by_role("button", name="Sair rápido").first, 1700)
                await page.evaluate("stage.item('<span class=n>2</span><span>“Sair rápido” e tecla Esc em toda tela</span>')")
                await at(L[1] + 1.0)
                await page.evaluate("stage.item('<span class=n>3</span><span>190 e 180 sempre à vista · sem cadastro, sem cookies</span>')")
                await at(sc["dur"] - 0.55)
                await tap(app.locator(".question-card .options button").first)
            elif sid == "texto":
                await page.evaluate("stage.panel('Inteligência artificial', 'Do texto dela a <em>fatos com prova</em>', 'Critério · Inteligência artificial')")
                await at(0.5)
                await tap(app.get_by_role("button", name="Prefiro contar com minhas palavras"))
                await page.evaluate("stage.item('<span class=n>1</span><span>Nomes, telefones e endereços saem antes de qualquer IA externa</span>')")
                box = app.locator("textarea#relato")
                await box.wait_for()
                await asyncio.sleep(0.3)
                await box.press_sequentially(PHRASE, delay=34)
                await asyncio.sleep(0.25)
                await tap(app.get_by_role("button", name="Enviar"))
                await page.evaluate("stage.item('<span class=n>2</span><span>LLM aberto (gpt-oss-120b) extrai os fatos e o trecho literal</span>')")
                cands = app.locator(".service.candidate")
                await cands.first.wait_for(timeout=45_000)
                await asyncio.sleep(0.2)
                await visible(cands.first, "start")
                n = await cands.count()
                facts = []
                for i in range(n):
                    c = cands.nth(i)
                    full = await c.inner_text()
                    ex = await c.locator(".excerpt").all_inner_texts()
                    excerpt = ex[0].split("“", 1)[-1].rstrip("”") if ex else ""
                    if "Sua resposta" in full:
                        facts.append(("Perigo neste momento", excerpt, True))
                    else:
                        label = (await c.locator("strong").first.inner_text()).strip()
                        facts.append((label, excerpt, "neste momento" in label.lower()))
                print("   fatos:", facts)
                for i, (label, excerpt, _) in enumerate(facts[:3]):
                    short = label if len(label) < 64 else label[:61].rsplit(" ", 1)[0] + "…"
                    html = f"<span><span class=lbl>{short}</span><span class=q>“<mark>{excerpt}</mark>”</span></span><span class=st>confirmar?</span>"
                    await page.evaluate(f"stage.item({esc(html)}, 'fact', 'f{i}')")
                    await asyncio.sleep(0.35)
                await at(L[2])
                for i, (label, _, wrong) in enumerate(facts):
                    c = cands.nth(i)
                    await tap(c.get_by_role("button", name="Não é isso" if wrong else "Está certo"))
                    await page.evaluate(f"stage.setItem('f{i}', {esc('no' if wrong else 'ok')}, {esc('ela corrigiu' if wrong else 'ela confirmou')})")
                    await asyncio.sleep(0.55)
                await at(sc["dur"] - 0.6)
                await tap(app.get_by_role("button", name="Continuar"))
            elif sid == "perguntas":
                await page.evaluate("stage.panel('Entrevista adaptativa', 'Só o que <em>falta saber</em>', 'Critério · Inteligência artificial')")
                bond = app.get_by_role("button", name="Namorado(a), marido")
                await bond.wait_for(timeout=30_000)
                await page.evaluate("stage.item('<span class=n>1</span><span>A próxima pergunta é a que mais esclarece o risco</span>')")
                await at(1.1)
                await tap(bond)
                await page.evaluate("stage.item('<span class=n>2</span><span>“Não sei” é aceito e nunca vira “não”</span>')")
                nao_sei = app.get_by_role("button", name="Não sei", exact=True)
                await nao_sei.wait_for(timeout=30_000)
                await at(L[1])
                await spot(nao_sei, 1500)
                await at(L[1] + 1.2)
                await page.evaluate("stage.item('<span class=n>3</span><span>5 telas até o resultado · formulário linear: 33</span>', 'big')")
                await at(sc["dur"] - 0.45)
                await tap(app.get_by_role("button", name="Sim", exact=True))
            elif sid == "resultado":
                await page.evaluate("stage.panel('Decisão por regras', 'Nível 4 de 4 · <em>Crítico</em>', 'Critérios · IA · Segurança')")
                await app.locator("#nivel-titulo").wait_for(timeout=30_000)
                await app.evaluate("window.scrollTo({top: 0})")
                factors = await app.locator("p.small:has-text('O que mais pesou')").first.inner_text()
                factors = factors.split(":", 1)[-1].strip()
                print("   pesou:", factors)
                await page.evaluate("stage.item('<span class=n>1</span><span>Nível pelas regras do FONAR, com fonte em cada motivo</span>')")
                await at(L[1])
                await page.evaluate(f"stage.item({esc('<span class=n>2</span><span>O que mais pesou: ' + factors + '</span>')})")
                await scroll(330)
                await at(L[2])
                await page.evaluate("stage.item('<span class=n>3</span><span>8 propriedades provadas formalmente (Z3) · SHIELD barra confronto e culpa</span>')")
                await scroll(360)
                await at(sc["dur"] - 0.6)
                await tap(app.get_by_role("button", name="ver rede de apoio"))
            elif sid == "rede":
                await page.evaluate("stage.panel('Rede de apoio', 'Ela no <em>controle</em>', 'Critério · Impacto')")

                async def rede_panel():
                    await page.evaluate("stage.item('<span class=n>1</span><span>Palavra-código combinada com quem ela confia</span>')")
                    await at(2.8)
                    await page.evaluate("stage.item('<span class=n>2</span><span>Abre o SMS ou o WhatsApp dela, com a mensagem pronta</span>')")
                    await at(L[1] - 0.2)
                    await page.evaluate("stage.item('<span class=n>3</span><span>A ROSA não envia nada e não vê o contato</span>')")

                panel_task = asyncio.create_task(rede_panel())
                chip = app.get_by_role("button", name="Comprou o fermento?")
                await chip.wait_for(timeout=30_000)
                await tap(chip)
                await asyncio.sleep(0.5)
                section = app.locator("section, div.card").filter(has=chip).last
                acts = section.locator("[aria-label='O que a pessoa deve fazer'] button")
                if await acts.count():
                    await tap(acts.first)
                await panel_task
                await at(sc["dur"] - 0.7)
                await app.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                await asyncio.sleep(0.45)
                await tap(app.get_by_role("button", name="Levar para o atendimento"))
            elif sid == "profissional":
                await page.evaluate("stage.panel('Para o profissional', 'Resumo pelos blocos do <em>FONAR</em>', 'Critério · Impacto')")
                await page.evaluate("stage.item('<span class=n>1</span><span>Porta de entrada: UBS, UPA, CRAS ou delegacia</span>')")
                await at(1.6)
                await scroll(420)
                await page.evaluate("stage.item('<span class=n>2</span><span>Ela não precisa repetir a história</span>')")
                await at(3.6)
                await scroll(420)
                await page.evaluate("stage.item('<span class=n>3</span><span>Nada é baixado, salvo ou enviado</span>')")
            elif sid == "mapa":
                await page.evaluate("stage.screen('app2'); stage.panel('O serviço certo', '<em>504</em> unidades oficiais em Goiás', 'Critério · Escalabilidade')")
                near = mapa.get_by_role("button", name="Perto de mim")
                await page.evaluate("stage.item('<span class=n>1</span><span>Delegacia da Mulher, CREAS, Defensoria, saúde e urgência</span>')")
                await at(1.4)
                await tap(near)
                await page.evaluate("stage.item('<span class=n>2</span><span>A distância é calculada no próprio celular</span>')")
                await at(3.4)
                await mapa.evaluate("window.scrollBy({top: 520, behavior: 'smooth'})")
                await at(4.4)
                await page.evaluate("stage.item('<span class=n>3</span><span>Nova cidade = novo catálogo; o mapa já cobre o Brasil</span>')")
            elif sid == "sair":
                await page.evaluate("stage.panel('Proteção e LGPD', 'Ninguém precisa <em>saber</em>', 'Critério · Segurança e LGPD')")
                await mapa.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
                await at(0.8)
                exit_btn = mapa.get_by_role("button", name="Sair rápido").first
                b = await exit_btn.bounding_box()
                await page.evaluate(f"stage.tap({b['x'] + b['width'] / 2}, {b['y'] + b['height'] / 2})")
                await asyncio.sleep(0.14)
                await exit_btn.click()
                await page.evaluate(f"document.querySelector('#app3').src = '{APP}/?disfarce=1'")
                await page.evaluate("stage.item('<span class=n>1</span><span>“Sair rápido”: a tela vira uma busca comum</span>')")
                await disfarce.get_by_text("Bolo de cenoura").first.wait_for(timeout=30_000)
                await at(L[1] - 0.1)
                await page.evaluate("stage.screen('app3')")
                await page.evaluate("stage.item('<span class=n>2</span><span>Disfarce “Caderno de Receitas”: só a senha dela abre</span>')")
                await at(L[1] + 2.4)
                await page.evaluate("stage.item('<span class=n>3</span><span>Sessão cifrada só na memória · nada guardado no servidor</span>')")
            elif sid == "gestor":
                await page.evaluate("stage.card('gestor')")
            elif sid == "evidencias":
                await page.evaluate("stage.laptop(false); stage.card('evid')")
            elif sid == "fecho":
                await page.evaluate("stage.card('fecho')")

            await at(sc["dur"])

        log["t_end"] = time.time() - t_start
        await asyncio.sleep(0.3)
        await cdp.send("Page.stopScreencast")
        await asyncio.sleep(0.5)
        await browser.close()

    (BUILD / "gravacao.json").write_text(json.dumps(log), encoding="utf-8")
    print(f"quadros: {len(log['frames'])} · duração {log['t_end']:.2f}s")


asyncio.run(main())
