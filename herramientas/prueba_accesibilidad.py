"""Prueba de la accesibilidad por voz de EVAU 1.9.0 (Playwright + Chrome).
Uso: python3 herramientas/prueba_accesibilidad.py
Simula el micrófono como herramientas/prueba.py: cada start() «escucha» las frases pendientes en window.__frases."""
import asyncio, pathlib, subprocess, sys, time, re
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
FAKE_SR = (RAIZ / 'herramientas' / 'prueba.py').read_text(encoding='utf8').split('FAKE_SR = """')[1].split('"""')[0]
URL = 'http://localhost:8769/index.html'
ok = []
def chk(n, c, extra=''):
    ok.append(bool(c)); print(('OK   ' if c else 'FALLA'), n, '' if c else extra)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8769', '--directory', str(RAIZ)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 412, 'height': 860}, is_mobile=True)
            await ctx.add_init_script(FAKE_SR)
            pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            async def di(*frases, esp=900):
                await pg.evaluate('f => window.__frases.push(...f)', list(frases)); await pg.wait_for_timeout(esp)
            # sin activar: no hay micrófono flotante
            await pg.goto(URL); await pg.wait_for_selector('#acc-voz')
            chk('la pantalla de acceso trae el panel de accesibilidad', await pg.locator('.acc #acc-voz').count() == 1 and await pg.locator('#acc-pos option').count() == 4)
            chk('sin activarlo no aparece el micrófono flotante', await pg.locator('#va-mic').count() == 0)
            # activar desde el acceso
            await pg.select_option('#acc-pos', 'arriba-derecha'); await pg.check('#acc-tam')
            await pg.click('#acc-voz'); await pg.wait_for_timeout(400)
            mic = pg.locator('#va-mic')
            chk('el botón del acceso enciende el control por voz', await mic.count() == 1 and 'on' in (await mic.get_attribute('class')))
            cls = await mic.get_attribute('class')
            chk('el micrófono queda donde se eligió y grande', 'va-arr' in cls and 'va-izq' not in cls and 'va-g' in cls, cls)
            chk('el botón del acceso dice que está encendido', 'encendido' in await pg.inner_text('#acc-voz'))
            # elegir quién registra y decir la clave
            await di('soy psicología ficticio')
            chk('«soy psicología ficticio» elige quién registra', await pg.input_value('#quien') == 'u2', await pg.input_value('#quien'))
            await di('clave uno dos tres cuatro', esp=1200)
            barra = await pg.inner_text('#va-barra')
            chk('una clave dicha no se muestra en pantalla', '1234' not in barra and 'uno dos' not in barra.lower() and '•' in barra, barra)
            chk('con la clave equivocada no entra', await pg.locator('#clave').count() == 1)
            await di('soy apoyo ficticio'); await di('clave cero cero cero cero', esp=1400)
            chk('«clave cero cero cero cero» entra', await pg.locator('header.barra').count() == 1 and 'Apoyo' in await pg.inner_text('header.barra'))
            chk('al entrar el micrófono sigue en pantalla y encendido', await pg.locator('#va-mic.on').count() == 1)
            # dentro de la aplicación
            await pg.click('#demo'); await pg.wait_for_selector('a.carpeta')
            await di('abre escuelas', esp=1200)
            chk('«abre escuelas» cambia de pantalla', (await pg.evaluate('location.hash')) == '#escuelas', await pg.evaluate('location.hash'))
            nombre = await pg.evaluate("DB.alumnos[0].nombre"); aid = await pg.evaluate("DB.alumnos[0].id")
            await di('abre la carpeta de ' + nombre, esp=1400)
            chk('«abre la carpeta de …» abre el expediente (órdenes de 🗣 Pedir)', (await pg.evaluate('location.hash')).startswith('#alumno/' + aid), await pg.evaluate('location.hash'))
            await di('baja la pantalla', esp=1200)
            chk('«baja la pantalla» desplaza', await pg.evaluate('scrollY') > 50, str(await pg.evaluate('scrollY')))
            await di('pon el micrófono abajo a la izquierda')
            cls = await mic.get_attribute('class')
            chk('el lugar del micrófono se cambia por voz', 'va-izq' in cls and 'va-arr' not in cls, cls)
            await di('micrófono normal'); chk('el tamaño se cambia por voz', 'va-g' not in await mic.get_attribute('class'))
            # dictado de EVAU: el control por voz cede el micrófono y lo retoma; «terminar dictado» lo detiene
            await di('nuevo registro de ' + nombre, esp=700)
            chk('al abrir un dictado de EVAU, el control por voz espera', await pg.evaluate('VozAccesible.pausado') and await pg.locator('#va-mic.on').count() == 0)
            await pg.evaluate("f => window.__frases.push(...f)", ['Se trabajó lectura de cuento', 'respondió dos preguntas sin ayuda terminar dictado']); await pg.wait_for_timeout(2600)
            obs = await pg.evaluate("(document.querySelector('#obs')||document.querySelector('textarea[id*=obs]')||{value:''}).value")
            chk('«terminar dictado» detiene el dictado de EVAU y no queda escrito', 'terminar' not in obs.lower() and 'preguntas' in obs, repr(obs))
            await pg.wait_for_timeout(700)
            chk('al terminar ese dictado, el control por voz vuelve solo', await pg.locator('#va-mic.on').count() == 1 and not await pg.evaluate('VozAccesible.pausado'))
            await pg.evaluate("document.querySelector('.velo [data-no]')&&document.querySelector('.velo [data-no]').click()"); await pg.wait_for_timeout(300)
            # el micrófono se recuerda en el aparato
            await pg.goto(URL); await pg.wait_for_selector('#acc-voz'); await pg.wait_for_timeout(400)
            chk('al volver a abrir EVAU, el control por voz se enciende solo en la pantalla de acceso', await pg.locator('#va-mic.on').count() == 1)
            await di('apaga el micrófono')
            chk('«apaga el micrófono» lo apaga y lo recuerda', await pg.locator('#va-mic.on').count() == 0 and not (await pg.evaluate("JSON.parse(localStorage.getItem('evau-accesibilidad')).voz")))
            chk('sin errores de consola', not errs, str(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print('RESULTADO', sum(ok), 'de', len(ok))

asyncio.run(main())
