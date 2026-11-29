"""Prueba de instalación de EVAU (1.10.0): instalable para Chrome, oferta en la pantalla de acceso y en Ajustes,
pasos para iPhone, «Ahora no», nada dentro de la app instalada y apertura sin internet.
Uso: python3 herramientas/prueba_instalar.py   (Playwright + Chrome; ruta de Chrome en la variable CHROME)"""
import asyncio, pathlib, subprocess, sys, time, os, tempfile
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = 'http://localhost:8768/index.html'
FALSO = "window.__p=0;window.__aviso=()=>{const e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>{window.__p++};e.userChoice=Promise.resolve({outcome:'dismissed'});dispatchEvent(e)};"
IOS = 'delete Window.prototype.onbeforeinstallprompt;delete window.onbeforeinstallprompt;addEventListener("beforeinstallprompt",e=>e.stopImmediatePropagation(),true);'
APP_INST = "const mm=matchMedia.bind(window);window.matchMedia=q=>/display-mode: standalone/.test(q)?{matches:true,addEventListener(){},removeEventListener(){}}:mm(q);"
UA_IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1'
ok = []
def chk(n, c, extra=''):
    ok.append(bool(c)); print(('OK   ' if c else 'FALLA'), n, '' if c else extra)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8768', '--directory', str(RAIZ)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            CH = os.environ.get('CHROME', '/usr/bin/google-chrome')
            c = await p.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path=CH, viewport={'width': 390, 'height': 800})
            await c.add_init_script(FALSO); pg = await c.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_timeout(2500)
            cdp = await c.new_cdp_session(pg); e = await cdp.send('Page.getInstallabilityErrors')
            chk('Chrome reconoce EVAU como instalable', not e['installabilityErrors'], str(e))
            await pg.evaluate('__aviso()'); await pg.wait_for_timeout(200)
            chk('la pantalla de acceso ofrece instalarla, dentro de la página', await pg.locator('.inst-sitio .inst-oferta').count() == 1 and await pg.evaluate("getComputedStyle(document.querySelector('.inst-oferta')).position") == 'static')
            await pg.click('.inst-oferta [data-inst]'); await pg.wait_for_timeout(200)
            chk('«Instalar» abre el aviso de instalación del navegador', await pg.evaluate('__p') == 1)
            await pg.click('[data-inst-no]'); await pg.wait_for_timeout(200)
            await pg.reload(); await pg.wait_for_timeout(800); await pg.evaluate('__aviso()'); await pg.wait_for_timeout(200)
            chk('«Ahora no» se recuerda en la pantalla de acceso', await pg.locator('.inst-oferta').count() == 0)
            await pg.fill('#clave', '0000'); await pg.click('form button[type=submit]'); await pg.wait_for_selector('header.barra')
            await pg.evaluate("location.hash='#ajustes'"); await pg.wait_for_timeout(500)
            chk('Ajustes trae «📲 Instalar EVAU» aunque se haya dicho «Ahora no»', await pg.locator('.inst-ajustes [data-inst]').count() == 1)
            await c.set_offline(True); await pg.reload(); await pg.wait_for_timeout(1000)
            chk('abre sin internet', await pg.locator('#clave, header.barra').count() >= 1)
            await c.set_offline(False)
            chk('sin errores de JavaScript', not errs, str(errs[:2]))
            await c.close()
            c = await p.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path=CH, viewport={'width': 390, 'height': 800}, is_mobile=True, user_agent=UA_IPHONE)
            await c.add_init_script(IOS); pg = await c.new_page(); await pg.goto(URL); await pg.wait_for_timeout(900)
            await pg.click('.inst-oferta [data-inst]'); await pg.wait_for_timeout(300); t = await pg.inner_text('.velo')
            chk('en iPhone explica «Compartir → Agregar a pantalla de inicio»', 'Compartir' in t and 'Agregar a pantalla de inicio' in t, t[:120])
            await c.close()
            c = await p.chromium.launch_persistent_context(tempfile.mkdtemp(), executable_path=CH, viewport={'width': 390, 'height': 800})
            await c.add_init_script(FALSO + APP_INST); pg = await c.new_page(); await pg.goto(URL); await pg.wait_for_timeout(900); await pg.evaluate('__aviso()'); await pg.wait_for_timeout(200)
            chk('abierta como app instalada, no ofrece instalarse', await pg.locator('.inst-oferta').count() == 0)
            await c.close()
    finally:
        srv.terminate()
    print('RESULTADO', sum(ok), 'de', len(ok))

asyncio.run(main())
