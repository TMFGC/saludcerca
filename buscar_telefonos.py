"""Propone teléfonos desde DEIS (datos.gob.cl) y OpenStreetMap. No reemplaza la verificación.
Uso: pip install openpyxl
     python buscar_telefonos.py telefonos_saludcerca.xlsx data_establecimientos_salud.geojson"""
import csv, io, json, re, sys, math, unicodedata, urllib.request, urllib.parse
from difflib import SequenceMatcher
from openpyxl import load_workbook

API = "https://datos.gob.cl/api/3/action/resource_show?id=2c44d782-3365-44e3-aefb-2c8b8363a1bc"

def bajar(url, data=None):
    req = urllib.request.Request(url, data, {"User-Agent": "SaludCercaChile/1.0"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return r.read()

def norm(t):
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode()
    return t.lower().strip()

def codigo(v):
    return str(v or "").strip().removesuffix(".0")

def telefono(v):
    d = re.sub(r"\D", "", re.split(r"[/;,]", str(v or ""))[0])
    if len(d) == 9: d = "56" + d
    return "+" + d if len(d) == 11 and d.startswith("56") and len(set(d[-6:])) > 1 else ""

def deis(codigos):
    url = json.loads(bajar(API))["result"]["url"]
    crudo = bajar(url)
    try: texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError: texto = crudo.decode("latin-1")
    sep = max(";,\t", key=texto.split("\n")[0].count)
    filas = list(csv.DictReader(io.StringIO(texto), delimiter=sep))
    cols = list(filas[0])
    tel = [c for c in cols if "fono" in norm(c)]
    print("Columnas de DEIS:", cols)
    if not tel:
        print("DEIS: el archivo no trae columna de teléfono."); return {}
    # la columna de código es la que más coincide con cod_vig
    cod = max((c for c in cols if "cod" in norm(c)), key=lambda c: len(codigos & {codigo(f[c]) for f in filas}))
    out = {}
    for f in filas:
        n = next((t for t in (telefono(f[c]) for c in tel) if t), "")
        if n: out[codigo(f[cod])] = n
    return out

def osm():
    q = """[out:json][timeout:240];area["ISO3166-1"="CL"][admin_level=2]->.c;
(nwr(area.c)[amenity~"^(hospital|clinic|doctors|dentist)$"];nwr(area.c)[healthcare];);out center tags;"""
    res = json.loads(bajar("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": q}).encode()))
    out = []
    for e in res["elements"]:
        t, p = e.get("tags", {}), e.get("center", e)
        n = telefono(t.get("phone") or t.get("contact:phone"))
        if n and t.get("name"): out.append((p["lat"], p["lon"], norm(t["name"]), n))
    return out

def cercano(lat, lng, nombre, puntos):
    mejor = (0, "")
    for la, lo, nom, tel in puntos:
        metros = math.hypot((la - lat) * 111320, (lo - lng) * 111320 * math.cos(math.radians(lat)))
        if metros <= 250:
            s = SequenceMatcher(None, norm(nombre), nom).ratio()
            if s > mejor[0]: mejor = (s, tel)
    return mejor if mejor[0] >= 0.6 else (0, "")

def main(xlsx, geojson):
    geo = {codigo(f["properties"]["cod_vig"]): f["geometry"]["coordinates"]
           for f in json.load(open(geojson, encoding="utf-8"))["features"] if f.get("geometry")}
    wb = load_workbook(xlsx); h = wb["Correcciones"]
    for col, t in zip((12, 13, 14), ("telefono_sugerido", "origen_sugerencia", "similitud")):
        h.cell(1, col, t); h.column_dimensions["LMN"[col - 12]].width = 22
    fuentes = []
    for nombre, f in (("DEIS", lambda: deis(set(geo))), ("OSM", osm)):
        try: fuentes.append((nombre, f()))
        except Exception as e: print(f"{nombre}: no se pudo consultar ({e})")
    if not fuentes: sys.exit("Ninguna fuente respondió; no se modificó la hoja.")
    datos = dict(fuentes); total = 0
    for r in range(2, h.max_row + 1):
        cod, nom = codigo(h.cell(r, 2).value), h.cell(r, 3).value
        sug = ("", "", None)
        if cod in datos.get("DEIS", {}):
            sug = (datos["DEIS"][cod], "DEIS", None)
        elif cod in geo and datos.get("OSM"):
            s, tel = cercano(geo[cod][1], geo[cod][0], nom, datos["OSM"])
            if tel: sug = (tel, "OpenStreetMap", round(s, 2))
        for col, v in zip((12, 13, 14), sug): h.cell(r, col, v or None)
        total += bool(sug[0])
    salida = xlsx.replace(".xlsx", "_sugerencias.xlsx")
    wb.save(salida); print(total, "sugerencias guardadas en", salida)

if __name__ == "__main__":
    main(*sys.argv[1:3])
