"""Prueba del guardado de EVAU: cuando el aparato NO puede guardar, la app lo dice.

Simula las fallas reales del navegador (base bloqueada, escritura rechazada,
escritura abortada por falta de espacio) y revisa que aparezca el aviso fijo
«No se pudo guardar en este aparato», que la app no se quede colgada esperando
y que el aviso se quite cuando el guardado vuelve a funcionar.

Uso, desde la carpeta de EVAU:  python3 herramientas/prueba_guardado.py [archivo.html]
Necesita Playwright y Chromium.
"""
import asyncio
import subprocess
import sys
import time
from pathlib import Path
from playwright.async_api import async_playwright

RAIZ = Path(__file__).resolve().parent.parent
PAGINA = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
PUERTO = 8807
URL = f'http://localhost:{PUERTO}/{PAGINA}'

BLOQUEADA = "indexedDB.open = () => { throw new Error('bloqueado'); };"
# interruptor para fallar / volver a funcionar las escrituras sin recargar
INTERRUPTOR = """
window.__falla = null;
const _tx = IDBDatabase.prototype.transaction;
IDBDatabase.prototype.transaction = function (n, m) {
  if (m === 'readwrite' && window.__falla === 'rechazo') throw new DOMException('Sin permiso', 'InvalidStateError');
  const t = _tx.call(this, n, m);
  if (m === 'readwrite' && window.__falla === 'sin-espacio') setTimeout(() => { try { t.abort(); } catch (e) {} }, 0);
  return t;
};
"""
AVISO = '#sin-guardar'
resultados = []


def chk(nombre, ok, detalle=''):
    resultados.append(ok)
    print(('OK    ' if ok else 'FALLA ') + nombre + (f'  ({detalle})' if detalle else ''))


async def guardar_con_limite(pg):
    """Llama guardar() y dice si terminó (True) o se quedó esperando (False)."""
    return await pg.evaluate("Promise.race([guardar('prueba').then(() => true), new Promise(r => setTimeout(() => r(false), 2500))])")


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PUERTO)], cwd=RAIZ,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        async with async_playwright() as p:
            nav = await p.chromium.launch()

            # 1) Todo normal: no hay aviso
            c = await nav.new_context(); pg = await c.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.add_init_script(INTERRUPTOR)
            await pg.goto(URL); await pg.wait_for_timeout(1200)
            chk('normal: guardar termina', await guardar_con_limite(pg))
            chk('normal: no aparece el aviso', await pg.locator(AVISO).count() == 0)

            # 2) Escritura rechazada
            await pg.evaluate("window.__falla = 'rechazo'")
            chk('escritura rechazada: guardar no se queda colgado', await guardar_con_limite(pg))
            chk('escritura rechazada: aparece el aviso fijo', await pg.locator(AVISO).is_visible())
            txt = (await pg.locator(AVISO).inner_text()) if await pg.locator(AVISO).count() else ''
            chk('el aviso dice que no se pudo guardar', 'No se pudo guardar' in txt, txt[:60])
            chk('el aviso ofrece descargar respaldo', await pg.locator('#sin-guardar-resp').count() == 1)

            # 3) Se recupera: el aviso se quita
            await pg.evaluate("window.__falla = null")
            chk('recuperado: guardar termina', await guardar_con_limite(pg))
            chk('recuperado: el aviso desaparece', await pg.locator(AVISO).count() == 0)

            # 4) Sin espacio (la transacción se aborta)
            await pg.evaluate("window.__falla = 'sin-espacio'")
            chk('sin espacio: guardar no se queda colgado', await guardar_con_limite(pg))
            chk('sin espacio: aparece el aviso fijo', await pg.locator(AVISO).is_visible())
            chk('sin errores de JavaScript', not errs, str(errs[:2]))
            await c.close()

            # 5) La base de datos no abre (modo privado, navegador bloqueado)
            c = await nav.new_context(); pg = await c.new_page()
            await pg.add_init_script(BLOQUEADA)
            await pg.goto(URL); await pg.wait_for_timeout(1200)
            chk('base bloqueada: el aviso aparece al abrir EVAU', await pg.locator(AVISO).is_visible())
            await pg.evaluate("pantallaAcceso()"); await pg.wait_for_timeout(300)
            chk('base bloqueada: el aviso sigue al cambiar de pantalla', await pg.locator(AVISO).is_visible())
            await c.close()
            await nav.close()
    finally:
        srv.terminate()
    print(f'RESULTADO {sum(resultados)} de {len(resultados)}')
    sys.exit(0 if all(resultados) else 1)


asyncio.run(main())
