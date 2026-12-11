"""Pruebas de las correcciones de la auditoría del 11/12/2026 (Playwright + Chrome). Solo datos ficticios.
Uso: python3 herramientas/prueba_auditoria.py   ·   Cada hallazgo corregido agrega aquí sus comprobaciones."""
import asyncio, pathlib, subprocess, sys, time
from playwright.async_api import async_playwright
RAIZ = pathlib.Path(__file__).resolve().parent.parent
URL = 'http://localhost:8771/index.html'
ok = []
def chk(n, c, extra=''):
    ok.append(bool(c)); print(('OK   ' if c else 'FALLA'), n, extra)

# Dos «aparatos» simulados dentro de la misma página: cada uno parte de la misma base y cambia algo distinto.
APARATOS = """(() => {
  window.__espera = n => { const t0 = Date.now(); while (Date.now() - t0 < n) {} };
  window.__copia = x => JSON.parse(JSON.stringify(x));
  window.__ap = (base, u, fn) => { DB = __copia(base); calcularHuellas(); USUARIO = DB.usuarios[u]; fn(DB); sellar(); __espera(3); return __copia(DB); };
  cargarEjemplo(); USUARIO = DB.usuarios[0]; sellar(); window.__base = __copia(DB); __espera(3);
})()"""

COMBINAR = [
    ('hallazgo 1: teléfono en A y tutor en B, al combinar quedan los dos (en los dos sentidos)', """(() => {
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = '5550000001'), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'Tutora Ficticia Nueva');
      const x = combinarEstados(A, B).datos.alumnos[0], y = combinarEstados(B, A).datos.alumnos[0];
      return x.telefono === '5550000001' && x.tutor === 'Tutora Ficticia Nueva' && y.telefono === '5550000001' && y.tutor === 'Tutora Ficticia Nueva'; })()"""),
    ('hallazgo 1: el mismo dato cambiado en los dos aparatos: queda el más reciente', """(() => {
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = 'A'), B = __ap(__base, 1, d => d.alumnos[0].telefono = 'B');
      return combinarEstados(A, B).datos.alumnos[0].telefono === 'B' && combinarEstados(B, A).datos.alumnos[0].telefono === 'B'; })()"""),
    ('hallazgo 1: plan de intervención: dos personas en apartados distintos, no se pierde ninguno', """(() => {
      const A = __ap(__base, 0, d => d.planes.a1.areas['Cognoscitiva'].fortalezas.push('Fortaleza ficticia de A'));
      const B = __ap(__base, 1, d => d.planes.a1.bap['Organizativas'].push('Barrera ficticia de B'));
      const p = combinarEstados(A, B).datos.planes.a1;
      return p.areas['Cognoscitiva'].fortalezas.includes('Fortaleza ficticia de A') && p.bap['Organizativas'].includes('Barrera ficticia de B'); })()"""),
    ('hallazgo 1: un dato quitado en un aparato viaja al otro sin borrar lo demás', """(() => {
      const A = __ap(__base, 0, d => { delete d.alumnos[0].telefono; }), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'T');
      const x = combinarEstados(B, A).datos.alumnos[0]; return x.telefono === undefined && x.tutor === 'T'; })()"""),
    ('hallazgo 1: el resumen avisa que la ficha cambió en los dos aparatos y quién la cambió', """(() => {
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = '1'), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'T');
      const t = textoResumen(combinarEstados(A, B).resumen).join(' ');
      return t.includes('se unen dato por dato') && t.includes(DB.usuarios[1].nombre); })()"""),
    ('hallazgo 1: respaldos anteriores (sin fecha por dato) se combinan como antes', """(() => {
      const sinF = x => { const y = __copia(x); cadaDato(y, (k, c, id, o) => { if (o._m) delete o._m.f; }); return y; };
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = 'A'), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'T');
      return combinarEstados(A, sinF(B)).datos.alumnos[0].tutor === 'T'; })()"""),
    ('hallazgo 1: combinar dos veces el mismo respaldo no trae nada nuevo, y guardar no vuelve a sellar', """(() => {
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = 'A'), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'T');
      const M = combinarEstados(A, B).datos;
      const nada = textoResumen(combinarEstados(M, B).resumen)[0].startsWith('No hay nada nuevo') && textoResumen(combinarEstados(M, A).resumen)[0].startsWith('No hay nada nuevo');
      DB = __copia(M); calcularHuellas(); const antes = JSON.stringify(DB); sellar(); return nada && JSON.stringify(DB) === antes; })()"""),
    ('hallazgo 5: un respaldo con fechas en el futuro se avisa antes de combinar', """(() => {
      const A = __ap(__base, 0, d => d.alumnos[0].telefono = 'A'), B = __ap(__base, 1, d => d.alumnos[0].tutor = 'X');
      const normal = combinarEstados(A, B).resumen.futuro === 0;
      B.alumnos[0]._m.t = '2099-01-01T00:00:00.000Z'; const r = combinarEstados(A, B).resumen;
      return normal && r.futuro === 1 && textoResumen(r)[0].startsWith('⚠'); })()"""),
]

# Hallazgo 3: reconocedores falsos. LOCAL sabe reconocer dentro del aparato; NUBE es como los de antes (sin «available»).
SR_FALSO = """window.__inicios = [];
class SRFalso { get processLocally() { return !!this._pl; } set processLocally(v) { this._pl = v; }
  start() { window.__inicios.push({ local: this.processLocally, lang: this.lang }); setTimeout(() => this.onstart && this.onstart(), 20); }
  stop() { setTimeout(() => this.onend && this.onend(), 20); } }
if (window.__modo === 'local') { SRFalso.available = async o => o.langs[0] === 'es-MX' ? 'available' : 'unavailable'; SRFalso.install = async () => true; }
window.SpeechRecognition = window.webkitSpeechRecognition = SRFalso;"""

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8771', '--directory', str(RAIZ)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
            ctx = await b.new_context(viewport={'width': 1100, 'height': 900}, accept_downloads=True)
            pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(URL); await pg.wait_for_selector('#clave')
            await pg.evaluate(APARATOS)
            for nombre, js in COMBINAR:
                chk(nombre, await pg.evaluate(js))
            # Hallazgo 2: respaldo cifrado con la contraseña del equipo (aparato A la tiene, aparato B la escribe una vez)
            OUT = RAIZ / 'herramientas' / 'salida'; OUT.mkdir(exist_ok=True)
            cA = await b.new_context(accept_downloads=True); A = await cA.new_page(); A.on('pageerror', lambda e: errs.append('A: ' + str(e)))
            await A.goto(URL); await A.fill('#clave', '0000'); await A.click('button[type=submit]'); await A.click('#demo'); await A.wait_for_selector('a.carpeta')
            await A.goto(URL + '#ajustes'); await A.wait_for_selector('#exp')
            async with A.expect_download() as d: await A.click('#exp')
            plano = OUT / 'auditoria_sin_cifrar.json'; await (await d.value).save_as(plano)
            chk('hallazgo 2: sin contraseña del equipo el respaldo sale como antes (y se avisa)', '"cifrado"' not in plano.read_text() and 'sin cifrar' in ' '.join(await A.locator('.toast').all_inner_texts()))
            await A.click('#ceq'); await A.fill('#f_c', 'usaer-ficticia-2026'); await A.fill('#f_o', 'usaer-ficticia-2026'); await A.click('.modal button[type=submit]'); await A.wait_for_timeout(300)
            chk('hallazgo 2: Ajustes dice que el aparato cifra sus respaldos', 'cifra' in await A.inner_text('#ceq + p'))
            async with A.expect_download() as d: await A.click('#exp')
            cif = OUT / 'auditoria_cifrado.json'; await (await d.value).save_as(cif); t = cif.read_text()
            chk('hallazgo 2: el respaldo sale cifrado: no se leen nombres ni la huella de la clave', '"cifrado":1' in t and 'Ficticio' not in t and 'h1:' not in t and 'alumnos' not in t)
            cB = await b.new_context(accept_downloads=True); B = await cB.new_page(); B.on('pageerror', lambda e: errs.append('B: ' + str(e)))
            await B.goto(URL); await B.fill('#clave', '0000'); await B.click('button[type=submit]'); await B.goto(URL + '#ajustes'); await B.wait_for_selector('#imp', state='attached')
            await B.set_input_files('#imp', str(cif)); await B.click('[data-ok]'); await B.wait_for_selector('.modal #f_c')
            await B.fill('#f_c', 'equivocada-123'); await B.click('.modal button[type=submit]'); await B.wait_for_timeout(1500)
            chk('hallazgo 2: con la contraseña equivocada no abre y lo dice', 'no abre' in await B.inner_text('body') and await B.evaluate('DB.alumnos.length') == 0 and await B.evaluate('contrasenaEquipo()') == '')
            await B.set_input_files('#imp', str(cif)); await B.click('[data-ok]'); await B.wait_for_selector('.modal #f_c')
            await B.fill('#f_c', 'usaer-ficticia-2026'); await B.click('.modal button[type=submit]'); await B.wait_for_timeout(1500)
            chk('hallazgo 2: con la contraseña correcta abre todo y el aparato la recuerda', await B.evaluate('DB.alumnos.length') == 7 and await B.evaluate('contrasenaEquipo()') == 'usaer-ficticia-2026')
            await B.goto(URL + '#ajustes'); await B.wait_for_selector('#comb', state='attached'); await B.set_input_files('#comb', str(cif)); await B.wait_for_selector('.resumen-comb')
            chk('hallazgo 2: la segunda vez ya no pide la contraseña', await B.locator('.modal #f_c').count() == 0)
            await B.click('.modal [data-no]'); await B.set_input_files('#comb', str(plano)); await B.wait_for_selector('.resumen-comb')
            chk('hallazgo 2: los respaldos de antes, sin cifrar, se siguen abriendo', await B.locator('.modal .caja.ok').count() == 1)
            await cA.close(); await cB.close()
            # Hallazgo 3: el micrófono solo se enciende si el navegador reconoce la voz dentro del aparato
            for modo in ('local', 'nube'):
                cx = await b.new_context(); await cx.add_init_script(f"window.__modo = '{modo}';" + SR_FALSO); V = await cx.new_page(); V.on('pageerror', lambda e: errs.append('V: ' + str(e)))
                await V.goto(URL); await V.fill('#clave', '0000'); await V.click('button[type=submit]'); await V.click('#demo'); await V.wait_for_selector('a.carpeta')
                await V.goto(URL + '#alumno/a3/historial'); await V.wait_for_selector('.registro'); await V.click('#fab'); await V.wait_for_timeout(700)
                ini = await V.evaluate('window.__inicios'); est = await V.inner_text('.modal')
                if modo == 'local':
                    chk('hallazgo 3: con reconocimiento dentro del aparato, el dictado se enciende con processLocally', len(ini) >= 1 and all(x['local'] for x in ini) and ini[0]['lang'] == 'es-MX', str(ini))
                else:
                    chk('hallazgo 3: si el navegador mandaría el audio a internet, el dictado no se enciende y lo dice', ini == [] and 'cuidar los datos de los niños' in est, est[:200])
                    rec = await V.evaluate("(async () => { const r = new SpeechRecognition(); let e = ''; r.onerror = x => e = x.error; r.start(); await new Promise(z => setTimeout(z, 50)); return e + ' ' + window.__inicios.length; })()")
                    chk('hallazgo 3: candado: ningún reconocedor arranca si no es dentro del aparato', rec == 'service-not-allowed 0', rec)
                    await V.goto(URL + '#ajustes'); await V.wait_for_selector('#voz-local')
                    chk('hallazgo 3: Ajustes explica que el micrófono de EVAU queda apagado', 'queda apagado' in await V.inner_text('#voz-local'))
                await cx.close()
            chk('sin errores de JavaScript', not errs, '; '.join(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print(f'\n{sum(ok)}/{len(ok)} comprobaciones correctas')
    sys.exit(0 if all(ok) else 1)

asyncio.run(main())
