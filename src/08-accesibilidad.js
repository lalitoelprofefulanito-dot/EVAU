/* ---------- Accesibilidad por voz (1.9.0; 1.9.1: franja que no tapa la página) ----------
   Toda la aplicación se puede manejar con la voz (motor Voz Accesible 2.4, en 00-voz-accesible.js).
   Se activa desde la pantalla de acceso, antes de entrar: así sirve en celulares de uso con la pantalla
   estrellada, donde hay zonas que no responden al tacto. Ahí mismo se elige dónde va el micrófono y su tamaño.
   La preferencia es de cada aparato (localStorage), no viaja en el respaldo.
   · En la pantalla de acceso: «soy Ana» elige quién registra; «clave cero cero cero cero» escribe la clave y entra
     (en pantalla se ve •••• y no los números).
   · Dentro: «abre escuelas», «toca nuevo alumno», «escribe en observación», «elige Matutino en turno»,
     y todo lo de «🗣 Pedir» («nuevo registro de Juan», «imprime el plan de Ana»).
   · Mientras un 🎙 Dictar de EVAU escucha, el control por voz cede el micrófono y lo retoma al terminar;
     con el control por voz encendido, ese dictado también se detiene diciendo «terminar dictado». */
const LLAVE_ACC = 'evau-accesibilidad';
const ACC_DEF = { voz: false, pos: 'abajo-izquierda', tam: 'normal' };
function prefAcc() { try { return Object.assign({}, ACC_DEF, JSON.parse(leerPreferencia(LLAVE_ACC) || '{}')); } catch (e) { return Object.assign({}, ACC_DEF); } }
function guardarAcc(p) { return guardarPreferencia(LLAVE_ACC, JSON.stringify(p)); }
const POSICIONES = [['abajo-izquierda', 'Abajo a la izquierda'], ['abajo-derecha', 'Abajo a la derecha'], ['arriba-izquierda', 'Arriba a la izquierda'], ['arriba-derecha', 'Arriba a la derecha']];
const CIFRAS = { cero: '0', uno: '1', una: '1', dos: '2', tres: '3', cuatro: '4', cinco: '5', seis: '6', siete: '7', ocho: '8', nueve: '9' };
/* «cero cero 1 2», «00 12», «mil doscientos treinta y cuatro» no: la clave se dice cifra por cifra */
function cifrasDichas(t) { return normOrden(t).split(' ').map(w => CIFRAS[w] || (/^\d+$/.test(w) ? w : '')).join(''); }
const PIDE_CLAVE = /^(?:mi |la )?(?:clave|contrasena|nip|pin|codigo)(?: es| de acceso)?\s+(.+)$/;
const SOLO_CIFRAS = /^(?:(?:cero|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|\d+)\s*){4,8}$/;
const enAcceso = () => !USUARIO && !!document.getElementById('clave');

function panelAccesibilidad() {
  const p = prefAcc(), hay = !!(window.SpeechRecognition || window.webkitSpeechRecognition);
  return `<section class="caja acc" aria-labelledby="acc-t"><h2 id="acc-t">♿ Accesibilidad</h2>
  <button type="button" id="acc-voz" class="${p.voz ? '' : 'sec'} acc-grande" aria-pressed="${p.voz}">${p.voz ? '🎤 Control por voz: encendido' : '🎤 Usar EVAU con la voz'}</button>
  <p class="nota">${hay ? 'Para celulares con la pantalla dañada o para no tocarla: todo se pide hablando. Diga «soy» y su nombre, y luego «clave» y sus números uno por uno.' : 'Este navegador no tiene reconocimiento de voz: abra EVAU en Chrome o Edge.'}</p>
  <button type="button" id="acc-ordenes" class="sec acc-grande">📋 Ver todas las órdenes de voz</button>
  <label for="acc-pos">Lugar del micrófono (elija una parte de la pantalla que sí responda)</label>
  <select id="acc-pos">${POSICIONES.map(([v, t]) => `<option value="${v}"${p.pos === v ? ' selected' : ''}>${t}</option>`).join('')}</select>
  <label class="acc-chk"><input type="checkbox" id="acc-tam"${p.tam === 'grande' ? ' checked' : ''}> Micrófono grande</label>
  <details class="guia"><summary>Qué se puede decir y qué cuidar</summary><ul>
  <li><strong>«soy Ana»</strong> elige quién registra; <strong>«clave cero cero cero cero»</strong> escribe la clave y entra. En pantalla se ven puntos, no los números.</li>
  <li>Dentro: <strong>«abre escuelas»</strong>, <strong>«toca nuevo alumno»</strong>, <strong>«escribe en observación»</strong> (diga «coma», «punto» y al final «terminar dictado»), <strong>«elige Matutino en turno»</strong>, <strong>«baja la pantalla»</strong>, <strong>«lee la pantalla»</strong>, <strong>«regresa»</strong> y todo lo de 🗣 Pedir: <strong>«nuevo registro de Juan»</strong>, <strong>«imprime el plan de Ana»</strong>.</li>
  <li>Lo que borra o reemplaza pide «sí, confirmar». Diga <strong>«ayuda»</strong> para ver más ejemplos y <strong>«apaga el micrófono»</strong> para terminar.</li>
  <li><strong>Cuide la clave:</strong> al decirla en voz alta la escucha quien esté cerca. Dígala solo donde nadie escuche y cámbiela si cree que alguien la oyó (Ajustes → «Cambiar mi clave»).</li>
  <li>${esc(AVISO_AUDIO)}</li></ul></details></section>`;
}
function activarPanelAcc() {
  const b = $('#acc-voz'); if (!b) return;
  b.onclick = async () => {   // 1.23.0: solo se enciende si el navegador reconoce la voz dentro del aparato
    await vozLocalLista();
    if (!prefAcc().voz) { const l = lugarParaDictar(); if (!l.SR) { aviso(MSG_VOZ[l.motivo]); return; } }
    iniciarVozEVAU(); VozAccesible.alternar();
  };
  $('#acc-ordenes').onclick = () => { iniciarVozEVAU(); VozAccesible.ayuda(); };
  $('#acc-pos').onchange = e => { const p = prefAcc(); p.pos = e.target.value; guardarAcc(p); VozAccesible.configurar({ posicion: p.pos }); };
  $('#acc-tam').onchange = e => { const p = prefAcc(); p.tam = e.target.checked ? 'grande' : 'normal'; guardarAcc(p); VozAccesible.configurar({ tamano: p.tam }); };
}
function pintarBotonAcc(on) {
  const b = $('#acc-voz'); if (!b) return;
  b.classList.toggle('sec', !on); b.setAttribute('aria-pressed', String(on));
  b.textContent = on ? '🎤 Control por voz: encendido' : '🎤 Usar EVAU con la voz';
}

/* ---------- Órdenes propias de EVAU para el motor ---------- */
function elegirUsuarioPorVoz(nombre) {
  const r = buscarPorVoz(nombre, DB.usuarios.map(u => ({ texto: u.nombre, id: u.id })));
  if (r.estado === 'ok') { $('#quien').value = r.elegido.id; VozAccesible.aviso('Registra: ' + r.elegido.texto + '. Ahora diga «clave» y sus números.', 4000); return true; }
  if (r.estado === 'duda') { VozAccesible.aviso('¿Quién? ' + r.candidatos.map(c => c.texto).join(' · ') + '. Diga «soy» y el nombre completo.', 6000); return true; }
  VozAccesible.aviso('No encontré a «' + nombre + '» en la lista de quién registra.', 4000); return true;
}
function claveDicha(t) {
  const c = cifrasDichas(t);
  if (!/^\d{4,8}$/.test(c)) { VozAccesible.aviso('La clave se dice cifra por cifra, de 4 a 8 números. Por ejemplo: «clave cero cero cero cero».', 5000); return true; }
  $('#clave').value = c;
  const f = $('#clave').form; if (f) f.requestSubmit ? f.requestSubmit() : f.dispatchEvent(new Event('submit', { cancelable: true }));
  return true;
}
/* Lo que se dice en la pantalla de acceso no debe quedar a la vista: la clave se muestra con puntos */
function mascaraEVAU(t) {
  const n = normOrden(t);
  if (PIDE_CLAVE.test(n) || (enAcceso() && SOLO_CIFRAS.test(n))) return String(t).replace(/\d/g, '•').replace(/\b(cero|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve)\b/gi, '•');
  return t;
}
/* «Pedir» como a un secretario: si el motor no lo resolvió con un botón, lo interpreta EVAU */
function pedirAEVAU(dicho) {
  if (!USUARIO) return false;
  const r = interpretarOrden(dicho);
  if (r.hecho) return true;
  if (r.ayuda) return false;
  if (r.pregunta) {   // varios alumnos se parecen: se abre «Pedir» con los nombres para elegir diciendo «toca <nombre>»
    abrirOrdenes(false); const v = MODAL_ORDENES; if (!v) return true;
    $('#ord', v).value = dicho; $('#ordok', v).click(); VozAccesible.aviso(r.msg + ' Diga «toca» y el nombre.', 6000); return true;
  }
  return false;
}
const VERBOS_EVAU = /^(nuevo registro|registro de|anota|anotar|apunta|toma nota|plan|informe|evaluacion psicopedagogica|imprime|exporta|descarga|combina|importa|estadistica|nuevo alumno|nueva alumna|da de alta|cambia mi clave|cambiar mi clave|carpeta de|expediente de|abre la carpeta|abre el expediente)\b/;

let VOZ_EVAU = false;
function iniciarVozEVAU() {
  if (VOZ_EVAU) return; VOZ_EVAU = true;
  const p = prefAcc();
  VozAccesible.iniciar({
    idioma: 'es-MX', color: '#0f2f5c', colorActivo: '#b3261e', posicion: p.pos, tamano: p.tam,
    tiempoDictado: 9000, mascara: mascaraEVAU,
    sinConfirmar: '.velo [data-ok]',   // el botón rojo de «Confirmar» de EVAU ya es la confirmación
    patronPeligroso: /\b(eliminar|elimina|borrar|borra|quitar|quita|suprimir|vaciar|reemplazar todo|restablecer|volver a 0000|volver a la inicial|descartar)\b/,
    inicio: location.pathname.replace(/[^/]*$/, '') + '#inicio',
    alCambiar: on => { const q = prefAcc(); q.voz = on; guardarAcc(q); pintarBotonAcc(on); },
    alNoEntender: t => pedirAEVAU(t),
    nombreApp: 'EVAU',
    notaAyuda: 'Cuide la clave: quien esté cerca la oye. El micrófono reconoce la voz dentro de este aparato.',
    textos: {   // 1.23.0: el audio ya no sale a internet
      internet: 'El micrófono reconoce tu voz dentro de este aparato: el audio no sale a internet.',
      sinNavegador: 'El micrófono necesita Chrome o Edge actualizados, que reconozcan la voz dentro del aparato.',
      sinPermiso: 'No se encendió el micrófono. EVAU solo escucha si el navegador reconoce la voz dentro del aparato (vea Ajustes → «Dictado dentro del aparato») y si usted dio permiso al micrófono.'
    },
    ayudaBase: {
      'Tocar cualquier botón por su nombre': ['abre escuelas', 'toca nuevo alumno', 'abre ajustes'],
      'Escribir': ['escribe en observación', 'elige Matutino en turno', 'borra el campo buscar'],
      'Dictado largo con puntuación y corrección': ['escribe en observación', 'coma', 'punto', 'nueva línea', 'borra la última palabra', 'listo'],
      'Cuando hay varios botones iguales': ['toca abrir', 'el dos'],
      'Moverte': ['regresa', 've al inicio'],
      'Corregir': ['otra vez']
    },
    ayudaExtra: [
      ['Al entrar', ['soy Ana', 'clave cero cero cero cero', 'elige a Ana en quién registra']],
      ['Como en «🗣 Pedir»', ['nuevo registro de Juan', 'abre la carpeta de Ana', 'imprime el plan de Luis', 'descarga el respaldo', 've a escuelas']],
      ['Micrófono', ['pon el micrófono arriba a la derecha', 'micrófono grande', 'micrófono normal']]
    ],
    comandos: [
      { nombre: 'Quién registra', patron: s => enAcceso() && /^(?:soy|yo soy|entra como|entrar como|usuario|usuaria|registra|quien registra es)\s+(.+)$/.test(s),
        hacer: (m, s) => elegirUsuarioPorVoz(s.replace(/^(?:soy|yo soy|entra como|entrar como|usuario|usuaria|registra|quien registra es)\s+/, '')) },
      { nombre: 'Clave', patron: s => enAcceso() && (PIDE_CLAVE.test(s) || SOLO_CIFRAS.test(s)),
        hacer: (m, s) => claveDicha(PIDE_CLAVE.test(s) ? s.match(PIDE_CLAVE)[1] : s) },
      { nombre: 'Lugar del micrófono', patron: /^(?:pon |mueve |cambia )?(?:el )?(?:microfono|boton del microfono)(?: a| hacia| en)?(?: la| el)? ?(arriba|abajo)?(?: a la| al)? ?(izquierda|derecha)?$/,
        hacer: m => { if (!m[1] && !m[2]) return false; const q = prefAcc(); const [v0, h0] = q.pos.split('-'); q.pos = (m[1] || v0) + '-' + (m[2] || h0); guardarAcc(q); VozAccesible.configurar({ posicion: q.pos }); const s = $('#acc-pos'); if (s) s.value = q.pos; VozAccesible.aviso('Micrófono: ' + q.pos.replace('-', ' a la ') + '.'); } },
      { nombre: 'Tamaño del micrófono', patron: /^(?:pon el |haz el )?microfono (grande|mas grande|normal|chico|pequeno|mas chico)$/,
        hacer: m => { const q = prefAcc(); q.tam = /grande/.test(m[1]) ? 'grande' : 'normal'; guardarAcc(q); VozAccesible.configurar({ tamano: q.tam }); const c = $('#acc-tam'); if (c) c.checked = q.tam === 'grande'; VozAccesible.aviso('Micrófono ' + (q.tam === 'grande' ? 'grande' : 'normal') + '.'); } },
      { nombre: 'Pedir', patron: s => !!USUARIO && VERBOS_EVAU.test(s), hacer: (m, s, t) => pedirAEVAU(t) ? true : false }
    ]
  });
  if (p.voz) vozLocalLista().then(() => { const l = lugarParaDictar(); if (l.SR) VozAccesible.encender(); else aviso(MSG_VOZ[l.motivo]); });
}
/* Ajustes → «Dictado dentro del aparato»: dice si este navegador puede y, si hace falta, baja el español */
const TEXTO_VOZ_LOCAL = {
  'sin-revisar': 'Revisando si este navegador reconoce la voz dentro del aparato…',
  available: 'Listo: este navegador reconoce la voz dentro del aparato. El 🎙 Dictar y el control por voz funcionan sin mandar el audio a internet.',
  downloadable: 'Este navegador puede reconocer la voz dentro del aparato, pero antes necesita bajar el español una sola vez (requiere internet en ese momento).',
  downloading: 'Este navegador está bajando el español para dictar sin internet. Vuelva a esta pantalla en unos minutos.',
  unavailable: 'Este navegador no reconoce español dentro del aparato. Para cuidar los datos de los niños, el micrófono de EVAU queda apagado; use el micrófono del teclado o Chrome actualizado en una computadora.',
  'sin-api': 'Este navegador no puede reconocer la voz dentro del aparato. Para cuidar los datos de los niños, el micrófono de EVAU queda apagado; use el micrófono del teclado o Chrome actualizado en una computadora.'
};
function cajaVozLocal() { return `<div class="caja" id="voz-local"><h2>Dictado dentro del aparato</h2><p id="voz-local-t">${esc(TEXTO_VOZ_LOCAL[VOZ_LOCAL.estado] || TEXTO_VOZ_LOCAL.unavailable)}</p>${VOZ_LOCAL.estado === 'downloadable' ? '<button class="sec" id="voz-bajar">Bajar el español</button>' : ''}<p class="nota">${esc(AVISO_AUDIO)}</p></div>`; }
function activarVozLocal() {
  const repintar = () => { const c = $('#voz-local'); if (c) { c.outerHTML = cajaVozLocal(); activarVozLocal(); } };
  if (VOZ_LOCAL.estado === 'sin-revisar') vozLocalLista().then(repintar);
  const b = $('#voz-bajar'); if (b) b.onclick = async () => { b.disabled = true; b.textContent = 'Bajando…'; await bajarVozLocal(); repintar(); };
}

/* Un solo micrófono a la vez: cuando un 🎙 Dictar de EVAU escucha, el control por voz espera.
   Si el control por voz estaba encendido, ese dictado también termina diciendo «terminar dictado». */
const FIN_DICTADO_VOZ = /\s*\b(terminar dictado|termina el dictado|listo ya|ya termine|punto final)\b[.!]?\s*$/i;
const encenderDictadoBase = encenderDictado;
encenderDictado = function (op) {
  const estaba = window.VozAccesible && VozAccesible.pausar();
  if (!estaba) return encenderDictadoBase(op);
  const sep = op.separador ?? ' ', escribirBase = op.escribir || ((frases, base) => { op.caja.value = componer(base, frases, sep); });
  const ctl = encenderDictadoBase(Object.assign({}, op, {
    escribir: (frases, base) => {
      const ult = frases[frases.length - 1] || '';
      if (FIN_DICTADO_VOZ.test(sinAcentos(ult))) {
        const f = frases.slice(); f[f.length - 1] = ult.slice(0, ult.length - sinAcentos(ult).match(FIN_DICTADO_VOZ)[0].length).trim();
        if (/^punto final/i.test(sinAcentos(ult).match(FIN_DICTADO_VOZ)[0].trim()) && f[f.length - 1] && !/[.!?]$/.test(f[f.length - 1])) f[f.length - 1] += '.';
        if (!f[f.length - 1]) f.pop();
        escribirBase(f, base); setTimeout(detenerVoz, 0); return;
      }
      escribirBase(frases, base);
    },
    alApagar: m => { if (op.alApagar) op.alApagar(m); setTimeout(() => VozAccesible.reanudar(), 300); }
  }));
  if (!ctl) setTimeout(() => VozAccesible.reanudar(), 300);
  return ctl;
};

/* 1.20.0 (auditoría, hallazgo 10): la lectura en voz alta usa las voces del aparato. Si hay una voz en español del aparato,
   las voces por internet ni se ofrecen; si solo hay voces por internet, se pregunta antes de leer (una vez por sesión). */
const VOCES = { permiso: null, preguntando: false, cola: [] };
const TEXTO_SOLO_EN_LINEA = 'En este aparato solo hay voces que funcionan por internet. Si EVAU lee en voz alta, el texto (que puede tener datos de alumnos) se envía a la empresa que da la voz, como Google o Microsoft. Para leer sin internet, instale una voz en español en la configuración del aparato.';
const esEspanol = v => /^es(-|_|$)/i.test(v.lang || '');
function preguntarVoces(hablar) {
  VOCES.preguntando = true;
  const v = abrirModal(`<h2>Lectura en voz alta</h2><p class="aviso-voces">${esc(TEXTO_SOLO_EN_LINEA)}</p><div class="fila"><button class="sec" data-no>No leer</button><button data-si>Leer con voz por internet</button></div>`);
  const fin = si => { const c = VOCES.cola.splice(0); VOCES.permiso = si; VOCES.preguntando = false; v.cerrar(); c.forEach(u => si ? hablar(u) : u.onend && u.onend()); };
  $('[data-si]', v).onclick = () => fin(true); $('[data-no]', v).onclick = () => fin(false);
  $('[data-no]', v).focus();
}
(() => {
  const S = window.speechSynthesis;
  if (!S || S.__evau) return;
  const todas = S.getVoices.bind(S), hablar = S.speak.bind(S), callar = S.cancel.bind(S);
  S.__evau = true;
  S.getVoices = () => { const t = todas() || []; return t.some(v => esEspanol(v) && v.localService) ? t.filter(v => !esEspanol(v) || v.localService) : t; };
  S.cancel = () => { VOCES.cola.length = 0; callar(); };
  S.speak = u => {
    const es = (todas() || []).filter(esEspanol), soloEnLinea = es.length > 0 && !es.some(v => v.localService);
    if (!soloEnLinea || VOCES.permiso === true) return hablar(u);
    if (VOCES.permiso === false) { setTimeout(() => u.onend && u.onend(), 0); return; }
    VOCES.cola.push(u); if (!VOCES.preguntando) preguntarVoces(hablar);
  };
})();
