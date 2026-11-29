// Devuelve los elementos visibles de la página que quedan debajo de la franja «Te escucho» o del micrófono encendido.
((todo, ambito) => {
  const ui = '#va-mic,#va-barra,#va-aviso,#va-ayuda,#va-badges';
  const zonas = [...document.querySelectorAll('#va-barra:not([hidden]),#va-mic.on')].map(e => e.getBoundingClientRect());
  const malos = [], cruza = (a, b) => a.left < b.right - 1 && a.right > b.left + 1 && a.top < b.bottom - 1 && a.bottom > b.top + 1;
  // la franja y el micrófono entre sí: el micrófono no debe tapar botones ni texto de la franja
  const mic = document.querySelector('#va-mic.on');
  if (mic) document.querySelectorAll('#va-barra:not([hidden]) button,#va-barra:not([hidden]) .va-n,#va-barra:not([hidden]) .va-t').forEach(e => { if (cruza(e.getBoundingClientRect(), mic.getBoundingClientRect())) malos.push('micrófono tapa ' + (e.textContent || '').trim().slice(0, 30)); });
  const W = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n; const vistos = new Set();
  while ((n = W.nextNode())) {
    const el = n.parentElement; if (!el || !n.textContent.trim() || el.closest(ui) || vistos.has(el)) continue;
    if (ambito && !el.closest(ambito)) continue;
    const cs = getComputedStyle(el); if (cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    if (el.checkVisibility && !el.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true, opacityProperty: true })) continue;
    if (el.closest('details:not([open])') && !el.closest('summary')) continue;
    const rg = document.createRange(); rg.selectNodeContents(n);
    for (const r of rg.getClientRects()) {
      if (r.width < 1 || r.height < 1 || r.bottom <= 0 || r.top >= innerHeight) continue;
      // solo cuenta si de verdad se ve: el elemento de arriba en ese punto debe ser la franja o el micrófono
      let fijo = false; for (let a = el; a && a !== document.body; a = a.parentElement) { const p = getComputedStyle(a).position; if (p === 'fixed' || p === 'sticky') { fijo = true; break; } }
      if (!todo && !fijo) continue;
      // fuera de la vista de un contenedor con su propio desplazamiento: no se ve, no cuenta
      let recortado = false; for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { const o = getComputedStyle(a).overflowY; if (o !== 'visible') { const ar = a.getBoundingClientRect(); if (r.bottom <= ar.top + 1 || r.top >= ar.bottom - 1) { recortado = true; break; } } }
      if (recortado) continue;
      if (zonas.some(z => cruza(r, z))) { const x = Math.min(Math.max(r.left + r.width / 2, 1), innerWidth - 2), y = Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 2); const top = document.elementFromPoint(x, y);
        if (top && top.closest(ui)) { vistos.add(el); malos.push((el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40)); break; } }
    }
  }
  return malos;
})
