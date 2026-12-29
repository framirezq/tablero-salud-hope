"""Genera los datos nacionales del tablero desde la carpeta local del proyecto.

Uso: python preparar_nacional.py "C:/ruta/vigilacia salud"
Requiere pandas, pyarrow y pyyaml. Escribe docs/nacional.js, docs/d/<depto>.json y docs/p/<evento>.json.

Privacidad (Ley 1581 de 2012):
- Los conteos de 1 a 4 salen como -1 (suprimido), sin tasa.
- No se publica tasa_suavizada_eb: permitiría deducir conteos suprimidos.
- Se oculta la tasa departamental cuando permite deducir por resta un municipio suprimido.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).parent
BASE = Path(sys.argv[1])
ANIOS = list(range(2018, 2026))
REF = 2024
NOMBRES = {
    "dengue": "Dengue", "malaria": "Malaria", "leishmaniasis_cutanea": "Leishmaniasis cutánea", "chagas": "Chagas",
    "leptospirosis": "Leptospirosis", "agresiones_rabia": "Agresiones por animales (rabia)",
    "accidente_ofidico": "Accidente ofídico", "lesiones_explosivos": "Lesiones por explosivos",
    "tuberculosis": "Tuberculosis", "vih_sida": "VIH/SIDA", "hepatitis_b": "Hepatitis B", "hepatitis_c": "Hepatitis C",
    "lepra": "Lepra", "sifilis_gestacional": "Sífilis gestacional", "sifilis_congenita": "Sífilis congénita",
    "mortalidad_materna": "Mortalidad materna", "morbilidad_materna_extrema": "Morbilidad materna extrema",
    "mortalidad_perinatal": "Mortalidad perinatal", "parto_no_institucional": "Parto no institucional",
    "bajo_peso_al_nacer": "Bajo peso al nacer", "prematurez": "Prematurez", "anomalias_congenitas": "Anomalías congénitas",
    "hipotiroidismo_congenito": "Hipotiroidismo congénito", "fecundidad_10_14": "Fecundidad 10 a 14 años",
    "fecundidad_15_19": "Fecundidad 15 a 19 años", "desnutricion_aguda_menor5": "Desnutrición aguda en menores de 5",
    "mortalidad_ira": "Mortalidad por IRA en menores de 5", "mortalidad_eda": "Mortalidad por EDA en menores de 5",
    "tos_ferina": "Tos ferina", "parotiditis": "Parotiditis", "varicela": "Varicela", "intento_suicidio": "Intento de suicidio",
    "violencia_genero": "Violencia de género e intrafamiliar", "intoxicacion_psicoactivas": "Intoxicación por psicoactivos",
    "intoxicacion_plaguicidas": "Intoxicación por plaguicidas", "intoxicacion_medicamentos": "Intoxicación por medicamentos",
}
EV = list(NOMBRES)
# Sin ranking público entre municipios: puede estigmatizar (decisión 2026-12-28)
SIN_RANKING = {"intento_suicidio", "vih_sida", "violencia_genero"}


def leer(ruta):
    return pd.read_csv(BASE / "data/03_processed" / ruta, dtype={"divipola": str, "cod_dpto": str},
                       encoding="utf-8-sig", low_memory=False)


def exigir(ok, msg):
    if not ok:
        raise SystemExit("Validación fallida: " + msg)


def num(x):
    return None if pd.isna(x) else round(float(x), 1)


def tabla(df, llaves):
    """{llaves: [valor por año]}; -1 = suprimido, None = sin dato."""
    df = df.assign(v=[-1 if s else num(t) for s, t in zip(df.suprimido, df.tasa)])
    out = {}
    for f in df[llaves + ["anio", "v"]].itertuples(index=False):
        out.setdefault(tuple(f[:-2]), [None] * len(ANIOS))[ANIOS.index(f.anio)] = None if pd.isna(f.v) else f.v
    return out


mun = leer("publicable/tasas_municipales.csv").query("evento in @EV")
dep = leer("publicable/tasas_departamentales.csv").query("evento in @EV")
nac = leer("publicable/tasas_nacionales.csv").query("evento in @EV")
han = leer("hanlon_a_municipal.csv")
grupos = yaml.safe_load((BASE / "config/matriz_c_pearl.yaml").read_text(encoding="utf-8"))["problemas"]

exigir(set(mun.evento) == set(EV) == set(han.evento) == set(grupos), "los 36 problemas no coinciden entre archivos")
exigir(not ((mun.casos > 0) & (mun.casos < 5)).any(), "hay conteos municipales de 1 a 4 sin suprimir")
exigir(mun.loc[mun.suprimido, ["casos", "tasa"]].isna().all().all(), "hay tasas en filas suprimidas")
exigir(not mun.duplicated(["evento", "divipola", "anio"]).any(), "filas municipales duplicadas")

# Supresión complementaria en departamentos
k = mun.groupby(["evento", "cod_dpto", "anio"]).agg(k=("suprimido", "sum"), vis=("casos", "sum")).reset_index()
dep = dep.merge(k, on=["evento", "cod_dpto", "anio"], how="left")
resto = dep.casos - dep.casos_sin_municipio.fillna(0) - dep.vis
riesgo = ~dep.suprimido & (dep.k > 0) & ((dep.k == 1) | (resto <= dep.k) | (resto >= 4 * dep.k))
dep.loc[riesgo, "tasa"] = float("nan")
print(f"Tasas departamentales ocultas por supresión complementaria: {int(riesgo.sum())} de {len(dep)}")

lista = han.drop_duplicates("divipola").sort_values("divipola")[["divipola", "municipio", "cod_dpto", "departamento"]]
codigos = list(lista.divipola)
exigir(lista.divipola.str.fullmatch(r"\d{5}").all(), "DIVIPOLA inválida")

pin = pd.read_parquet(BASE / "data/02_staging/hdx/pin_severidad.parquet")


def pserie(anio, var, sector):
    q = pin[(pin.anio_plan == anio) & (pin.variable == var) & (pin.sector == sector)].dropna(subset=["divipola"])
    return q.drop_duplicates("divipola").set_index("divipola").valor


pn = {a: pserie(a, "pin", "PiN final") for a in (2025, 2026)}
pb = {a: pserie(a, "poblacion", "Total") for a in (2025, 2026)}
sf, ss = pserie(2026, "severidad", "Severidad final"), pserie(2026, "severidad", "Salud")


def pct(a, c):
    p, n = pb[a].get(c), pn[a].get(c)
    if p is None or n is None or pd.isna(p) or pd.isna(n) or p <= 0:
        return None
    exigir(n <= p * 1.005, f"PiN mayor que la población en {c} ({a})")
    return round(100 * n / p, 1)


def sev(s, c):
    x = s.get(c)
    return None if x is None or pd.isna(x) or x < 1 else int(x)


tm, td, tn = tabla(mun, ["divipola", "evento"]), tabla(dep, ["cod_dpto", "evento"]), tabla(nac, ["evento"])
a = han.set_index(["divipola", "evento"]).A_final.astype(int)
exigir(a.between(0, 10).all(), "puntaje A fuera de 0 a 10")
falta = set((c, e) for c in codigos for e in EV) - set(a.index)
con_tasa = [x for x in falta if tm[x][ANIOS.index(REF)] is not None]
exigir(not con_tasa, f"falta el puntaje A aunque hay tasa en {con_tasa[:5]}")
print(f"Sin puntaje A por denominador 0: {len(falta)}")
i24 = ANIOS.index(REF)
u = mun.drop_duplicates("evento").set_index("evento")
docs = RAIZ / "docs"


def guardar(ruta, x):
    (docs / ruta).parent.mkdir(exist_ok=True)
    (docs / ruta).write_text(json.dumps(x, ensure_ascii=False, allow_nan=False, separators=(",", ":")), encoding="utf-8")


filas = []
for m in lista.itertuples():
    c = m.divipola
    p26 = pn[2026].get(c)
    filas.append([c, m.municipio, m.cod_dpto, pct(2026, c), None if p26 is None or pd.isna(p26) else round(p26),
                  pct(2025, c), sev(sf, c), sev(ss, c)])
deptos = {d.cod_dpto: d.departamento for d in lista.drop_duplicates("cod_dpto").itertuples()}
for d in deptos:
    guardar(f"d/{d}.json", {"dep": [td.get((d, e)) for e in EV],
                            "mun": {c: {"t": [tm[(c, e)] for e in EV], "a": [int(a[(c, e)]) if (c, e) in a.index else None for e in EV]}
                                    for c in codigos if c[:2] == d}})
for viejo in (docs / "p").glob("*.json"):
    viejo.unlink()
for e in EV:
    if e in SIN_RANKING:
        continue
    guardar(f"p/{e}.json", [[tm[(c, e)][i] for c in codigos] for i in range(len(ANIOS))])  # [año][municipio]
N = {"anios": ANIOS, "deptos": deptos, "municipios": filas,
     "eventos": [{"id": e, "n": NOMBRES[e], "g": grupos[e]["grupo"], "u": u.unidad_tasa[e],
                  "oc": u.lugar[e] == "ocurrencia", "rk": e not in SIN_RANKING, "nac": tn[(e,)]} for e in EV]}
N["version"] = hashlib.sha256(b"".join(f.read_bytes() for f in [*sorted(docs.glob("[dp]/*.json")), *docs.glob("mapa.json")])).hexdigest()[:8]
(docs / "nacional.js").write_text("window.NAC = " + json.dumps(N, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace('],["', '],\n["') + ";\n",
                                  encoding="utf-8")
sin = [f[1] for f in filas if f[3] is None]
print(f"{len(filas)} municipios y áreas no municipalizadas, {len(deptos)} departamentos, {len(EV)} problemas; sin PiN 2026: {len(sin)} {sin[:8]}")
print("PiN 2026 = 0:", sum(f[4] == 0 for f in filas), "| suprimidos 2024:", sum(tm[(c, e)][i24] == -1 for c in codigos for e in EV))
js = hashlib.sha256((docs / "nacional.js").read_bytes()).hexdigest()[:8]
pag = docs / "index.html"
html, k = re.subn(r'src="nacional\.js[^"]*"', f'src="nacional.js?v={js}"', pag.read_text(encoding="utf-8"))
exigir(k == 1, "no se encontró el enlace a nacional.js en index.html")
pag.write_text(html, encoding="utf-8")
