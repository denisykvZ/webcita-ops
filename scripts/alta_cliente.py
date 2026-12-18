#!/usr/bin/env python3
"""Da de alta un cliente que ha pagado: convierte su demo en web definitiva y la publica.

Uso (en el servidor):  python3 scripts/alta_cliente.py <slug-de-la-demo> [--dominio sudominio.com] [--cambios cambios.json]
- Regenera la web SIN aviso de borrador y con indexación, en clientes/<slug>/.
- La publica en Cloudflare Pages (proyecto c-<slug>) => https://c-<slug>.pages.dev
- Si se da --dominio, lo enlaza al proyecto (el cliente apunta su DNS con un CNAME que se le indica).
- Anota el alta en registro/clientes.csv.
Necesita CLOUDFLARE_API_TOKEN y CLOUDFLARE_ACCOUNT_ID en el entorno.
"""
import argparse, csv, datetime, glob, json, os, pathlib, subprocess, sys, urllib.request
sys.path.insert(0, "scripts"); sys.path.insert(0, "webs")
from generar import generar
from generar_demos import PLANTILLAS, slug as hacer_slug

API = "https://api.cloudflare.com/client/v4"

def cf(metodo, ruta, datos=None):
    req = urllib.request.Request(API + ruta, method=metodo, data=json.dumps(datos).encode() if datos else None,
                                 headers={"Authorization": "Bearer " + os.environ["CLOUDFLARE_API_TOKEN"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)

def buscar_prospecto(s):
    for ruta in glob.glob("prospectos/*.csv"):
        for f in csv.DictReader(open(ruta, encoding="utf-8")):
            if f.get("demo", "").rstrip("/").endswith("/" + s): return f
    sys.exit(f"No encuentro la demo {s}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("slug"); ap.add_argument("--dominio"); ap.add_argument("--cambios")
    a = ap.parse_args(); f = buscar_prospecto(a.slug)
    p = PLANTILLAS.get(f["sector"], PLANTILLAS["construccion"])
    perfil = {"nombre": f["nombre"], "sector": f["sector"], "ciudad": f["ciudad"], "telefono": f.get("telefono", ""),
              "direccion": f.get("direccion") or f["ciudad"], "zona": f["ciudad"] + " y alrededores",
              **{k: v for k, v in p.items() if k != "servicios"}, "servicios": [{"es": x, "en": y} for x, y in p["servicios"]]}
    if a.cambios: perfil.update(json.load(open(a.cambios, encoding="utf-8")))
    out = pathlib.Path("clientes") / a.slug; out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(generar(perfil, demo=False), encoding="utf-8")
    json.dump(perfil, open(out / "perfil.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    proyecto = ("c-" + a.slug)[:58]; cuenta = os.environ["CLOUDFLARE_ACCOUNT_ID"]
    r = cf("POST", f"/accounts/{cuenta}/pages/projects", {"name": proyecto, "production_branch": "main"})
    if not r.get("success") and "already" not in json.dumps(r.get("errors")): print("[aviso] crear proyecto:", r.get("errors"))
    subprocess.run(["npx", "-y", "wrangler@4", "pages", "deploy", str(out), "--project-name", proyecto, "--branch", "main",
                    "--commit-dirty=true"], check=True)
    if a.dominio:
        r = cf("POST", f"/accounts/{cuenta}/pages/projects/{proyecto}/domains", {"name": a.dominio})
        print("dominio:", "ok" if r.get("success") else r.get("errors"))
        print(f"Indica al cliente: CNAME de {a.dominio} (o www) -> {proyecto}.pages.dev")
    nuevo = not os.path.exists("registro/clientes.csv")
    with open("registro/clientes.csv", "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if nuevo: w.writerow(["fecha_alta", "slug", "nombre", "email", "web_pages", "dominio", "estado"])
        w.writerow([datetime.date.today().isoformat(), a.slug, f["nombre"], f["email"], f"https://{proyecto}.pages.dev", a.dominio or "", "activo"])
    print(f"Publicada: https://{proyecto}.pages.dev")

if __name__ == "__main__":
    main()
