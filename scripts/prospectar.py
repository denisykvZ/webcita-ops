#!/usr/bin/env python3
"""Busca negocios locales en OpenStreetMap con web propia, puntúa si su web está anticuada,
detecta si el negocio es hispano y extrae su email público.

Uso: python3 scripts/prospectar.py --ciudad "Houston" --limite 300 --salida prospectos/houston.csv
Diseñado para correr en GitHub Actions (red abierta). Solo usa datos públicos de empresa.
"""
import argparse, csv, json, os, re, socket, sys, time, urllib.parse, urllib.request, ssl, datetime, concurrent.futures as cf

OVERPASS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter",
            "https://overpass.private.coffee/api/interpreter"]

# Los runners de GitHub no tienen IPv6: forzamos IPv4 para evitar "Network is unreachable".
_gai = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, *a, **k: _gai(h, p, socket.AF_INET, *a, **k)
UA = "Mozilla/5.0 (compatible; WebcitaBot/1.0; +https://webcita.com/privacidad.html)"

SECTORES = {
    "construccion": ['craft~"roofer|carpenter|builder|plumber|electrician|painter|hvac|tiler|plasterer"', 'shop~"doityourself|hardware"'],
    "jardineria": ['craft~"gardener"', 'shop~"garden_centre"'],
    "limpieza": ['shop~"laundry|dry_cleaning"', 'office~"cleaning"', 'craft~"cleaning"'],
    "taller": ['shop~"car_repair|tyres|car_parts"', 'craft~"car_repair"'],
    "belleza": ['shop~"hairdresser|beauty|nails|barber"'],
    "restaurante": ['amenity~"restaurant|fast_food|cafe"', 'shop~"bakery|butcher"'],
}

PALABRAS_HISPANAS = re.compile(r"\b(taquer[ií]a|panader[ií]a|carnicer[ií]a|tortiller[ií]a|pupuser[ií]a|paleter[ií]a|"
    r"construcci[oó]n|jardiner[ií]a|limpieza|hermanos|servicios|el |la |los |las |don |do[ñn]a |"
    r"mexican|latino|hispan|cubano|salvadore|guatemal|hondure|colombian|venezolan|peruan|"
    r"garc[ií]a|rodr[ií]guez|mart[ií]nez|hern[aá]ndez|l[oó]pez|gonz[aá]lez|p[eé]rez|s[aá]nchez|ram[ií]rez|torres|flores|"
    r"rivera|g[oó]mez|d[ií]az|reyes|morales|cruz|ortiz|guti[eé]rrez|ch[aá]vez|ramos|ruiz|alvarez|mendoza|castillo|jim[eé]nez|"
    r"vasquez|v[aá]zquez|moreno|romero|herrera|medina|aguilar|garza|castro|vargas|guzm[aá]n|salazar|rojas|delgado|soto)\b", re.I)
LUGARES = re.compile(r"\b(el paso|el cajon|el monte|la marque|la jolla|la mesa|la habra|la puente|la porte|los angeles|las vegas|las colinas|los gatos|la grange|la vista)\b", re.I)
CADENAS = re.compile(r"\b(honda|toyota|nissan|ford|chevrolet|chevy|volkswagen|volvo|mercedes|bmw|audi|lexus|kia|hyundai|mini|land rover|jaguar|porsche|subaru|mazda|jeep|dodge|chrysler|buick|gmc|cadillac|acura|infiniti|rental cars?|hertz|enterprise|avis|budget|airport)\b", re.I)

def es_hispano(nombre):
    limpio = re.sub(r"\b(LA|EL|LAS|LOS|DON|MI)\b", " ", LUGARES.sub(" ", nombre))  # siglas (LA = Los Ángeles)
    return bool(PALABRAS_HISPANAS.search(limpio)) and not CADENAS.search(nombre)

SPANISH_TEXT = re.compile(r"\b(nosotros|servicios|cont[aá]ctenos|cotizaci[oó]n|llame|hablamos espa[ñn]ol|se habla espa[ñn]ol|gratis|horario)\b", re.I)
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
EXCLUIR_EMAIL = re.compile(r"(example|sentry|wixpress|godaddy|domain|yourdomain|email\.com|\.png|\.jpg|\.gif|\.webp|noreply|no-reply)", re.I)

def overpass(ciudad, filtros):
    partes = "".join(f'nwr[{f}]["website"](area.a);' for f in filtros)
    q = f'[out:json][timeout:90];area["name"="{ciudad}"]["boundary"="administrative"]->.a;({partes});out tags center 2000;'
    ultimo = None
    for url in OVERPASS:
        try:
            req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=100) as r:
                return json.load(r)["elements"]
        except Exception as e:
            ultimo = e; time.sleep(3)
    raise ultimo

def descargar(url):
    ctx = ssl.create_default_context()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
        html = r.read(800_000).decode("utf-8", "replace")
        return r.geturl(), html, time.time() - t0

GENERICAS = {"restaurant","restaurante","mexican","grill","cafe","taqueria","auto","repair","services","service","cleaning",
    "construction","roofing","salon","beauty","hair","nails","barber","shop","company","landscaping","the","and","llc","inc"}
APARCADO = re.compile(r"domain (is|may be) for sale|buy this domain|parked (free|domain)|this domain has expired|account suspended|coming soon", re.I)

WEB_MALA = re.compile(r"(google\.|facebook\.|instagram\.|youtube\.|youtu\.be|tiktok\.|wa\.me|foodbooking|menufy|clover\.com|\.mx(/|$)|yelp\.|linktr\.ee|doordash|ubereats|grubhub|toasttab|square\.site|\.pdf($|\?)|//ww\d+\.)", re.I)
EMAIL_MALO = re.compile(r"(@(qq|163|126)\.com|\.mx|lithia\.com)$", re.I)

def apto(f):
    """Reglas finales: web propia y real, sin móvil (el argumento de venta principal), email utilizable."""
    return (not WEB_MALA.search(f.get("url_final") or f.get("web", "")) and not WEB_MALA.search(f.get("web", ""))
            and "no adaptada a móvil" in (f["motivos"] if isinstance(f["motivos"], str) else "; ".join(f["motivos"])))

def coincide(nombre, html, url):
    """La web debe ser del negocio: alguna palabra distintiva del nombre aparece en la página o en el dominio."""
    texto = (html[:300_000] + " " + url).lower()
    palabras = [w for w in re.findall(r"[a-záéíóúñü]{4,}", nombre.lower()) if w not in GENERICAS]
    if not palabras:
        palabras = [w for w in re.findall(r"[a-záéíóúñü]{4,}", nombre.lower())]
    return any(w in texto for w in palabras)

def analizar(url, nombre=""):
    """Devuelve dict con puntuación de 'web anticuada' (0-100, más alto = más anticuada) y emails."""
    res = {"url_final": "", "anticuada": 0, "motivos": [], "emails": [], "espanol": False, "error": ""}
    if not url.startswith("http"):
        url = "http://" + url
    try:
        final, html, segs = descargar(url)
    except Exception as e:
        # si falla https probar http y viceversa
        try:
            alt = url.replace("https://", "http://") if url.startswith("https") else url.replace("http://", "https://")
            final, html, segs = descargar(alt)
        except Exception as e2:
            res["error"] = type(e2).__name__
            return res
    res["url_final"] = final
    if len(html) < 1500 or APARCADO.search(html[:50_000]):
        res["error"] = "aparcada"; return res
    if nombre and not coincide(nombre, html, final):
        res["error"] = "no_coincide"; return res
    puntos = 0
    if final.startswith("http://"):
        puntos += 30; res["motivos"].append("sin HTTPS")
    if 'name="viewport"' not in html.lower() and "name=viewport" not in html.lower():
        puntos += 30; res["motivos"].append("no adaptada a móvil")
    años = [int(a) for a in re.findall(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20[0-2]\d)", html, re.I)]
    if años and max(años) <= 2021:
        puntos += 20; res["motivos"].append(f"copyright {max(años)}")
    if segs > 4:
        puntos += 10; res["motivos"].append(f"lenta ({segs:.0f}s)")
    if "tel:" not in html.lower():
        puntos += 10; res["motivos"].append("sin botón de llamada")
    if re.search(r"(wix\.com|squarespace|godaddy website builder|weebly)", html, re.I):
        res["motivos"].append("constructor DIY")
    res["anticuada"] = min(puntos, 100)
    emails = {e.lower().rstrip(".") for e in EMAIL.findall(html) if not EXCLUIR_EMAIL.search(e)}
    # preferir emails del propio dominio o genéricos de contacto
    dominio = urllib.parse.urlparse(final).netloc.replace("www.", "")
    res["emails"] = sorted(emails, key=lambda e: (dominio not in e, len(e)))[:3]
    res["espanol"] = bool(SPANISH_TEXT.search(html)) or 'lang="es' in html.lower()
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ciudad", required=True)
    ap.add_argument("--estado", default="")
    ap.add_argument("--limite", type=int, default=300)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--candidatos", help="CSV de overture.py; si se da, no se usa Overpass")
    ap.add_argument("--analizar", type=int, default=0, help="webs a analizar (por defecto 3x límite)")
    ap.add_argument("--excluir", default="registro/exclusion.txt")
    a = ap.parse_args()
    try:
        excl = {l.strip().lower() for l in open(a.excluir) if l.strip()}
    except FileNotFoundError:
        excl = set()
    vistos, filas = set(), []
    if a.candidatos:
        for r in csv.DictReader(open(a.candidatos, encoding="utf-8")):
            if r["ciudad"] != a.ciudad or r["web"] in vistos: continue
            vistos.add(r["web"]); r["nombre_hispano"] = r["nombre_hispano"] == "1"; filas.append(r)
    for sector, filtros in ({} if a.candidatos else SECTORES).items():
        try:
            elems = overpass(a.ciudad, filtros)
        except Exception as e:
            print(f"[aviso] overpass {sector}: {e}", file=sys.stderr); continue
        for el in elems:
            t = el.get("tags", {})
            web = t.get("website") or t.get("contact:website")
            nombre = t.get("name")
            if not web or not nombre or web in vistos:
                continue
            vistos.add(web)
            filas.append({"sector": sector, "nombre": nombre, "web": web,
                          "telefono": t.get("phone") or t.get("contact:phone", ""),
                          "direccion": " ".join(x for x in [t.get("addr:housenumber",""), t.get("addr:street",""), t.get("addr:city", a.ciudad), t.get("addr:state", a.estado)] if x),
                          "email_osm": t.get("email") or t.get("contact:email", ""),
                          "nombre_hispano": es_hispano(nombre)})
        time.sleep(5)  # cortesía con Overpass
    print(f"{len(filas)} negocios con web en {a.ciudad}", file=sys.stderr)
    # priorizar nombres hispanos
    # muestra distinta cada semana: barajar con la fecha y saltar webs ya prospectadas
    import random, glob as _g
    ya = {r.get("web") for fp in _g.glob("prospectos/*.csv") for r in csv.DictReader(open(fp, encoding="utf-8"))}
    filas = [f for f in filas if f["web"] not in ya]
    random.Random(datetime.date.today().isoformat()).shuffle(filas)
    filas.sort(key=lambda f: not f["nombre_hispano"])
    filas = filas[: a.analizar or a.limite * 3]
    with cf.ThreadPoolExecutor(24) as ex:
        for f, r in zip(filas, ex.map(lambda f: analizar(f["web"], f["nombre"]), filas)):
            f.update(r)
    salida = []
    for f in filas:
        emails = [e for e in ([f["email_osm"]] if f["email_osm"] else []) + f["emails"] if e and e.lower() not in excl]
        emails = [e for e in emails if not EMAIL_MALO.search(e)]
        if f["error"] or not emails or f["anticuada"] < 40 or not apto(f):
            continue
        if not (f["nombre_hispano"] or f["espanol"]):
            continue
        salida.append({"fecha": datetime.date.today().isoformat(), "ciudad": a.ciudad, "sector": f["sector"],
                       "nombre": f["nombre"], "web": f["url_final"], "email": emails[0], "telefono": f["telefono"],
                       "direccion": f["direccion"], "anticuada": f["anticuada"], "motivos": "; ".join(f["motivos"]),
                       "hispano_por": "nombre" if f["nombre_hispano"] else "texto", "estado": "nuevo"})
    ok = [f for f in filas if not f["error"]]
    print(f"embudo: analizadas {len(filas)}, sin error {len(ok)}, hispanas {sum(1 for f in ok if f['nombre_hispano'] or f['espanol'])}, "
          f"con email {sum(1 for f in ok if f['emails'] or f['email_osm'])}, anticuadas>=40 {sum(1 for f in ok if f['anticuada']>=40)}", file=sys.stderr)
    salida.sort(key=lambda s: -s["anticuada"])
    salida = salida[: a.limite]
    os.makedirs(os.path.dirname(a.salida) or ".", exist_ok=True)
    with open(a.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(salida[0].keys()) if salida else ["fecha"])
        w.writeheader(); w.writerows(salida)
    print(f"{len(salida)} prospectos cualificados -> {a.salida}", file=sys.stderr)

if __name__ == "__main__":
    main()
