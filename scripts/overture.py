#!/usr/bin/env python3
"""Extrae candidatos de Overture Maps Places (datos abiertos, gratis) por área metropolitana.
Salida CSV: ciudad, sector, nombre, web, telefono, direccion, email_osm, nombre_hispano
"""
import argparse, csv, re, sys, duckdb
sys.path.insert(0, "scripts")
from prospectar import es_hispano, CADENAS

METROS = {  # xmin, ymin, xmax, ymax
    "Houston": (-95.9, 29.4, -95.0, 30.2), "San Antonio": (-98.8, 29.2, -98.2, 29.7),
    "Dallas": (-97.1, 32.6, -96.5, 33.1), "Fort Worth": (-97.6, 32.55, -97.1, 33.0),
    "Austin": (-97.95, 30.1, -97.55, 30.5), "El Paso": (-106.6, 31.6, -106.2, 32.0),
    "Phoenix": (-112.4, 33.2, -111.6, 33.8), "Los Angeles": (-118.7, 33.7, -117.9, 34.3),
    "San Diego": (-117.3, 32.55, -116.9, 33.0), "Miami": (-80.5, 25.5, -80.1, 26.0),
    "Chicago": (-88.0, 41.6, -87.5, 42.1), "Denver": (-105.2, 39.55, -104.7, 39.95),
}
SECTOR = [
    ("construccion", r"roof|contractor|plumb|electric|paint|construction|remodel|hvac|concrete|fence|handyman|flooring|tile|masonry|drywall|window|garage_door"),
    ("jardineria", r"landscap|garden|lawn|tree_service|irrigation|pool"),
    ("limpieza", r"clean|janitor|laundr|maid|carpet|pressure_wash"),
    ("taller", r"auto|car_|tire|mechanic|body_shop|transmission|towing|smog"),
    ("belleza", r"hair|beauty|nail|barber|salon|spa|lash|brow"),
    ("restaurante", r"restaurant|bakery|taco|mexican|food_truck|cafe|butcher|meat|panader|catering"),
]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--release", required=True); ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    c = duckdb.connect(); c.sql("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2';")
    ruta = f"s3://overturemaps-us-west-2/release/{a.release}/theme=places/type=place/*"
    filas = []
    for ciudad, (x1, y1, x2, y2) in METROS.items():
        q = f"""SELECT names.primary, concat_ws(' ', taxonomy.primary, basic_category, array_to_string(taxonomy.hierarchy, ' ')), websites[1], phones[1], emails[1],
                       addresses[1].freeform, addresses[1].locality, addresses[1].region
                FROM read_parquet('{ruta}', hive_partitioning=1)
                WHERE bbox.xmin > {x1} AND bbox.xmax < {x2} AND bbox.ymin > {y1} AND bbox.ymax < {y2}
                  AND websites IS NOT NULL AND len(websites) > 0 AND (taxonomy.primary IS NOT NULL OR basic_category IS NOT NULL)
                  AND coalesce(operating_status, 'open') = 'open'
                  AND brand.wikidata IS NULL AND coalesce(addresses[1].country, 'US') = 'US'"""
        n = 0
        for nombre, cat, web, tel, mail, calle, loc, reg in c.sql(q).fetchall():
            if not nombre or not web: continue
            sector = next((s for s, rx in SECTOR if re.search(rx, cat)), None)
            if not sector: continue
            if CADENAS.search(nombre): continue
            hisp = es_hispano(nombre) or bool(re.search(r"mexican|latin|cuban|salvador|peruvian|colombian", cat))
            filas.append({"ciudad": ciudad, "sector": sector, "nombre": nombre, "web": web, "telefono": tel or "",
                          "direccion": " ".join(x for x in [calle, loc, reg] if x), "email_osm": mail or "",
                          "nombre_hispano": int(hisp)}); n += 1
        print(f"{ciudad}: {n} negocios del sector con web", file=sys.stderr)
    with open(a.salida, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(filas[0].keys())); w.writeheader(); w.writerows(filas)

if __name__ == "__main__":
    main()
