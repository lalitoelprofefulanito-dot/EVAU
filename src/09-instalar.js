/* ---------- Instalar EVAU en el aparato (1.10.0) ----------
   EVAU se instala como aplicación en celulares y computadoras (manifest.webmanifest, íconos y sw.js para abrir sin internet).
   · Chrome, Edge y Samsung Internet avisan que se puede instalar: EVAU lo ofrece en la pantalla de acceso, dentro de la página
     (no flota), con «Instalar» y «Ahora no», y en Ajustes → «Instalar EVAU en este aparato».
   · iPhone/iPad (Safari) y Firefox no tienen ese aviso: el mismo botón muestra los pasos.
   · Abierta ya como aplicación instalada, no ofrece nada. «Ahora no» se guarda en este aparato. */
let AVISO_INSTALAR = null;
const LLAVE_INST_NO = 'evau-inst-no';
const enAppInstalada = () => matchMedia('(display-mode: standalone)').matches || matchMedia('(display-mode: window-controls-overlay)').matches || navigator.standalone === true;
const esIOS = () => /iphone|ipad|ipod/i.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
/* sin el aviso del navegador (Safari, Firefox) se ofrecen los pasos; con él, se espera a que el navegador diga que se puede */
const puedeInstalar = () => !enAppInstalada() && (!!AVISO_INSTALAR || !('onbeforeinstallprompt' in window));
function pasosInstalar() {
  const ua = navigator.userAgent, ff = /firefox|fxios/i.test(ua), and = /android/i.test(ua);
  if (esIOS()) return `<ol><li>Abra esta página en <strong>Safari</strong>${/crios|fxios|edgios/i.test(ua) ? ' (o use el botón Compartir de este navegador)' : ''}.</li><li>Toque el botón <strong>Compartir</strong>: el cuadro con una flecha hacia arriba (abajo en el iPhone, arriba a la derecha en el iPad).</li><li>Deslice hacia abajo y toque <strong>«Agregar a pantalla de inicio»</strong>.</li><li>Toque <strong>«Agregar»</strong>. El ícono de EVAU aparece en su pantalla de inicio.</li></ol>`;
  if (/safari/i.test(ua) && !/chrome|chromium|edg/i.test(ua)) return `<ol><li>En la barra de menús de Safari, abra <strong>Archivo</strong>.</li><li>Elija <strong>«Agregar al Dock»</strong> y confirme con <strong>«Agregar»</strong>.</li></ol>`;
  if (ff && and) return `<ol><li>Toque el menú <strong>⋮</strong> de Firefox.</li><li>Toque <strong>«Instalar»</strong> (o «Agregar a la pantalla de inicio») y confirme.</li></ol>`;
  if (ff) return `<p>Firefox para computadora no instala aplicaciones web. Abra esta misma dirección en <strong>Chrome</strong> o <strong>Edge</strong> y toque «📲 Instalar EVAU»:</p><p><code>${esc(location.href.split('#')[0])}</code></p>`;
  return `<p>Si ya la instaló, búsquela entre sus aplicaciones. Si no, en Chrome o Edge abra el menú <strong>⋮</strong> y elija <strong>«Instalar EVAU»</strong> (en celular: «Agregar a pantalla principal»).</p>`;
}
function instalarEVAU() {
  if (AVISO_INSTALAR) { const p = AVISO_INSTALAR; p.prompt(); p.userChoice.then(r => { if (r.outcome === 'accepted') AVISO_INSTALAR = null; pintarInstalar(); }); return; }
  const v = abrirModal(`<h2>Instalar EVAU</h2><p>Así queda EVAU en la pantalla de inicio y abre sin internet:</p>${pasosInstalar()}<div class="fila"><button data-cerrar>Entendido</button></div>`);
  v.querySelector('[data-cerrar]').onclick = () => v.cerrar();
}
/* dónde se ofrece: en el acceso (.inst-sitio, con «Ahora no») y en Ajustes (.inst-ajustes, siempre que se pueda) */
function pintarInstalar() {
  const si = puedeInstalar();
  document.querySelectorAll('.inst-sitio').forEach(d => {
    let no = false; try { no = !!localStorage.getItem(LLAVE_INST_NO); } catch (e) { }
    d.innerHTML = si && !no ? `<div class="caja inst-oferta"><p>📲 <strong>Instale EVAU en este aparato:</strong> se abre desde la pantalla de inicio, como cualquier aplicación, y funciona sin internet.</p><div class="fila"><button type="button" data-inst>Instalar</button><button type="button" class="sec" data-inst-no>Ahora no</button></div></div>` : '';
  });
  document.querySelectorAll('.inst-ajustes').forEach(d => {
    d.innerHTML = enAppInstalada() ? `<div class="caja"><h2>EVAU en este aparato</h2><p>EVAU está abierta como aplicación instalada.</p></div>`
      : si ? `<div class="caja"><h2>Instalar EVAU en este aparato</h2><p>Queda en la pantalla de inicio, como cualquier aplicación, y abre sin internet. Los datos siguen guardados solo en este aparato.</p><button type="button" data-inst>📲 Instalar EVAU</button></div>` : '';
  });
  document.querySelectorAll('[data-inst]').forEach(b => b.onclick = instalarEVAU);
  document.querySelectorAll('[data-inst-no]').forEach(b => b.onclick = () => { try { localStorage.setItem(LLAVE_INST_NO, '1'); } catch (e) { } pintarInstalar(); aviso('Listo. Puede instalarla cuando quiera en Ajustes → «Instalar EVAU en este aparato».'); });
}
addEventListener('beforeinstallprompt', e => { e.preventDefault(); AVISO_INSTALAR = e; pintarInstalar(); });
addEventListener('appinstalled', () => { AVISO_INSTALAR = null; pintarInstalar(); aviso('EVAU quedó instalada en este aparato.'); });
