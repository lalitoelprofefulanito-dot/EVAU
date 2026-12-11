#!/usr/bin/env python3
"""Auditor de las 4 D (Duplicación, Desviación, Diluvio, Disfraz).

Revisa archivos .html/.js de una app escolar (HTML + JS sin framework) y
cuenta señales de riesgo. No corrige nada: solo reporta, con número de línea.

Uso:  python3 auditar.py ARCHIVO [ARCHIVO ...] [--json salida.json]
"""
import json
import re
import sys
from pathlib import Path

# Cada revisión: (clave, D, descripción, expresión regular, gravedad)
REVISIONES = [
    ("catch_vacio", "Disfraz", "catch vacío: el error desaparece sin aviso (muchos son inofensivos: micrófono, preferencias)",
     r"catch\s*(\([^)]*\))?\s*\{\s*\}", "media"),
    ("catch_solo_consola", "Disfraz", "catch que solo escribe en la consola (el usuario no se entera)",
     r"catch\s*(\([^)]*\))?\s*\{\s*console\.\w+\([^{}]*\);?\s*\}", "media"),
    ("pendiente", "Disfraz", "marca de trabajo pendiente o simulado (TODO, FIXME, mock, dummy, simulado)",
     r"\b(TODO|FIXME|XXX|HACK)\b|\b(mock|dummy|fake)\w*|\bsimulad[oa]s?\b", "media"),
    ("azar_en_datos", "Disfraz", "Math.random (revisar que no invente datos)",
     r"Math\.random\(", "baja"),
    ("texto_fijo_comparado", "Desviación", "comparación por inicio/fin de un texto que termina en número (frágil: «Ronda 3» también atrapa «Ronda 30»)",
     r"\.(startsWith|endsWith|includes)\(\s*(['\"`][^'\"`]*\d['\"`]|[A-Za-z_.]*nombre[A-Za-z_.]*)\s*\)", "media"),
    ("guardado_silencioso", "Disfraz", "escritura de datos cuyo error se ignora (si falla, nadie se entera de que no se guardó)",
     r"try\s*\{[^{}]*(setItem|\.put\(|\.add\(|writeFile)[^{}]*\}\s*catch\s*(\([^)]*\))?\s*\{\s*\}", "alta"),
    ("html_sin_escapar", "Disfraz", "innerHTML / insertAdjacentHTML (revisar que el texto del usuario se escape)",
     r"\.(innerHTML|outerHTML)\s*\+?=|insertAdjacentHTML\(", "baja"),
    ("almacen_local", "Disfraz", "guarda en el navegador (localStorage / IndexedDB)",
     r"localStorage\.setItem|indexedDB\.open", "info"),
]


def lineas_de(texto, patron):
    rx = re.compile(patron, re.I if patron.startswith(r"\b(TODO") else 0)
    encontrados = []
    for n, linea in enumerate(texto.splitlines(), 1):
        if rx.search(linea):
            encontrados.append(n)
    return encontrados


def auditar(ruta, persiste_app=False):
    texto = Path(ruta).read_text(encoding="utf-8", errors="replace")
    lineas = texto.splitlines()
    largos = [len(l) for l in lineas]
    r = {"archivo": str(ruta), "lineas": len(lineas), "bytes": len(texto.encode()),
         "linea_mas_larga": max(largos) if largos else 0,
         "lineas_mayores_200": sum(1 for x in largos if x > 200), "hallazgos": {}}
    for clave, d, desc, patron, grav in REVISIONES:
        ns = lineas_de(texto, patron)
        if ns:
            r["hallazgos"][clave] = {"D": d, "descripcion": desc, "gravedad": grav,
                                     "total": len(ns), "lineas": ns[:8]}
    # Persistencia: guarda en el navegador pero ningún archivo de la app pide almacenamiento persistente
    # (basta con pedirlo una vez, en el archivo que abre la base de datos)
    guarda = "almacen_local" in r["hallazgos"]
    persiste = persiste_app or "navigator.storage.persist" in texto
    r["pide_persistencia"] = persiste
    if guarda and not persiste:
        r["hallazgos"]["sin_persistencia"] = {
            "D": "Disfraz", "gravedad": "alta", "total": 1, "lineas": [],
            "descripcion": "guarda en el navegador sin pedir navigator.storage.persist(): "
                           "Safari/iPhone puede borrar los datos tras 7 días sin uso"}
    return r


def main(argv):
    salida_json = None
    if "--json" in argv:
        i = argv.index("--json"); salida_json = argv[i + 1]; argv = argv[:i] + argv[i + 2:]
    persiste_app = any("navigator.storage.persist" in Path(a).read_text(encoding="utf-8", errors="replace") for a in argv)
    resultados = [auditar(a, persiste_app) for a in argv]
    for r in resultados:
        print(f"\n=== {r['archivo']}  ({r['lineas']} líneas, {r['bytes']//1024} KB; "
              f"línea más larga {r['linea_mas_larga']} car.; {r['lineas_mayores_200']} líneas >200)")
        if not r["hallazgos"]:
            print("  sin señales")
        for k, h in sorted(r["hallazgos"].items(), key=lambda kv: ["alta", "media", "baja", "info"].index(kv[1]["gravedad"])):
            print(f"  [{h['gravedad']:5}] {h['D']:10} {h['total']:4}× {h['descripcion']}  líneas: {h['lineas']}")
    if salida_json:
        Path(salida_json).write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
