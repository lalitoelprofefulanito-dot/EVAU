"""Auditoría visual: con el micrófono encendido, la franja «Te escucho» y el micrófono no deben tapar nada de la interfaz
(se revisa al final del desplazamiento, en los 4 lugares y 2 tamaños del micrófono, en celular y computadora).
Uso: python3 herramientas/auditoria_visual.py   (Playwright + Chrome; ruta de Chrome en la variable CHROME)"""
import asyncio,subprocess,time,sys,os
from playwright.async_api import async_playwright
import pathlib
APP='evau';RAIZ=str(pathlib.Path(__file__).resolve().parent.parent)
SOL=open(pathlib.Path(__file__).with_name('solapes.js')).read()
EXTREMO="""(arriba)=>{const L=[document.scrollingElement,...document.querySelectorAll('*')].filter(e=>{if(e===document.scrollingElement)return true;const o=getComputedStyle(e).overflowY;return(o==='auto'||o==='scroll')&&e.scrollHeight>e.clientHeight+2});L.forEach(e=>e.scrollTop=arriba?0:e.scrollHeight)}"""
if APP=='evau': FAKE=open(pathlib.Path(__file__).with_name('prueba.py')).read().split('FAKE_SR = """')[1].split('"""')[0]
else: FAKE=open(pathlib.Path(__file__).with_name('prueba_voz.py')).read().split('FAKE = """')[1].split('"""')[0]
PORT=8793 if APP=='evau' else 8794
SRV=subprocess.Popen([sys.executable,'-m','http.server',str(PORT)],cwd=RAIZ,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);time.sleep(.8)
B=f'http://localhost:{PORT}/'
async def pantallas(pg):
  """Recorre las pantallas y devuelve (nombre) en cada parada mediante yield."""
  if APP=='evau':
    await pg.goto(B+'index.html');await pg.wait_for_selector('#acc-voz');yield 'acceso'
    await pg.fill('#clave','0000');await pg.click('form button[type=submit]');await pg.wait_for_selector('header.barra')
    await pg.click('#demo');await pg.wait_for_selector('a.carpeta');yield 'inicio'
    aid=await pg.evaluate('DB.alumnos[0].id');await pg.evaluate(f"location.hash='#alumno/{aid}'");await pg.wait_for_timeout(500);yield 'expediente'
    await pg.click('.fab');await pg.wait_for_selector('.velo');await pg.wait_for_timeout(300);yield 'ventana de registro'
    await pg.evaluate("document.querySelectorAll('.velo').forEach(v=>v.remove())");await pg.evaluate("location.hash='#escuelas'");await pg.wait_for_timeout(400);yield 'escuelas'
  else:
    await pg.goto(B+'index.html');await pg.wait_for_selector('#nomCol');yield 'bienvenida'
    await pg.goto(B+'ejemplo.html');await pg.wait_for_timeout(500);await pg.click('#cargarEjemplos');await pg.wait_for_timeout(600);yield 'colección'
    await pg.click('[data-p=tandas]');await pg.wait_for_timeout(300);yield 'ubicar'
    await pg.click('[data-p=mas]');await pg.wait_for_timeout(300);yield 'más'
    await pg.get_by_text('Ajustes y plan').first.click();await pg.wait_for_selector('#accVoz');yield 'ajustes'
    await pg.get_by_text('Borrar todo y empezar de cero').first.click();await pg.wait_for_timeout(400);yield 'diálogo de confirmar'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'));tot=mal=0
    for vp in [(390,760),(1280,800)]:
      for pos in ['abajo-derecha','abajo-izquierda','arriba-derecha','arriba-izquierda']:
        for tam in ['normal','grande']:
          c=await b.new_context(viewport={'width':vp[0],'height':vp[1]},is_mobile=vp[0]<500);await c.add_init_script(FAKE)
          llave='evau-accesibilidad' if APP=='evau' else 'vozcalizador-accesibilidad'
          await c.add_init_script(f"localStorage.setItem('{llave}',JSON.stringify({{voz:true,pos:'{pos}',tam:'{tam}'}}))")
          pg=await c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
          async for nombre in pantallas(pg):
            await pg.wait_for_timeout(250)
            if APP=='vozcalizador' and not await pg.evaluate('!!window.VozAccesible&&VozAccesible.encendido'): await pg.evaluate("document.querySelector('#va-mic')&&!VozAccesible.encendido&&VozAccesible.encender()");await pg.wait_for_timeout(250)
            arr='arriba' in pos;r=[]
            for extremo,todo in [(True,arr),(False,not arr)]:
              await pg.evaluate(EXTREMO,extremo);await pg.wait_for_timeout(120);r+=await pg.evaluate('('+SOL+')('+('true' if todo else 'false')+')')
            tot+=1
            if r: mal+=1;print('✗',vp[0],pos,tam,nombre,r[:4])
            if vp[0]==390 and tam=='grande' and pos in('arriba-derecha','abajo-derecha'):
              await pg.evaluate(EXTREMO,not arr);await pg.wait_for_timeout(120);await pg.screenshot(path=f'{RAIZ}/herramientas/salida/{APP}_{pos}_{nombre.replace(" ","_")}.png')
          if errs: print('errores',errs[:2])
          await c.close()
    print(f'{APP}: {tot-mal} de {tot} pantallas sin nada tapado')
    await b.close()
try: asyncio.run(main())
finally: SRV.terminate()
