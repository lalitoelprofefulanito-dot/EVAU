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

# Hallazgo 4: «Reemplazar todo» con la base del aparato fallando, y con un archivo dañado; «Combinar» con un archivo dañado
REEMPLAZAR = """(async () => {
  const r = {}; const espera = n => new Promise(z => setTimeout(z, n));
  await guardarArchivo('viejo1', new Blob(['archivo viejo ficticio']));
  const resp = JSON.parse(JSON.stringify({ app: 'EVAU', version: VERSION, fecha: hoy(), de: 'Prueba', datos: DB, archivos: {} }));
  resp.datos.alumnos[0].nombre = 'Nombre Nuevo Ficticio';
  resp.datos.evidencias.push({ id: 'ev-ok', registroId: 'x', nombre: 'foto buena.png' }, { id: 'ev-mal', registroId: 'x', nombre: 'foto dañada.png' });
  resp.archivos = { 'ev-ok': 'data:text/plain;base64,aG9sYQ==', 'ev-mal': 'data:image/png;base64,%%%' };
  const f = { name: 'r.json', text: async () => JSON.stringify(resp) };
  const tx0 = idb.transaction.bind(idb); idb.transaction = (a, m) => { if (Array.isArray(a)) throw new DOMException('sin espacio', 'QuotaExceededError'); return tx0(a, m); };
  await importarRespaldo(f); await espera(100);
  r.falla = DB.alumnos[0].nombre !== 'Nombre Nuevo Ficticio' && (await leerEstado()).alumnos[0].nombre !== 'Nombre Nuevo Ficticio' && !!(await idbOp('archivos', 'readonly', s => s.get('viejo1'))) && /exactamente como estaba/.test(document.querySelector('.aviso-archivos').textContent);
  document.querySelector('.modal [data-cerrar]').click(); idb.transaction = tx0;
  await importarRespaldo(f); await espera(100);
  const m = document.querySelector('.modal').textContent;
  r.reemplaza = (await leerEstado()).alumnos[0].nombre === 'Nombre Nuevo Ficticio' && !!(await idbOp('archivos', 'readonly', s => s.get('ev-ok'))) && !(await idbOp('archivos', 'readonly', s => s.get('viejo1'))) && m.includes('foto dañada.png');
  document.querySelector('.modal [data-cerrar]').click();
  resp.datos.evidencias.push({ id: 'ev-mal2', registroId: 'x', nombre: 'audio dañado.m4a', _m: { t: new Date().toISOString(), u: 'u2', n: 'Otra' } });
  resp.archivos = { 'ev-mal2': 'data:audio/mp4;base64,%%%' };
  await combinarRespaldo([{ name: 'c.json', text: async () => JSON.stringify(resp) }]); await espera(100);
  document.querySelector('.modal [data-ok]').click(); await espera(300);
  r.combinar = (document.querySelector('.modal') || {}).textContent.includes('audio dañado.m4a');
  return r;
})()"""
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
            cR = await b.new_context(); R = await cR.new_page(); R.on('pageerror', lambda e: errs.append('R: ' + str(e)))
            await R.goto(URL); await R.fill('#clave', '0000'); await R.click('button[type=submit]'); await R.click('#demo'); await R.wait_for_selector('a.carpeta')
            r4 = await R.evaluate(REEMPLAZAR)
            chk('hallazgo 4: si el aparato no puede guardar, «Reemplazar todo» no borra nada y lo dice', r4['falla'], str(r4))
            chk('hallazgo 4: «Reemplazar todo» con un archivo dañado: entra lo demás y dice cuál faltó', r4['reemplaza'], str(r4))
            chk('hallazgo 4: «Combinar» avisa con nombre el archivo que no se pudo copiar', r4['combinar'], str(r4))
            await cR.close()
            # Hallazgo 6: la clave inicial no está a la vista, límite de intentos, reinicio con la clave propia y cierre por inactividad
            cK = await b.new_context(); K = await cK.new_page(); K.on('pageerror', lambda e: errs.append('K: ' + str(e)))
            await K.goto(URL); await K.wait_for_selector('#clave')
            chk('hallazgo 6: la pantalla de entrada ya no dice cuál es la clave inicial', '0000' not in await K.inner_text('body'))
            for _ in range(5):
                await K.fill('#clave', '1357'); await K.click('button[type=submit]'); await K.wait_for_timeout(150)
            await K.fill('#clave', '0000'); await K.click('button[type=submit]'); await K.wait_for_timeout(300)
            chk('hallazgo 6: después de 5 claves equivocadas el aparato espera, aunque luego se escriba la correcta', await K.locator('#clave').count() == 1)
            await K.evaluate('limpiarIntentos()'); await K.fill('#clave', '0000'); await K.click('button[type=submit]'); await K.click('#demo'); await K.wait_for_selector('a.carpeta')
            await K.evaluate("(async () => { porId('usuarios', 'u2').clave = await huellaClave('u2', '2468'); await guardar('prueba'); })()")
            await K.goto(URL + '#ajustes'); await K.wait_for_selector('[data-reset="u2"]'); await K.click('[data-reset="u2"]'); await K.wait_for_selector('.modal #f_mia')
            await K.fill('#f_mia', '9753'); await K.click('.modal button[type=submit]'); await K.wait_for_timeout(300)
            bien = await K.evaluate("!!porId('usuarios', 'u2').clave")
            await K.click('[data-reset="u2"]'); await K.wait_for_selector('.modal #f_mia'); await K.fill('#f_mia', '0000'); await K.click('.modal button[type=submit]'); await K.wait_for_timeout(500)
            chk('hallazgo 6: para reiniciar la clave de otra persona se pide la propia', bien and await K.evaluate("!porId('usuarios', 'u2').clave && porId('usuarios', 'u2').reinicio.por === USUARIO.nombre"))
            await K.click('#salir'); await K.wait_for_selector('#clave'); await K.select_option('#quien', 'u2'); await K.fill('#clave', '0000'); await K.click('button[type=submit]'); await K.wait_for_selector('.aviso-reinicio')
            chk('hallazgo 6: al entrar, la persona ve «su clave fue reiniciada por…»', 'reiniciada por' in await K.inner_text('.aviso-reinicio') and await K.evaluate("!porId('usuarios', 'u2').reinicio"))
            await K.click('.modal [data-no]')
            cerro = await K.evaluate("(() => { ultimoUso = Date.now() - 11 * 60000; return revisarInactividad(); })()")
            chk('hallazgo 6: la sesión se cierra sola después de 10 minutos sin uso', cerro and await K.locator('#clave').count() == 1 and '10 minutos' in await K.inner_text('.aviso-sesion'))
            await cK.close()
            # Hallazgo 7: un respaldo alterado no mete código ni descarga de afuera
            cL = await b.new_context(); L = await cL.new_page(); L.on('pageerror', lambda e: errs.append('L: ' + str(e)))
            await L.goto(URL); await L.wait_for_selector('#clave'); await L.fill('#clave', '0000'); await L.click('button[type=submit]'); await L.click('#demo'); await L.wait_for_selector('a.carpeta')
            r7 = await L.evaluate("""async () => {
              window.__x = 0; const espera = n => new Promise(z => setTimeout(z, n)), r = {};
              const base = JSON.parse(JSON.stringify({ app: 'EVAU', version: VERSION, fecha: hoy(), de: 'Prueba', datos: DB, archivos: {} }));
              const f = o => ({ name: 'alterado.json', text: async () => JSON.stringify(o) });
              const m1 = JSON.parse(JSON.stringify(base)); m1.datos.alumnos[0].id = 'a1" onmouseover="window.__x=1';
              await importarRespaldo(f(m1)); await espera(150);
              r.idRaro = /no reconoce/.test([...document.querySelectorAll('.toast')].map(t => t.textContent).join(' ')) && DB.alumnos[0].id !== m1.datos.alumnos[0].id;
              const m2 = JSON.parse(JSON.stringify(base)); m2.datos.usaer.logoIzq = 'x" onerror="window.__x=1';
              m2.datos.informes.push({ id: 'infp', alumnoId: m2.datos.alumnos[0].id, tipo: 'Final del ciclo', fecha: hoy(), usuarioId: 'u1', html: '<p>Texto del informe</p><img src="x" onerror="window.__x=1"><script>window.__x=1</script>' });
              let afuera = false; const f0 = window.fetch; window.fetch = (u, ...a) => { if (!String(u).startsWith('data:')) afuera = true; return f0(u, ...a); };
              m2.datos.evidencias.push({ id: 'evp', registroId: 'x', nombre: 'foto de afuera.png' }); m2.archivos = { evp: 'https://ejemplo.invalid/foto.png' };
              await importarRespaldo(f(m2)); await espera(300); window.fetch = f0;
              const av = document.querySelector('.aviso-archivos')?.textContent || '', inf = porId('informes', 'infp');
              r.limpia = DB.usaer.logoIzq === '' && inf && inf.html.includes('Texto del informe') && !/onerror|script/.test(inf.html) && /Se quitaron/.test(av);
              r.noAfuera = !afuera && (document.querySelector('.modal')?.textContent || '').includes('foto de afuera.png');
              document.querySelector('.modal [data-cerrar]')?.click(); await espera(100);
              r.nadaCorrio = window.__x === 0; return r;
            }""")
            chk('hallazgo 7: un respaldo con identificadores raros no se abre', r7['idRaro'])
            chk('hallazgo 7: escudos que no son imagen y código en documentos se quitan, y EVAU lo dice', r7['limpia'])
            chk('hallazgo 7: un archivo que no viene dentro del respaldo no se descarga de afuera y se nombra', r7['noAfuera'])
            chk('hallazgo 7: nada del respaldo alterado llegó a ejecutarse', r7['nadaCorrio'])
            await cL.close()
            # Hallazgo 8: los datos de ejemplo no se combinan con datos reales
            cE = await b.new_context(); E = await cE.new_page(); E.on('pageerror', lambda e: errs.append('E: ' + str(e)))
            await E.goto(URL); await E.wait_for_selector('#clave'); await E.fill('#clave', '0000'); await E.click('button[type=submit]'); await E.click('#demo'); await E.wait_for_selector('a.carpeta')
            r8 = await E.evaluate("""async () => {
              const r = {}, espera = n => new Promise(z => setTimeout(z, n)), modal = () => document.querySelector('.modal')?.textContent || '', cerrar = () => document.querySelectorAll('.modal').forEach(m => m.remove());
              const f = (d, n) => ({ name: n, text: async () => JSON.stringify({ app: 'EVAU', version: VERSION, fecha: hoy(), de: n, datos: d, archivos: {} }) });
              const demo = JSON.parse(JSON.stringify(DB)); r.marcado = esEjemplo(DB);
              const real = estadoVacio(); real.usuarios[0].nombre = 'Mtra. Ana Prueba'; real.escuelas.push({ id: 'esc1', nombre: 'Primaria de prueba', cct: '99DPR9999X' }); real.alumnos.push({ id: 'al1', nombre: 'Alumno de prueba', escuelaId: 'esc1', grupoId: '', condicion: 'Discapacidad intelectual' });
              await combinarRespaldo([f(real, 'real.json')]); await espera(150);
              r.ejemploNoRecibeReal = /trae alumnos reales/.test(modal()) && !porId('alumnos', 'al1'); cerrar();
              DB = migrar(JSON.parse(JSON.stringify(real))); calcularHuellas(); USUARIO = DB.usuarios[0]; await guardar('prueba real'); montar();
              await combinarRespaldo([f(demo, 'ejemplo.json')]); await espera(150);
              r.realNoRecibeEjemplo = /datos de ejemplo/.test(modal()) && !DB.alumnos.some(a => /Ficticio/.test(a.nombre)); cerrar();
              const otro = JSON.parse(JSON.stringify(real)); otro.usuarios[0].nombre = 'Mtra. Beatriz Prueba';
              await combinarRespaldo([f(otro, 'b.json')]); await espera(150);
              r.avisaOtroNombre = /mismo lugar del equipo/.test(document.querySelector('.resumen-comb')?.textContent || ''); cerrar();
              return r;
            }""")
            chk('hallazgo 8: los datos de ejemplo quedan marcados', r8['marcado'])
            chk('hallazgo 8: un aparato de ejemplo no combina un respaldo real (indica «Reemplazar todo»)', r8['ejemploNoRecibeReal'])
            chk('hallazgo 8: un aparato con alumnos reales no combina un respaldo de ejemplo', r8['realNoRecibeEjemplo'])
            chk('hallazgo 8: avisa si la misma persona del equipo trae otro nombre', r8['avisaOtroNombre'])
            await cE.close()
            # Hallazgo 9: antes de «Borrar todo» se descarga un respaldo; con alumnos reales no se ofrece el ejemplo
            cB = await b.new_context(accept_downloads=True); B9 = await cB.new_page(); B9.on('pageerror', lambda e: errs.append('B9: ' + str(e)))
            await B9.goto(URL); await B9.wait_for_selector('#clave'); await B9.fill('#clave', '0000'); await B9.click('button[type=submit]'); await B9.click('#demo'); await B9.wait_for_selector('a.carpeta')
            await B9.goto(URL + '#ajustes'); await B9.wait_for_selector('#borrar'); await B9.click('#borrar'); await B9.wait_for_selector('.modal button:not(.sec)')
            async with B9.expect_download() as dl9: await B9.click('.modal button:not(.sec)')
            nombre9 = (await dl9.value).suggested_filename; await B9.wait_for_timeout(500)
            chk('hallazgo 9: «Borrar todo» descarga un respaldo antes de borrar', nombre9.startswith('EVAU_respaldo_') and await B9.evaluate('DB.alumnos.length') == 0, nombre9)
            await B9.evaluate("""(async () => { const d = estadoVacio(); d.escuelas.push({ id: 'esc1', nombre: 'Primaria de prueba', cct: '99DPR9999X' }); d.alumnos.push({ id: 'al1', nombre: 'Alumno de prueba', escuelaId: 'esc1', grupoId: '', condicion: 'Discapacidad intelectual' }); DB = migrar(d); calcularHuellas(); USUARIO = DB.usuarios[0]; await guardar('prueba'); })()""")
            await B9.goto(URL + '#inicio'); await B9.goto(URL + '#ajustes'); await B9.wait_for_selector('#borrar')
            chk('hallazgo 9: con alumnos reales no aparece «Cargar datos de ejemplo» en Ajustes', await B9.locator('#demo').count() == 0)
            await cB.close()
            # Hallazgo 10: la lectura en voz alta prefiere voces del aparato y pregunta si solo hay voces por internet
            VOCES_FALSAS = """window.__dichos = []; Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: {
              getVoices: () => JSON.parse(localStorage.getItem('voces-prueba') || '[]'), speak(u) { window.__dichos.push(u.text); }, cancel() {}, speaking: false, pending: false } });"""
            cV = await b.new_context(); await cV.add_init_script(VOCES_FALSAS); V = await cV.new_page(); V.on('pageerror', lambda e: errs.append('V: ' + str(e)))
            await V.goto(URL); await V.evaluate("""localStorage.setItem('voces-prueba', JSON.stringify([{ name: 'Google español', lang: 'es-ES', localService: false }, { name: 'Paulina', lang: 'es-MX', localService: true }]))""")
            await V.reload(); await V.wait_for_selector('#clave')
            r10 = await V.evaluate("(() => { speechSynthesis.speak(new SpeechSynthesisUtterance('hola')); return { voces: speechSynthesis.getVoices().map(v => v.name).join(), dichos: window.__dichos.length, pregunta: !!document.querySelector('.aviso-voces') }; })()")
            chk('hallazgo 10: con una voz del aparato, la voz por internet ni se ofrece y se lee sin preguntar', r10['voces'] == 'Paulina' and r10['dichos'] == 1 and not r10['pregunta'], str(r10))
            await V.evaluate("""localStorage.setItem('voces-prueba', JSON.stringify([{ name: 'Google español', lang: 'es-ES', localService: false }]))"""); await V.reload(); await V.wait_for_selector('#clave')
            await V.evaluate("speechSynthesis.speak(new SpeechSynthesisUtterance('dato de alumno'))"); await V.wait_for_selector('.aviso-voces')
            antes = await V.evaluate('window.__dichos.length'); await V.click('.modal [data-no]'); await V.wait_for_timeout(200)
            chk('hallazgo 10: si solo hay voces por internet, pregunta antes y «No leer» no envía nada', antes == 0 and await V.evaluate('window.__dichos.length') == 0 and await V.locator('.aviso-voces').count() == 0)
            await cV.close()
            # Hallazgo 12: el respaldo dice cuántos archivos lleva y cuáles faltan
            cC = await b.new_context(accept_downloads=True); C12 = await cC.new_page(); C12.on('pageerror', lambda e: errs.append('C12: ' + str(e)))
            await C12.goto(URL); await C12.wait_for_selector('#clave'); await C12.fill('#clave', '0000'); await C12.click('button[type=submit]'); await C12.click('#demo'); await C12.wait_for_selector('a.carpeta')
            await C12.goto(URL + '#ajustes'); await C12.wait_for_selector('#exp')
            async with C12.expect_download() as d12: await C12.click('#exp')
            await d12.value; await C12.wait_for_selector('.aviso-respaldo')
            t12 = await C12.inner_text('.aviso-respaldo'); n12 = await C12.evaluate('DB.documentos.length + DB.evidencias.length')
            chk('hallazgo 12: al respaldar dice «se respaldaron X de Y archivos» y cuáles faltan', ('Se respaldaron 0 de %d archivos' % n12) in t12 and 'Faltan' in t12, t12)
            await cC.close()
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
