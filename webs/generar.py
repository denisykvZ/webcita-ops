#!/usr/bin/env python3
"""Genera una web bilingüe (ES/EN) de una sola página a partir de un JSON de negocio.

Uso: python3 generar.py perfil.json carpeta_salida [--demo]
--demo añade aviso de borrador y noindex (para enviar al prospecto antes de que pague).
"""
import html, json, sys, pathlib, re

PALETAS = {
    "construccion": ("#b45309", "#fff7ed"), "jardineria": ("#15803d", "#f0fdf4"),
    "limpieza": ("#0369a1", "#f0f9ff"), "taller": ("#374151", "#f9fafb"),
    "belleza": ("#be185d", "#fdf2f8"), "restaurante": ("#b91c1c", "#fef2f2"),
    "otro": ("#4338ca", "#eef2ff"),
}

def e(x):
    return html.escape(str(x or ""))

def tel_limpio(t):
    return re.sub(r"[^\d+]", "", t or "")

def bloque(es, en, tag="p", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c}><span lang="es">{e(es)}</span><span lang="en">{e(en)}</span></{tag}>'

def generar(p, demo=False):
    color, fondo = PALETAS.get(p.get("sector", "otro"), PALETAS["otro"])
    tel = tel_limpio(p.get("telefono"))
    wa = tel_limpio(p.get("whatsapp") or p.get("telefono")).lstrip("+")
    servicios = "".join(
        f'<li><strong>{bloque(s["es"], s["en"], "span")}</strong>'
        f'{bloque(s.get("desc_es",""), s.get("desc_en",""), "small") if s.get("desc_es") else ""}</li>'
        for s in p.get("servicios", []))
    horario = "".join(f"<li>{e(h)}</li>" for h in p.get("horario", []))
    aviso = ""
    if demo:
        aviso = ('<div class="aviso">' + bloque(
            "Borrador preparado por Webcita para " + p["nombre"] + ". Aún no está publicado.",
            "Draft prepared by Webcita for " + p["nombre"] + ". Not published yet.", "span") + "</div>")
    robots = '<meta name="robots" content="noindex,nofollow">' if demo else ""
    mapa = f'https://www.google.com/maps/search/?api=1&query={e(p.get("direccion",""))}'
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(p['nombre'])} | {e(p.get('ciudad',''))}</title>
<meta name="description" content="{e(p.get('lema_es',''))}">{robots}
<style>
:root{{--c:{color};--f:{fondo}}}
*{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1f2937;line-height:1.55}}
body.en [lang=es],body:not(.en) [lang=en]{{display:none}}
.aviso{{background:#fef3c7;padding:.5rem 1rem;text-align:center;font-size:.9rem}}
header{{display:flex;justify-content:space-between;align-items:center;padding:1rem 1.25rem;max-width:960px;margin:auto}}
header b{{font-size:1.15rem}}button.idioma{{border:1px solid #d1d5db;background:#fff;border-radius:6px;padding:.3rem .7rem;cursor:pointer}}
.hero{{background:var(--f);padding:3rem 1.25rem;text-align:center}}
.hero h1{{margin:.2rem 0 1rem;font-size:clamp(1.8rem,5vw,2.6rem);color:var(--c)}}
.acciones a{{display:inline-block;margin:.3rem;padding:.8rem 1.3rem;border-radius:8px;text-decoration:none;font-weight:600}}
.llamar{{background:var(--c);color:#fff}}.wa{{background:#16a34a;color:#fff}}
section{{max-width:960px;margin:auto;padding:2rem 1.25rem}}
ul.serv{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}}
ul.serv li{{border:1px solid #e5e7eb;border-radius:10px;padding:1rem}}ul.serv small{{display:block;color:#6b7280}}
footer{{text-align:center;color:#6b7280;font-size:.85rem;padding:2rem 1rem;border-top:1px solid #e5e7eb}}
.fijo{{position:fixed;bottom:1rem;right:1rem;background:#16a34a;color:#fff;border-radius:50px;padding:.8rem 1.1rem;text-decoration:none;font-weight:600;box-shadow:0 4px 12px #0003}}
</style></head>
<body>{aviso}
<header><b>{e(p['nombre'])}</b><button class="idioma" onclick="document.body.classList.toggle('en')">ES / EN</button></header>
<div class="hero">{bloque(p.get('ciudad',''), p.get('ciudad',''), 'p')}
<h1>{bloque(p.get('lema_es',''), p.get('lema_en',''), 'span')}</h1>
{bloque(p.get('intro_es',''), p.get('intro_en',''))}
<div class="acciones"><a class="llamar" href="tel:{tel}">{bloque('Llamar ahora','Call now','span')}</a>
<a class="wa" href="https://wa.me/{wa}">WhatsApp</a></div></div>
<section>{bloque('Servicios','Services','h2')}<ul class="serv">{servicios}</ul></section>
<section>{bloque('Dónde estamos','Where we are','h2')}<p><a href="{mapa}">{e(p.get('direccion',''))}</a></p>
{bloque('Zona de servicio: ' + p.get('zona',''), 'Service area: ' + p.get('zona',''))}
{('<h3>' + bloque('Horario','Hours','span') + '</h3><ul>' + horario + '</ul>') if horario else ''}</section>
<footer>© {e(p['nombre'])} · <a href="tel:{tel}">{e(p.get('telefono',''))}</a></footer>
<a class="fijo" href="https://wa.me/{wa}">WhatsApp</a>
</body></html>"""

if __name__ == "__main__":
    perfil = json.load(open(sys.argv[1], encoding="utf-8"))
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(generar(perfil, "--demo" in sys.argv), encoding="utf-8")
    print(out / "index.html")
