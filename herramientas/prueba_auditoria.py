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
            chk('sin errores de JavaScript', not errs, '; '.join(errs[:3]))
            await b.close()
    finally:
        srv.terminate()
    print(f'\n{sum(ok)}/{len(ok)} comprobaciones correctas')
    sys.exit(0 if all(ok) else 1)

asyncio.run(main())
