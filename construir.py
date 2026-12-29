"""Valida los CSV de datos/ y genera docs/datos.js, que lee el tablero.

Uso: python construir.py   (solo biblioteca estándar)
Se detiene sin escribir nada si una validación falla.
"""
import csv
import hashlib
import json
import re
from pathlib import Path

RAIZ = Path(__file__).parent
PROHIBIDAS = re.compile(r"caso(s)?$|conteo|muerte|nombre_paciente|documento", re.I)


def leer(nombre):
    with open(RAIZ / "datos" / nombre, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        raise SystemExit(f"{nombre}: archivo vacío")
    for col in filas[0]:
        if col != "pocos_casos" and PROHIBIDAS.search(col):
            raise SystemExit(f"{nombre}: la columna '{col}' parece un conteo o dato personal; no se publica")
    return filas


municipios = leer("municipios.csv")
codigos = [m["divipola"] for m in municipios]
if len(set(codigos)) != len(codigos) or not all(re.fullmatch(r"\d{5}", c) for c in codigos):
    raise SystemExit("municipios.csv: DIVIPOLA repetida o que no tiene 5 dígitos")

problemas = []
for f in leer("puntaje_a_2024.csv"):
    try:
        a = [int(f[c]) for c in codigos]
    except (KeyError, TypeError, ValueError):
        raise SystemExit(f"puntaje_a_2024.csv: falta un puntaje o no es entero en '{f['problema']}'")
    if not all(0 <= x <= 10 for x in a):
        raise SystemExit(f"puntaje_a_2024.csv: puntaje fuera de 0 a 10 en '{f['problema']}'")
    problemas.append({"n": f["problema"], "g": f["grupo"], "pocos": f["pocos_casos"] == "1", "a": a})
if len({p["n"] for p in problemas}) != len(problemas):
    raise SystemExit("puntaje_a_2024.csv: hay problemas repetidos")

series = {}
for f in leer("series_nacionales.csv"):
    s = series.setdefault(f["indicador"], {"n": f["indicador"], "u": f["unidad"], "v": []})
    s["v"].append([int(f["anio"]), float(f["tasa"]), f["preliminar"] == "1"])

humanitario = []
for f in leer("humanitario.csv"):
    v = {k: float(x) for k, x in f.items() if k not in ("divipola", "nombre")}
    if not (0 <= v["pin_pct_2026"] <= 100 and 0 <= v["pin_pct_2025"] <= 100
            and 1 <= v["severidad_final_2026"] <= 5 and 1 <= v["severidad_salud_2026"] <= 5):
        raise SystemExit(f"humanitario.csv: valor fuera de rango en {f['nombre']}")
    humanitario.append({"c": f["divipola"], "n": f["nombre"], **v})
if [h["c"] for h in humanitario[:len(codigos)]] != codigos:
    raise SystemExit("humanitario.csv: los municipios no coinciden con municipios.csv")

datos = {"municipios": [{"c": m["divipola"], "n": m["municipio"], "d": m["departamento"]} for m in municipios],
         "problemas": problemas, "series": list(series.values()),
         "humanitario": humanitario}
(RAIZ / "docs" / "datos.js").write_text(
    "window.DATOS = " + json.dumps(datos, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
# Versión en el enlace a datos.js, para que el navegador no use datos viejos en caché
pagina = RAIZ / "docs" / "index.html"
version = hashlib.sha256((RAIZ / "docs" / "datos.js").read_bytes()).hexdigest()[:8]
html, n = re.subn(r'src="datos\.js[^"]*"', f'src="datos.js?v={version}"', pagina.read_text(encoding="utf-8"))
if n != 1:
    raise SystemExit("index.html: no se encontró el enlace a datos.js")
pagina.write_text(html, encoding="utf-8")
print(f"Listo: {len(problemas)} problemas, {len(municipios)} municipios")
for i, m in enumerate(municipios):
    print(f"  {m['municipio']}: promedio A {sum(p['a'][i] for p in problemas) / len(problemas):.1f}")
