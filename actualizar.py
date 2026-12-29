"""Uso: python actualizar.py nuevo.geojson  ->  regenera datos.js"""
import json, sys, re, datetime
def t(v): return "" if v in (None, "No Aplica", "None") else str(v).strip()
out = []
for f in json.load(open(sys.argv[1], encoding="utf-8"))["features"]:
    p = f["properties"]
    if not t(p.get("estado")).lower().startswith("vigente") or not f.get("geometry"): continue
    lng, lat = f["geometry"]["coordinates"][:2]
    tipo, urg = t(p.get("tipo")), t(p.get("tipo_urge"))
    if "hospital" in tipo.lower(): cat = "Hospital"
    elif re.search(r"\b(SAPU|SAR|SUR)\b", urg + " " + tipo): cat = "Urgencia"
    elif t(p.get("prestador")) == "Privado": cat = "Privado"
    else: cat = "APS"
    via = "" if p.get("via") in ("Calle", "Otro", None) else p["via"]
    com = t(p.get("nom_comuna"))
    dire = " ".join(x for x in (via, t(p.get("direccion")), t(p.get("numero"))) if x)
    fono = re.split(r"[/;]", t(p.get("fono")))[0].strip()
    out.append([t(p.get("nombre")), tipo, cat, f"{dire}, {com}" if dire else com, com, fono,
                round(lat, 6), round(lng, 6), int(t(p.get("urgencia")).upper() == "SI")])
hoy = datetime.date.today().isoformat()
open("datos.js", "w", encoding="utf-8").write("const DATOS=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")
s = open("sw.js").read()
open("sw.js", "w").write(re.sub(r"const V='[^']*'", f"const V='{hoy}-{len(out)}'", s))
print(len(out), "establecimientos")
