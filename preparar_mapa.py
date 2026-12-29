"""Convierte los límites municipales en docs/mapa.json (trazos SVG ya proyectados).

Fuente: DANE, Marco Geoestadístico Nacional 2018, vía el paquete npm @john-guerra/geo-colombia (MIT).
Antes, simplificar con mapshaper conservando fronteras comunes:
  npx mapshaper municipalities.geo.json \
    -each 'c=MPIO_CDPMP=="94663"?"94343":MPIO_CDPMP, d=c.slice(0,2)' -dissolve c copy-fields=d \
    -simplify 30% weighted keep-shapes -o mun.json format=geojson -dissolve d -o dep.json format=geojson
Uso: python preparar_mapa.py mun.json dep.json sanAndresProvidencia.json
Mapiripana (94663) se une a Barrancominas (94343); Nuevo Belén de Bajirá (27493) no tiene polígono propio.
"""
import json
import math
import re
import sys
from pathlib import Path

DOCS = Path(__file__).parent / "docs"
K = math.cos(math.radians(4))
W, X0, X1, Y0, Y1 = 8000, -79.25, -66.75, -4.35, 12.65
E = W / ((X1 - X0) * K)
H = round((Y1 - Y0) * E)
# Recuadros ampliados del archipiélago: código -> (lon, lat centro, x, y destino, ampliación)
ISLAS = {"88001": (-81.715, 12.545, 520, 1050, 9), "88564": (-81.375, 13.355, 900, 420, 9)}


def punto(c, lon, lat):
    if c in ISLAS:
        lo, la, x, y, z = ISLAS[c]
        return round(x + (lon - lo) * K * E * z), round(y - (lat - la) * E * z)
    return round((lon - X0) * K * E), round((Y1 - lat) * E)


def trazo(f, c):
    g = f["geometry"]
    partes = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    out, xs, ys = [], [], []
    for anillo in (r for p in partes for r in p):
        pts = [punto(c, *q[:2]) for q in anillo]
        pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
        if len(pts) < 4:
            continue
        xs += [q[0] for q in pts]
        ys += [q[1] for q in pts]
        rel = "".join(f"{b[0]-a[0]} {b[1]-a[1]} " for a, b in zip(pts, pts[1:]))
        out.append(f"m{pts[0][0]} {pts[0][1]}l{rel.strip()}z".replace(" -", "-"))
    # 'm' relativo tras 'z' parte del inicio del anillo anterior: se usa M absoluto
    return "".join(o.replace("m", "M", 1) for o in out), [min(xs), min(ys), max(xs), max(ys)]


mun, cajas = {}, {}
islas = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
def poligonos(x):
    """Todos los polígonos de un GeoJSON cualquiera."""
    if x["type"] == "FeatureCollection":
        return [p for f in x["features"] for p in poligonos(f)]
    if x["type"] == "Feature":
        return poligonos(x["geometry"])
    return [x["coordinates"]] if x["type"] == "Polygon" else x["coordinates"]


# Costa detallada: Providencia y Santa Catalina quedan al norte de 13° N
costa = {"88001": [], "88564": []}
for pol in poligonos(islas):
    costa["88564" if pol[0][0][1] > 13 else "88001"].append(pol)
for f in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]:
    c = f["properties"]["c"]
    if c in costa:
        f = {"geometry": {"type": "MultiPolygon", "coordinates": costa[c]}}
    mun[c], b = trazo(f, c)
    a = cajas.get(c[:2], b)
    cajas[c[:2]] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
dep = {}
for f in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["features"]:
    d = f["properties"]["d"]
    if d != "88":
        dep[d] = trazo(f, d)[0]
s = (DOCS / "nacional.js").read_text(encoding="utf-8")
esperados = {m[0] for m in json.loads(s[s.index("{"):].rstrip().rstrip(";"))["municipios"]}
if set(mun) != esperados - {"27493"} or not all(mun.values()):
    raise SystemExit(f"Los códigos no cuadran: faltan {esperados - set(mun)}, sobran {set(mun) - esperados}")
(DOCS / "mapa.json").write_text(json.dumps({"w": W, "h": H, "m": mun, "d": dep, "caja": cajas}, separators=(",", ":")), encoding="utf-8")
print(f"{len(mun)} polígonos, {len(dep)} contornos departamentales, {W}x{H}, {(DOCS / 'mapa.json').stat().st_size // 1024} KB")
