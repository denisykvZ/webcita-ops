#!/usr/bin/env python3
"""Genera una web bilingüe (ES/EN) de una sola página a partir de un JSON de negocio.

Uso: python3 generar.py perfil.json carpeta_salida [--demo]
--demo añade la barra de vista previa de Webcita y noindex (para enviar al prospecto antes de que pague).
Sin imágenes externas: ilustraciones SVG y degradados, para que cargue rápido y no dependa de nadie.
"""
import html, json, sys, pathlib, re, urllib.parse

# color principal, color oscuro, color claro, acento
PALETAS = {
    "construccion": ("#c2410c", "#431407", "#fff7ed", "#fbbf24"),
    "jardineria":   ("#15803d", "#052e16", "#f0fdf4", "#a3e635"),
    "limpieza":     ("#0284c7", "#082f49", "#f0f9ff", "#5eead4"),
    "taller":       ("#dc2626", "#111827", "#f8fafc", "#facc15"),
    "belleza":      ("#db2777", "#3b0764", "#fdf2f8", "#f9a8d4"),
    "restaurante":  ("#c2410c", "#3b0a0a", "#fffbeb", "#facc15"),
    "otro":         ("#4f46e5", "#1e1b4b", "#eef2ff", "#fbbf24"),
}

# Textos de apoyo por sector (genéricos y verdaderos para cualquier negocio del sector)
EXTRA = {
    "construccion": dict(
        desc=[("Visitamos, medimos y le damos un precio claro.", "We visit, measure and give you a clear price."),
              ("Cocinas, baños, pisos, pintura y más.", "Kitchens, baths, floors, paint and more."),
              ("Sin compromiso y en su idioma.", "No obligation, in your language.")],
        razones=[("Trato directo", "Deal directly", "Habla con quien hace el trabajo.", "Talk to the people who do the work."),
                 ("Precio claro", "Clear pricing", "Presupuesto por escrito antes de empezar.", "Written estimate before we start."),
                 ("Trabajo limpio", "Clean work", "Dejamos todo recogido al terminar.", "We clean up when we're done.")]),
    "jardineria": dict(
        desc=[("Semanal, quincenal o cuando lo necesite.", "Weekly, biweekly or when you need it."),
              ("Plantas, piedra, riego y bordes.", "Plants, stone, irrigation and edging."),
              ("Hojas, ramas y limpieza a fondo.", "Leaves, branches and deep cleanup.")],
        razones=[("Puntuales", "On time", "Llegamos el día acordado.", "We show up when we say."),
                 ("Precio claro", "Clear pricing", "Presupuesto gratis y sin sorpresas.", "Free estimate, no surprises."),
                 ("Bilingües", "Bilingual", "Atención en español e inglés.", "Service in Spanish and English.")]),
    "limpieza": dict(
        desc=[("Limpieza regular o a fondo.", "Regular or deep cleaning."),
              ("Oficinas y locales comerciales.", "Offices and commercial spaces."),
              ("Lavado, secado y doblado.", "Wash, dry and fold.")],
        razones=[("De confianza", "Trustworthy", "El mismo equipo cada visita.", "The same team every visit."),
                 ("Flexibles", "Flexible", "Horarios que se adaptan a usted.", "Schedules that fit you."),
                 ("Bilingües", "Bilingual", "Atención en español e inglés.", "Service in Spanish and English.")]),
    "taller": dict(
        desc=[("Afinaciones, aceite y mantenimiento.", "Tune-ups, oil and maintenance."),
              ("Balatas, discos y revisión completa.", "Pads, rotors and full inspection."),
              ("Venta, montaje y balanceo.", "Sales, mounting and balancing.")],
        razones=[("Diagnóstico honesto", "Honest diagnosis", "Le explicamos qué necesita y qué no.", "We tell you what you need, and what you don't."),
                 ("Precio claro", "Clear pricing", "Presupuesto antes de reparar.", "Estimate before any repair."),
                 ("Se habla español", "We speak Spanish", "Atención en su idioma.", "Service in your language.")]),
    "belleza": dict(
        desc=[("Cortes para dama, caballero y niños.", "Cuts for women, men and kids."),
              ("Tintes, mechas y tratamientos.", "Color, highlights and treatments."),
              ("Manicure, pedicure y gel.", "Manicure, pedicure and gel.")],
        razones=[("Cita fácil", "Easy booking", "Reserve por WhatsApp en un minuto.", "Book on WhatsApp in a minute."),
                 ("Ambiente familiar", "Friendly place", "Le atendemos como en casa.", "We treat you like family."),
                 ("Bilingües", "Bilingual", "Atención en español e inglés.", "Service in Spanish and English.")]),
    "restaurante": dict(
        desc=[("Platillos caseros que cambian cada día.", "Homemade dishes that change daily."),
              ("Pida por teléfono y pase a recoger.", "Call ahead and pick up."),
              ("Comida para fiestas y reuniones.", "Food for parties and gatherings.")],
        razones=[("Hecho en casa", "Made from scratch", "Recetas de toda la vida.", "Family recipes."),
                 ("Pedidos rápidos", "Quick orders", "Llame o escriba por WhatsApp.", "Call or text on WhatsApp."),
                 ("Para toda la familia", "For the whole family", "Porciones generosas y buen precio.", "Generous portions, fair prices.")]),
}
EXTRA["otro"] = EXTRA["construccion"]

ICONOS = {  # trazos SVG 24x24 sencillos
    "tel": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
    "wa": '<path d="M3 21l1.6-4.8A8.5 8.5 0 1 1 8 19.6z"/><path d="M9 10c.5 1.5 2 3 3.5 3.5l1-1 2 1-.5 1.5c-3 .5-7-3.5-6.5-6.5L10 8l1 2z"/>',
    "pin": '<path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    "ok": '<circle cx="12" cy="12" r="10"/><path d="M7.5 12.5l3 3 6-6"/>',
    "estrella": '<path d="M12 2l3 6.5 7 .8-5.2 4.8 1.4 7L12 17.8 5.8 21l1.4-7L2 9.3l7-.8z"/>',
    "reloj": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
}

def icono(n, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONOS[n]}</svg>'

# Ilustración del hero por sector (formas simples, sin texto)
def ilustracion(sector, c, oscuro, acento):
    base = f'<circle cx="200" cy="200" r="170" fill="{acento}" opacity=".25"/><circle cx="300" cy="90" r="40" fill="{acento}" opacity=".5"/>'
    f = {
        "restaurante": f'<ellipse cx="200" cy="250" rx="130" ry="30" fill="{oscuro}" opacity=".15"/><path d="M80 210a120 70 0 0 0 240 0z" fill="#fff" stroke="{oscuro}" stroke-width="6"/><path d="M120 205c20-40 60-55 80-55s60 15 80 55" fill="{acento}"/><circle cx="160" cy="185" r="12" fill="{c}"/><circle cx="210" cy="172" r="10" fill="#16a34a"/><circle cx="245" cy="190" r="12" fill="{c}"/><path d="M150 130c0-20 15-20 15-40M200 125c0-20 15-20 15-40M250 130c0-20 15-20 15-40" stroke="{oscuro}" stroke-width="5" fill="none" opacity=".4" stroke-linecap="round"/>',
        "belleza": f'<rect x="150" y="80" width="100" height="200" rx="50" fill="#fff" stroke="{oscuro}" stroke-width="6"/><circle cx="200" cy="150" r="35" fill="{acento}"/><path d="M110 300l60-90M290 300l-60-90" stroke="{c}" stroke-width="10" stroke-linecap="round"/><circle cx="105" cy="308" r="16" fill="none" stroke="{c}" stroke-width="8"/><circle cx="295" cy="308" r="16" fill="none" stroke="{c}" stroke-width="8"/>',
        "taller": f'<rect x="70" y="170" width="260" height="80" rx="25" fill="{c}"/><path d="M110 170l30-50h120l30 50z" fill="#fff" stroke="{oscuro}" stroke-width="6"/><circle cx="130" cy="255" r="30" fill="{oscuro}"/><circle cx="270" cy="255" r="30" fill="{oscuro}"/><circle cx="130" cy="255" r="12" fill="#fff"/><circle cx="270" cy="255" r="12" fill="#fff"/>',
        "jardineria": f'<rect x="60" y="250" width="280" height="40" rx="20" fill="{c}"/><path d="M200 250V120" stroke="{oscuro}" stroke-width="8"/><circle cx="200" cy="120" r="60" fill="{c}"/><circle cx="150" cy="160" r="40" fill="{acento}"/><circle cx="250" cy="160" r="40" fill="{acento}"/>',
        "limpieza": f'<rect x="150" y="140" width="100" height="140" rx="20" fill="#fff" stroke="{oscuro}" stroke-width="6"/><rect x="175" y="100" width="50" height="45" rx="8" fill="{c}"/><path d="M225 115h40" stroke="{c}" stroke-width="10" stroke-linecap="round"/><circle cx="110" cy="120" r="18" fill="none" stroke="{c}" stroke-width="6"/><circle cx="300" cy="200" r="12" fill="none" stroke="{c}" stroke-width="6"/><circle cx="90" cy="230" r="10" fill="none" stroke="{c}" stroke-width="5"/>',
    }.get(sector, f'<path d="M80 290V170l120-90 120 90v120z" fill="#fff" stroke="{oscuro}" stroke-width="6"/><rect x="175" y="210" width="50" height="80" fill="{c}"/><rect x="110" y="190" width="40" height="40" fill="{acento}"/><rect x="250" y="190" width="40" height="40" fill="{acento}"/>')
    return f'<svg class="ilus" viewBox="0 0 400 400" aria-hidden="true">{base}{f}</svg>'

def e(x):
    return html.escape(str(x or ""))

def tel_limpio(t):
    return re.sub(r"[^\d+]", "", t or "")

def tel_bonito(t):
    d = re.sub(r"\D", "", t or "")
    if len(d) == 11 and d.startswith("1"): d = d[1:]
    return f"({d[:3]}) {d[3:6]}-{d[6:]}" if len(d) == 10 else (t or "")

def dir_bonita(x):
    x = re.sub(r"\s*US-([A-Z]{2})\b", r", \1", x or "")
    return re.sub(r"\s+,", ",", x).strip()

def b(es, en, tag="span", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<{tag}{c}><span lang="es">{e(es)}</span><span lang="en">{e(en)}</span></{tag}>'

def generar(p, demo=False):
    sector = p.get("sector", "otro")
    c, oscuro, claro, acento = PALETAS.get(sector, PALETAS["otro"])
    extra = EXTRA.get(sector, EXTRA["otro"])
    nombre = p["nombre"]
    tel = tel_limpio(p.get("telefono"))
    wa = tel_limpio(p.get("whatsapp") or p.get("telefono")).lstrip("+")
    ciudad = p.get("ciudad", "")
    direccion = dir_bonita(p.get("direccion") or ciudad)
    q = urllib.parse.quote(direccion)

    servicios = ""
    for i, s in enumerate(p.get("servicios", [])):
        de, dn = (s.get("desc_es"), s.get("desc_en")) if s.get("desc_es") else extra["desc"][i % len(extra["desc"])]
        servicios += (f'<div class="card"><div class="num">{i+1:02d}</div>{b(s["es"], s["en"], "h3")}'
                      f'{b(de, dn, "p")}</div>')
    razones = "".join(f'<div class="razon">{icono("ok")}<div>{b(a, bb, "h3")}{b(d, dn, "p")}</div></div>'
                      for a, bb, d, dn in extra["razones"])
    horario = "".join(f"<li>{e(h)}</li>" for h in p.get("horario", []))

    barra = robots = ""
    if demo:
        robots = '<meta name="robots" content="noindex,nofollow">'
        asunto = urllib.parse.quote(f"Quiero publicar la web de {nombre}")
        barra = (f'<div class="demo">{b("Vista previa de su nueva web, preparada por Webcita para " + nombre + ".", "Preview of your new website, prepared by Webcita for " + nombre + ".")}'
                 f' <a href="mailto:hola@webcita.com?subject={asunto}">{b("Publicarla por $39/mes →", "Publish it for $39/mo →")}</a></div>')

    tel_txt = e(tel_bonito(p.get("telefono", "")))
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(nombre)} | {e(ciudad)}</title>
<meta name="description" content="{e(p.get('lema_es',''))} · {e(ciudad)}">{robots}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
:root{{--c:{c};--o:{oscuro};--l:{claro};--a:{acento}}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;font-family:'Plus Jakarta Sans',system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1f2937;line-height:1.6;background:#fff}}
body.en [lang=es],body:not(.en) [lang=en]{{display:none}}
a{{color:inherit}}.w{{max-width:1080px;margin:auto;padding:0 1.25rem}}
.demo{{background:#111827;color:#f9fafb;font-size:.88rem;text-align:center;padding:.55rem 1rem}}
.demo a{{color:var(--a);font-weight:700;text-decoration:none;white-space:nowrap}}
header{{position:sticky;top:0;z-index:5;background:#ffffffe6;backdrop-filter:blur(8px);border-bottom:1px solid #0000000d}}
header .w{{display:flex;align-items:center;justify-content:space-between;height:64px;gap:1rem}}
.marca{{font-weight:800;font-size:1.15rem;color:var(--o);letter-spacing:-.01em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
nav{{display:flex;align-items:center;gap:.6rem}}
.idioma{{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:.35rem .8rem;cursor:pointer;font:inherit;font-size:.85rem;font-weight:600}}
.btn{{display:inline-flex;align-items:center;gap:.5rem;padding:.85rem 1.4rem;border-radius:12px;text-decoration:none;font-weight:700;border:0;transition:transform .15s}}
.btn:hover{{transform:translateY(-2px)}}.btn .ic{{width:20px;height:20px}}
.p{{background:var(--c);color:#fff;box-shadow:0 8px 20px -8px var(--c)}}.wa{{background:#16a34a;color:#fff}}.s{{background:#fff;color:var(--o);border:1px solid #e5e7eb}}
nav .btn{{padding:.5rem .9rem;font-size:.9rem}}
.hero{{background:radial-gradient(circle at 85% 20%,var(--l),transparent 55%),linear-gradient(180deg,var(--l),#fff);overflow:hidden}}
.hero .w{{display:grid;grid-template-columns:1.15fr .85fr;align-items:center;gap:2rem;padding-top:3.5rem;padding-bottom:3.5rem}}
.chip{{display:inline-flex;align-items:center;gap:.4rem;background:#fff;border:1px solid #e5e7eb;border-radius:999px;padding:.3rem .8rem;font-size:.85rem;font-weight:600;color:var(--o)}}
.chip .ic{{width:16px;height:16px;color:var(--c)}}
h1{{font-size:clamp(2.1rem,5.2vw,3.6rem);line-height:1.08;margin:1rem 0;color:var(--o);letter-spacing:-.03em}}
.lead{{font-size:1.15rem;color:#4b5563;max-width:34rem}}
.acc{{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:1.6rem}}
.ilus{{width:100%;max-width:400px;margin:auto;display:block}}
.franja{{background:var(--o);color:#fff}}.franja .w{{display:flex;flex-wrap:wrap;justify-content:space-around;gap:1rem;padding-top:1.1rem;padding-bottom:1.1rem;font-weight:600}}
.franja .w>span{{display:flex;align-items:center;gap:.5rem}}.franja .ic{{width:20px;height:20px;color:var(--a)}}
section{{padding:4.5rem 0}}
.tit{{text-align:center;max-width:40rem;margin:0 auto 2.5rem}}
.tit small{{color:var(--c);font-weight:800;text-transform:uppercase;letter-spacing:.12em;font-size:.78rem}}
h2{{font-size:clamp(1.7rem,3.5vw,2.4rem);margin:.3rem 0;color:var(--o);letter-spacing:-.02em;line-height:1.2}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:1.25rem}}
.card{{background:#fff;border:1px solid #eef0f3;border-radius:18px;padding:1.6rem;box-shadow:0 10px 30px -18px #0f172a40}}
.card h3{{margin:.6rem 0 .3rem;color:var(--o);font-size:1.2rem}}.card p{{margin:0;color:#6b7280}}
.num{{font-weight:800;color:var(--c);background:var(--l);display:inline-block;border-radius:10px;padding:.25rem .6rem;font-size:.9rem}}
.gris{{background:#f8fafc}}
.razones{{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:1.5rem}}
.razon{{display:flex;gap:.9rem}}.razon .ic{{flex:none;width:30px;height:30px;color:var(--c)}}
.razon h3{{margin:0;color:var(--o);font-size:1.1rem}}.razon p{{margin:.2rem 0 0;color:#6b7280}}
.donde{{display:grid;grid-template-columns:1fr 1.2fr;gap:2rem;align-items:center}}
.mapa{{width:100%;height:320px;border:0;border-radius:18px;background:var(--l)}}
.dato{{display:flex;gap:.7rem;align-items:flex-start;margin:.9rem 0}}.dato .ic{{flex:none;width:22px;height:22px;color:var(--c);margin-top:.2rem}}
.cierre{{background:linear-gradient(135deg,var(--c),var(--o));color:#fff;text-align:center;border-radius:28px;padding:3.5rem 1.5rem}}
.cierre h2{{color:#fff}}.cierre p{{opacity:.9}}.cierre .acc{{justify-content:center}}
footer{{color:#6b7280;font-size:.88rem;padding:2rem 0 6rem;text-align:center}}
.movil{{display:none}}
@media(max-width:760px){{
 .hero .w{{grid-template-columns:1fr;padding-top:2rem;text-align:left}}.ilus{{max-width:240px}}
 nav .btn{{display:none}}.donde{{grid-template-columns:1fr}}
 .movil{{display:grid;grid-template-columns:1fr 1fr;gap:.5rem;position:fixed;left:.6rem;right:.6rem;bottom:.6rem;z-index:9}}
 .movil .btn{{justify-content:center;box-shadow:0 10px 25px -8px #0006}}
}}
</style></head>
<body>{barra}
<header><div class="w"><div class="marca">{e(nombre)}</div>
<nav><button class="idioma" onclick="document.body.classList.toggle('en')">ES · EN</button>
<a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar','Call')}</a></nav></div></header>
<div class="hero"><div class="w"><div>
<span class="chip">{icono('pin')}{e(ciudad)}</span>
{b(p.get('lema_es',''), p.get('lema_en',''), 'h1')}
{b(p.get('intro_es',''), p.get('intro_en',''), 'p', 'lead')}
<div class="acc"><a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar ahora','Call now')}</a>
<a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div></div>
{ilustracion(sector, c, oscuro, acento)}</div></div>
<div class="franja"><div class="w">
<span>{icono('ok')}{b('Se habla español','We speak Spanish')}</span>
<span>{icono('tel')}{b('Respuesta rápida','Quick response')}</span>
<span>{icono('pin')}{b('Servimos ' + p.get('zona', ciudad), 'Serving ' + p.get('zona', ciudad).replace(' y alrededores', ' and nearby'))}</span></div></div>
<section><div class="w"><div class="tit"><small>{b('Servicios','Services')}</small>{b('Lo que hacemos por usted','What we do for you','h2')}</div>
<div class="cards">{servicios}</div></div></section>
<section class="gris"><div class="w"><div class="tit"><small>{b('Por qué elegirnos','Why choose us')}</small>{b('Clientes que vuelven','Customers who come back','h2')}</div>
<div class="razones">{razones}</div></div></section>
<section><div class="w donde"><div><small style="color:var(--c);font-weight:800;text-transform:uppercase;letter-spacing:.12em;font-size:.78rem">{b('Visítenos','Visit us')}</small>
{b('Dónde estamos','Where to find us','h2')}
<div class="dato">{icono('pin')}<a href="https://www.google.com/maps/search/?api=1&query={q}">{e(direccion)}</a></div>
<div class="dato">{icono('tel')}<a href="tel:{tel}">{tel_txt}</a></div>
{('<div class="dato">' + icono('reloj') + '<ul style="margin:0;padding-left:1rem">' + horario + '</ul></div>') if horario else ''}
</div><iframe class="mapa" loading="lazy" title="Mapa" src="https://maps.google.com/maps?q={q}&output=embed"></iframe></div></section>
<section style="padding-top:0"><div class="w"><div class="cierre">
{b('¿Hablamos hoy?','Shall we talk today?','h2')}
{b('Llámenos o escríbanos por WhatsApp y le atendemos enseguida.','Call or text us on WhatsApp and we will help you right away.','p')}
<div class="acc"><a class="btn s" href="tel:{tel}">{icono('tel')}{tel_txt or b('Llamar','Call')}</a><a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div>
</div></div></section>
<footer><div class="w">© {e(nombre)} · {e(ciudad)}</div></footer>
<div class="movil"><a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar','Call')}</a><a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div>
</body></html>"""

if __name__ == "__main__":
    perfil = json.load(open(sys.argv[1], encoding="utf-8"))
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(generar(perfil, "--demo" in sys.argv), encoding="utf-8")
    print(out / "index.html")
