#!/usr/bin/env python3
"""Crea una demo por prospecto (demos/<slug>/index.html) a partir de los CSV de prospectos.
Textos por sector en español e inglés; sin LLM (coste cero). Marca las filas como 'demo'.
Uso: python3 scripts/generar_demos.py prospectos/*.csv
"""
import csv, json, re, sys, unicodedata, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "webs"))
from generar import generar

PLANTILLAS = {
 "construccion": dict(lema_es="Construcción y reparaciones con garantía", lema_en="Construction and repairs you can trust",
   intro_es="Trabajo profesional, presupuesto gratis y atención en español.", intro_en="Professional work, free estimates, and we speak Spanish.",
   servicios=[("Reparaciones","Repairs"),("Remodelaciones","Remodeling"),("Presupuesto gratis","Free estimates")]),
 "jardineria": dict(lema_es="Jardines bonitos todo el año", lema_en="Beautiful yards all year round",
   intro_es="Mantenimiento, diseño y limpieza de jardines. Presupuesto gratis.", intro_en="Lawn care, landscaping and cleanups. Free estimates.",
   servicios=[("Corte de césped","Lawn mowing"),("Diseño de jardines","Landscaping"),("Limpieza de temporada","Seasonal cleanup")]),
 "limpieza": dict(lema_es="Limpieza profesional en la que puedes confiar", lema_en="Professional cleaning you can trust",
   intro_es="Casas, oficinas y lavandería con atención en español.", intro_en="Homes, offices and laundry service, in English and Spanish.",
   servicios=[("Limpieza de casas","House cleaning"),("Oficinas","Offices"),("Lavandería","Laundry")]),
 "taller": dict(lema_es="Tu carro en buenas manos", lema_en="Your car in good hands",
   intro_es="Mecánica general, frenos, llantas y diagnóstico. Se habla español.", intro_en="General repair, brakes, tires and diagnostics.",
   servicios=[("Mecánica general","General repair"),("Frenos","Brakes"),("Llantas","Tires")]),
 "belleza": dict(lema_es="Luce increíble, siéntete mejor", lema_en="Look amazing, feel better",
   intro_es="Cortes, color, uñas y más. Reserva por WhatsApp.", intro_en="Cuts, color, nails and more. Book on WhatsApp.",
   servicios=[("Cortes y peinados","Cuts and styling"),("Color","Color"),("Uñas","Nails")]),
 "restaurante": dict(lema_es="Sabor casero, como en casa", lema_en="Homemade flavor",
   intro_es="Comida preparada con cariño. Pide por teléfono o WhatsApp.", intro_en="Food made with love. Order by phone or WhatsApp.",
   servicios=[("Menú del día","Daily specials"),("Para llevar","Takeout"),("Eventos","Catering")]),
}

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50]

def main(rutas):
    base = pathlib.Path("demos")
    n = 0
    for ruta in rutas:
        filas = list(csv.DictReader(open(ruta, encoding="utf-8")))
        if not filas or "nombre" not in filas[0]:
            continue
        for f in filas:
            if f.get("estado") not in ("nuevo", "demo"):
                continue
            p = PLANTILLAS.get(f["sector"], PLANTILLAS["construccion"])
            s = slug(f["nombre"] + "-" + f["ciudad"])
            perfil = {"nombre": f["nombre"], "sector": f["sector"], "ciudad": f["ciudad"],
                      "telefono": f.get("telefono", ""), "direccion": f.get("direccion") or f["ciudad"],
                      "zona": f["ciudad"] + " y alrededores", **{k: v for k, v in p.items() if k != "servicios"},
                      "servicios": [{"es": a, "en": b} for a, b in p["servicios"]]}
            out = base / s
            out.mkdir(parents=True, exist_ok=True)
            (out / "index.html").write_text(generar(perfil, demo=True), encoding="utf-8")
            f["demo"] = f"https://demos.webcita.com/{s}/"
            f["estado"] = "demo"
            n += 1
        campos = list(filas[0].keys()) + (["demo"] if "demo" not in filas[0] else [])
        with open(ruta, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=campos); w.writeheader(); w.writerows(filas)
    print(f"{n} demos generadas")

if __name__ == "__main__":
    main(sys.argv[1:])
