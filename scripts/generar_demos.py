#!/usr/bin/env python3
"""Crea una demo por prospecto (demos/<slug>/index.html) a partir de los CSV de prospectos.

1. Filtra: los prospectos que no encajan (scripts/revisar.py) pasan a estado 'descartado', sin demo,
   y se borra la demo que tuvieran. También se descartan duplicados (misma web o mismo email).
2. A los demás les genera la demo con textos, servicios y fotos de su tipo de negocio (webs/tipos.py)
   y los marca como 'demo'.
Sin LLM (coste cero).
Uso: python3 scripts/generar_demos.py prospectos/*.csv
"""
import csv, re, shutil, sys, unicodedata, pathlib
RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "webs")); sys.path.insert(0, str(RAIZ / "scripts"))
from generar import generar
from tipos import tipo_de
from revisar import motivo_descarte

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50]

def perfil_de(f):
    """Perfil para generar.py a partir de una fila de prospecto."""
    return {"nombre": f["nombre"], "sector": f["sector"], "web": f.get("web", ""),
            "tipo": tipo_de(f["nombre"], f["sector"], f.get("web", "")), "ciudad": f["ciudad"],
            "telefono": f.get("telefono", ""), "direccion": f.get("direccion") or f["ciudad"],
            "zona": f["ciudad"] + " y alrededores"}

def main(rutas):
    base = RAIZ / "demos"
    n = d = 0
    vistos = set()
    for ruta in rutas:
        filas = list(csv.DictReader(open(ruta, encoding="utf-8")))
        if not filas or "nombre" not in filas[0]:
            continue
        for f in filas:
            if f.get("estado") not in ("nuevo", "demo"):
                continue
            s = slug(f["nombre"] + "-" + f["ciudad"])
            web = re.sub(r"^https?://(www\.)?", "", f.get("web", "").lower()).rstrip("/")
            claves = {k for k in (web, (f.get("email") or "").lower()) if k}
            motivo = motivo_descarte(f) or ("duplicado" if claves & vistos else "")
            vistos |= claves
            if motivo:
                f["estado"], f["demo"] = "descartado", ""
                f["motivos"] = (f.get("motivos", "") + "; descartado: " + motivo).strip("; ")
                if (base / s).is_dir(): shutil.rmtree(base / s)
                d += 1
                continue
            out = base / s
            out.mkdir(parents=True, exist_ok=True)
            (out / "index.html").write_text(generar(perfil_de(f), demo=True), encoding="utf-8")
            f["demo"] = f"https://demos.webcita.com/{s}/"
            f["estado"] = "demo"
            n += 1
        campos = list(filas[0].keys()) + (["demo"] if "demo" not in filas[0] else [])
        with open(ruta, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=campos); w.writeheader(); w.writerows(filas)
    print(f"{n} demos generadas, {d} prospectos descartados")

if __name__ == "__main__":
    main(sys.argv[1:])
