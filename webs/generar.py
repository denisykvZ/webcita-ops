#!/usr/bin/env python3
"""Genera una web bilingüe (ES/EN) de una sola página a partir de un perfil de negocio.

Uso: python3 generar.py perfil.json carpeta_salida [--demo]
--demo añade la barra de vista previa de Webcita y noindex (para enviar al prospecto antes de que pague).

El perfil necesita al menos: nombre, ciudad, telefono, y sector o tipo. Todo lo demás (textos, servicios,
fotos, colores) sale del tipo de negocio (webs/tipos.py) si el perfil no lo trae.
Las fotos se sirven desde `fotos` (por defecto /_f/, que publicar.sh rellena con webs/fotos/).
"""
import html, json, sys, pathlib, re, urllib.parse, zlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from tipos import TIPOS, tipo_de, PALETAS_ALT, ESTILOS

ICONOS = {  # trazos SVG 24x24 sencillos
    "tel": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
    "wa": '<path d="M3 21l1.6-4.8A8.5 8.5 0 1 1 8 19.6z"/><path d="M9 10c.5 1.5 2 3 3.5 3.5l1-1 2 1-.5 1.5c-3 .5-7-3.5-6.5-6.5L10 8l1 2z"/>',
    "pin": '<path d="M12 22s7-6.2 7-12a7 7 0 0 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.5"/>',
    "ok": '<circle cx="12" cy="12" r="10"/><path d="M7.5 12.5l3 3 6-6"/>',
    "estrella": '<path d="M12 2l3 6.5 7 .8-5.2 4.8 1.4 7L12 17.8 5.8 21l1.4-7L2 9.3l7-.8z"/>',
    "reloj": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "habla": '<path d="M21 12a8 8 0 0 1-11.6 7.1L3 21l1.9-6.4A8 8 0 1 1 21 12z"/>',
    "rayo": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "flecha": '<path d="M5 12h14M13 6l6 6-6 6"/>',
}

def icono(n, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONOS[n]}</svg>'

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
    if es == en:
        return f'<{tag}{c}>{e(es)}</{tag}>'
    return f'<{tag}{c}><span lang="es">{e(es)}</span><span lang="en">{e(en)}</span></{tag}>'

FUENTES = {
 "clasico": "family=Fraunces:opsz,wght@9..144,600;9..144,700&family=Inter:wght@400;500;600;700",
 "dividido": "family=Outfit:wght@500;600;700;800&family=DM+Sans:wght@400;500;600;700",
 "centrado": "family=Playfair+Display:wght@600;700;800&family=Lato:wght@400;700",
 "audaz": "family=Oswald:wght@500;600;700&family=Inter:wght@400;500;600;700",
}
CSS_ESTILO = {
 "clasico": "",
 # Portada partida: texto sobre fondo claro a la izquierda, foto redondeada a la derecha
 "dividido": """
body{font-family:'DM Sans',system-ui,sans-serif}h1,h2,.marca,.resena h3{font-family:Outfit,system-ui,sans-serif;letter-spacing:-.025em}
.btn{border-radius:999px}.mono{border-radius:50%}
.hero{background:var(--l);color:var(--o);align-items:center;min-height:min(80vh,660px)}.hero:before{display:none}
.hero .bg{left:52%;right:max(1.25rem,calc((100vw - 1140px)/2));top:2.5rem;bottom:2.5rem;border-radius:32px;box-shadow:0 40px 80px -40px #0008}
.hero .w>*{max-width:46%}.hero h1{color:var(--o)}.hero .lema{color:var(--c)}.hero .lead{color:#4b5563}
.hero .chip{background:#fff;border-color:#e5e7eb;color:var(--o)}.hero .chip .ic{color:var(--c)}
.card{border:0;background:var(--l)}.card.activa,.card:hover{background:#fff}
.oscuro{background:var(--l);color:var(--o)}.oscuro h2{color:var(--o)}.oscuro .eti{color:var(--c)}
.razon{background:#fff;border-color:#0000000d}.razon:hover{background:#fff}.razon .ic{color:var(--c)}.razon p{color:#6b7280}
.galeria{grid-template-columns:1fr 1fr 1fr}.franja{background:#fff}
@media(max-width:860px){.hero{flex-direction:column;align-items:stretch}.hero .bg{position:relative;inset:auto;display:block;height:260px;margin:1.25rem 1.25rem 0;border-radius:22px}.hero .w>*{max-width:none}.galeria{grid-template-columns:1fr 1fr}}
""",
 # Portada centrada, serif elegante, tarjetas con filete de color
 "centrado": """
body{font-family:Lato,system-ui,sans-serif}h1,h2,.marca,.resena h3{font-family:'Playfair Display',Georgia,serif}
.btn{border-radius:6px;text-transform:uppercase;letter-spacing:.06em;font-size:.88rem}.mono{border-radius:4px}
.hero{align-items:center;text-align:center}.hero:before{background:linear-gradient(0deg,OSCURObf,OSCURO99)}
.hero h1{max-width:none}.hero .lead{margin:0 auto}.hero .chips,.hero .acc{justify-content:center}
.serv{grid-template-columns:1.1fr .9fr}.serv .foto{order:2;aspect-ratio:1}
.card{border-left:4px solid var(--c);border-radius:8px}
.franja{background:var(--o)}.franja .w>div{color:#fff}.franja .ic{background:#ffffff14;color:var(--a);box-shadow:none}
.tit-c,.eti{letter-spacing:.2em}.galeria{grid-template-columns:1fr 1.4fr 1fr}.galeria .gi{border-radius:8px}
.cierre{border-radius:10px}.resena{border-radius:10px}
""",
 # Industrial: mayúsculas condensadas, esquinas rectas, más contraste
 "audaz": """
h1,h2,.marca,.resena h3{font-family:Oswald,Impact,sans-serif;text-transform:uppercase;letter-spacing:.01em}
h1{font-size:clamp(2.8rem,8vw,5.6rem);line-height:.95}
.btn{border-radius:4px;text-transform:uppercase;letter-spacing:.05em}.mono{border-radius:4px;transform:rotate(-6deg)}
.hero:before{background:linear-gradient(90deg,OSCURO 0%,OSCUROcc 50%,OSCURO66 100%)}
.hero .lema{display:inline-block;background:var(--a);color:#111;padding:.15rem .6rem}
.card{border-radius:4px;border-top:4px solid var(--c)}.serv .foto{border-radius:4px}.gi{border-radius:4px}
.eti{display:flex;align-items:center;gap:.6rem}.eti:before{content:"";width:28px;height:3px;background:currentColor}
.galeria{grid-template-columns:1fr 1fr 1.4fr}.cierre,.resena{border-radius:6px}.mapa{border-radius:6px}
""",
}

def completar(p):
    """Rellena el perfil con los textos, servicios y fotos de su tipo de negocio."""
    tipo = p.get("tipo") or tipo_de(p.get("nombre", ""), p.get("sector", ""), p.get("web", ""))
    t = TIPOS.get(tipo, TIPOS["construccion"])
    q = dict(p, tipo=tipo)
    q.setdefault("lema_es", t["lema"][0]); q.setdefault("lema_en", t["lema"][1])
    q.setdefault("intro_es", t["intro"][0]); q.setdefault("intro_en", t["intro"][1])
    if not q.get("servicios"):
        q["servicios"] = [{"es": a, "en": bb, "desc_es": c, "desc_en": d} for a, bb, c, d in t["servicios"]]
    q.setdefault("razones", t["razones"])
    # Variedad: dos negocios del mismo tipo no deben parecer la misma web.
    # Todo sale de un número fijo por negocio (la demo no cambia entre ejecuciones).
    h = zlib.crc32((q.get("nombre", "") + q.get("ciudad", "")).encode())
    fs = t["fotos"]; k = h % len(fs)
    q.setdefault("fotos", fs[k:] + fs[:k])
    alt = PALETAS_ALT.get(t["paleta"], [t["paleta"]])
    q.setdefault("paleta", alt[(h // 7) % len(alt)])
    est = ESTILOS.get(tipo, ["clasico", "dividido", "centrado"])
    q.setdefault("estilo", est[(h // 53) % len(est)])
    q.setdefault("carta", t.get("carta", False))
    return q

def generar(p, demo=False, fotos="/_f/"):
    p = completar(p)
    c, oscuro, claro, acento = p["paleta"]
    nombre = p["nombre"]
    tel = tel_limpio(p.get("telefono"))
    wa = tel_limpio(p.get("whatsapp") or p.get("telefono")).lstrip("+")
    if len(wa) == 10: wa = "1" + wa
    ciudad = p.get("ciudad", "")
    direccion = dir_bonita(p.get("direccion") or ciudad)
    q = urllib.parse.quote(direccion)
    zona = p.get("zona") or (ciudad + " y alrededores")
    zona_en = zona.replace(" y alrededores", " and nearby areas")
    f = [x if x.startswith(("http", "/")) else fotos + x for x in p["fotos"]]
    chica = lambda x: x if x.startswith("http") else re.sub(r"\.jpg$", "", x if x.endswith(".jpg") else x + ".jpg") + "-s.jpg"
    grande = lambda x: x if x.startswith("http") or x.endswith(".jpg") else x + ".jpg"
    resenas = "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(f"{nombre} {direccion}")
    tel_txt = e(tel_bonito(p.get("telefono", "")))
    comida = p["carta"]

    rueda = [f[1], f[2], f[3], f[0]]
    def wa_txt(s):
        t = (f"Hola, quiero hacer un pedido: {s['es']}" if comida else f"Hola, me interesa: {s['es']}. ¿Me pueden dar un presupuesto?")
        return f"https://wa.me/{wa}?text=" + urllib.parse.quote(t)
    pedir = b("Pedir por WhatsApp", "Order on WhatsApp") if comida else b("Pedir presupuesto", "Get a quote")
    servicios = "".join(
        f'<a class="card{" activa" if i == 0 else ""}" href="{wa_txt(s)}" target="_blank" rel="noopener" data-foto="{chica(rueda[i % 4])}">'
        f'<span class="num">{i+1:02d}</span>{b(s["es"], s["en"], "h3")}'
        f'{b(s.get("desc_es", ""), s.get("desc_en", ""), "p") if s.get("desc_es") else ""}'
        f'<span class="pedir">{icono("wa")}{pedir}{icono("flecha")}</span></a>'
        for i, s in enumerate(p["servicios"][:6]))
    razones = "".join(f'<div class="razon">{icono("ok")}{b(a, bb, "h3")}{b(d, dn, "p")}</div>'
                      for a, bb, d, dn in p["razones"])
    galeria = "".join(f'<button class="gi" data-grande="{grande(x)}" aria-label="Ampliar foto"><img src="{chica(x)}" alt="" loading="lazy"></button>' for x in (f[2], f[3], f[0]))
    horario = "".join(f"<li>{e(h)}</li>" for h in p.get("horario", []))

    barra = robots = ""
    if demo:
        robots = '<meta name="robots" content="noindex,nofollow">'
        asunto = urllib.parse.quote(f"Quiero publicar la web de {nombre}")
        barra = (f'<div class="demo"><div class="w">{b("Vista previa preparada por Webcita para " + nombre + ". Fotos y textos de muestra: en la versión final ponemos los suyos.", "Preview prepared by Webcita for " + nombre + ". Sample photos and text: the final version uses yours.")}'
                 f' <a href="mailto:hola@webcita.com?subject={asunto}">{b("Publicarla por $39/mes", "Publish it for $39/mo")} →</a></div></div>')

    t_serv = ("Lo que ofrecemos", "What we offer") if comida else ("Lo que hacemos por usted", "What we do for you")
    t_gal = ("Con ganas de probarlo", "Come hungry") if comida else ("Trabajo bien hecho", "Work done right")
    cierre = ("¿Tiene hambre? Pida ahora", "Hungry? Order now") if comida else ("¿Hablamos de su proyecto?", "Let's talk about your project")
    cierre_p = (("Llame o escríbanos por WhatsApp y se lo tenemos listo.", "Call or text us on WhatsApp and we'll have it ready.") if comida
                else ("Llame o escríbanos por WhatsApp. Le respondemos el mismo día.", "Call or text us on WhatsApp. We reply the same day."))

    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(nombre)} | {e(ciudad)}</title>
<meta name="description" content="{e(p['lema_es'])}. {e(nombre)}, {e(ciudad)}.">{robots}
<meta property="og:title" content="{e(nombre)}"><meta property="og:description" content="{e(p['lema_es'])}"><meta property="og:image" content="{grande(f[0])}">
<meta name="theme-color" content="{oscuro}">
<link rel="preload" as="image" href="{grande(f[0])}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?{FUENTES[p['estilo']]}&display=swap" rel="stylesheet">
<style>
:root{{--c:{c};--o:{oscuro};--l:{claro};--a:{acento};--r:18px}}
*{{box-sizing:border-box}}html{{scroll-behavior:smooth}}
body{{margin:0;font-family:Inter,system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1f2937;line-height:1.6;background:#fff;-webkit-font-smoothing:antialiased}}
body.en [lang=es],body:not(.en) [lang=en]{{display:none}}
a{{color:inherit}}img{{display:block;max-width:100%}}.w{{max-width:1140px;margin:auto;padding:0 1.25rem}}
h1,h2,.marca{{font-family:Fraunces,Georgia,serif;letter-spacing:-.01em}}
.demo{{background:#0b0b0f;color:#e5e7eb;font-size:.82rem;padding:.5rem 0;text-align:center}}
.demo a{{color:var(--a);font-weight:700;text-decoration:none;white-space:nowrap}}
header{{position:sticky;top:0;z-index:20;background:#fffffff2;backdrop-filter:blur(10px);border-bottom:1px solid #0000000f}}
header .w{{display:flex;align-items:center;justify-content:space-between;height:68px;gap:1rem}}
.marca{{display:flex;align-items:center;gap:.6rem;font-weight:700;font-size:1.2rem;color:var(--o);text-decoration:none;min-width:0}}
.marca span{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.mono{{flex:none;width:38px;height:38px;border-radius:11px;background:var(--c);color:#fff;display:grid;place-items:center;font-size:1.1rem}}
nav{{display:flex;align-items:center;gap:1.3rem;font-size:.95rem;font-weight:500}}nav>a:not(.btn){{text-decoration:none;color:#374151}}nav>a:not(.btn):hover{{color:var(--c)}}
.idioma{{border:1px solid #d1d5db;background:#fff;border-radius:999px;padding:.35rem .8rem;cursor:pointer;font:inherit;font-size:.82rem;font-weight:600;white-space:nowrap}}
.btn{{display:inline-flex;align-items:center;justify-content:center;gap:.5rem;padding:.9rem 1.45rem;border-radius:12px;text-decoration:none;font-weight:600;border:0;transition:transform .15s,box-shadow .15s;white-space:nowrap}}
.btn:hover{{transform:translateY(-2px)}}.btn .ic{{width:19px;height:19px}}
.p{{background:var(--c);color:#fff;box-shadow:0 10px 24px -10px var(--c)}}.wa{{background:#1fa855;color:#fff}}
.s{{background:#ffffff1f;color:#fff;border:1px solid #ffffff55;backdrop-filter:blur(4px)}}.blanco{{background:#fff;color:var(--o)}}
nav .btn{{padding:.55rem 1rem;font-size:.9rem}}
.hero{{position:relative;overflow:hidden;min-height:min(86vh,720px);display:flex;align-items:flex-end;color:#fff;background:var(--o)}}
.hero .bg{{position:absolute;inset:0;background:url("{grande(f[0])}") center/cover no-repeat;animation:zoom 14s ease-out both}}
@keyframes zoom{{from{{transform:scale(1.12)}}to{{transform:scale(1)}}}}
@keyframes sube{{from{{opacity:0;transform:translateY(24px)}}to{{opacity:1;transform:none}}}}
.hero .w>*{{animation:sube .8s cubic-bezier(.2,.7,.2,1) both}}.hero .w>*:nth-child(2){{animation-delay:.1s}}.hero .w>*:nth-child(3){{animation-delay:.2s}}.hero .w>*:nth-child(4){{animation-delay:.3s}}.hero .w>*:nth-child(5){{animation-delay:.4s}}
.hero .p{{position:relative;overflow:hidden}}.hero .p:after{{content:"";position:absolute;top:0;left:-60%;width:40%;height:100%;background:linear-gradient(90deg,transparent,#ffffff55,transparent);transform:skewX(-20deg);animation:brillo 3.5s 1.5s infinite}}
@keyframes brillo{{0%{{left:-60%}}35%,100%{{left:130%}}}}
header.sombra{{box-shadow:0 8px 30px -12px #0003}}
.rv{{opacity:0;transform:translateY(28px);transition:opacity .7s ease,transform .7s cubic-bezier(.2,.7,.2,1)}}.rv.ver{{opacity:1;transform:none}}
.flota{{position:fixed;right:1.4rem;bottom:1.4rem;z-index:30;display:flex;align-items:center;gap:.7rem;text-decoration:none}}
.flota .bur{{background:#fff;color:#111;border-radius:14px;padding:.55rem .9rem;font-size:.88rem;font-weight:600;box-shadow:0 12px 30px -10px #0005;opacity:0;transform:translateX(10px);transition:.3s}}
.flota:hover .bur,.flota.hola .bur{{opacity:1;transform:none}}
.flota .bola{{position:relative;width:60px;height:60px;border-radius:50%;background:#1fa855;color:#fff;display:grid;place-items:center;box-shadow:0 14px 30px -10px #1fa855}}
.flota .bola .ic{{width:28px;height:28px}}.flota .bola:before{{content:"";position:absolute;inset:0;border-radius:50%;background:#1fa855;animation:pulso 2.4s infinite;z-index:-1}}
@keyframes pulso{{0%{{transform:scale(1);opacity:.6}}100%{{transform:scale(1.7);opacity:0}}}}
dialog.caja{{border:0;padding:0;background:transparent;max-width:min(92vw,1100px)}}dialog.caja::backdrop{{background:#000c;backdrop-filter:blur(4px)}}
dialog.caja img{{max-height:86vh;border-radius:16px}}dialog.caja button{{position:absolute;top:.6rem;right:.6rem;width:42px;height:42px;border-radius:50%;border:0;background:#fff;font-size:1.4rem;cursor:pointer}}
@media(prefers-reduced-motion:reduce){{*,*:before,*:after{{animation:none!important;transition:none!important}}.rv{{opacity:1;transform:none}}}}
.hero:before{{content:"";position:absolute;inset:0;z-index:1;background:linear-gradient(90deg,{oscuro}f2 0%,{oscuro}b3 45%,{oscuro}33 100%),linear-gradient(0deg,{oscuro}cc,transparent 50%)}}
.hero .w{{position:relative;z-index:2;width:100%;padding-top:5rem;padding-bottom:4.5rem}}
.chips{{display:flex;flex-wrap:wrap;gap:.5rem}}
.chip{{display:inline-flex;align-items:center;gap:.4rem;background:#ffffff1a;border:1px solid #ffffff33;border-radius:999px;padding:.35rem .85rem;font-size:.85rem;font-weight:500;backdrop-filter:blur(4px)}}
.chip .ic{{width:15px;height:15px;color:var(--a)}}
h1{{font-size:clamp(2.5rem,6.5vw,4.6rem);line-height:1.02;margin:1.1rem 0 .6rem;max-width:14ch;font-weight:700}}
.lema{{font-size:clamp(1.15rem,2.4vw,1.5rem);font-weight:600;color:var(--a);margin:0 0 .6rem}}
.lead{{font-size:1.1rem;color:#ffffffd9;max-width:36rem;margin:0}}
.acc{{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:1.8rem}}
.franja{{background:var(--l);border-bottom:1px solid #0000000a}}.franja .w{{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;padding-top:1.3rem;padding-bottom:1.3rem}}
.franja .w>div{{display:flex;align-items:center;gap:.75rem;font-weight:600;color:var(--o);font-size:.95rem}}
.franja .ic{{flex:none;width:40px;height:40px;padding:9px;border-radius:12px;background:#fff;color:var(--c);box-shadow:0 4px 14px -8px #0003}}
section{{padding:5.5rem 0}}
.eti{{display:inline-block;color:var(--c);font-weight:700;text-transform:uppercase;letter-spacing:.14em;font-size:.75rem;margin-bottom:.4rem}}
h2{{font-size:clamp(1.9rem,4vw,2.8rem);margin:0 0 1rem;color:var(--o);line-height:1.12;font-weight:700}}
.serv{{display:grid;grid-template-columns:.9fr 1.1fr;gap:3rem;align-items:center}}
.serv .foto{{border-radius:24px;aspect-ratio:4/5;object-fit:cover;width:100%;box-shadow:0 30px 60px -30px #0007;transition:opacity .35s}}
.serv .foto.cambia{{opacity:.15}}
.cards{{display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-top:1.5rem}}
.card{{display:flex;flex-direction:column;background:#fff;border:1px solid #eceef1;border-radius:var(--r);padding:1.4rem;text-decoration:none;cursor:pointer;transition:border-color .25s,box-shadow .25s,transform .25s,background .25s}}
.card:hover,.card.activa{{border-color:var(--c);box-shadow:0 22px 40px -26px var(--c);transform:translateY(-4px)}}
.card.activa{{background:var(--l)}}
.pedir{{margin-top:auto;padding-top:.9rem;display:inline-flex;align-items:center;gap:.4rem;color:var(--c);font-weight:600;font-size:.88rem}}
.pedir .ic{{width:16px;height:16px}}.pedir .ic:last-child{{transition:transform .25s}}.card:hover .pedir .ic:last-child{{transform:translateX(5px)}}
.card h3{{margin:.7rem 0 .25rem;color:var(--o);font-size:1.08rem}}.card p{{margin:0;color:#6b7280;font-size:.95rem}}
.num{{font-weight:700;color:var(--c);font-size:.8rem;letter-spacing:.08em}}
.galeria{{display:grid;grid-template-columns:1.4fr 1fr 1fr;gap:1rem;margin-top:2rem}}
.gi{{padding:0;border:0;background:none;cursor:zoom-in;overflow:hidden;border-radius:var(--r)}}
.galeria img{{width:100%;height:320px;object-fit:cover;transition:transform .6s cubic-bezier(.2,.7,.2,1)}}.gi:hover img{{transform:scale(1.07)}}
.oscuro{{background:var(--o);color:#fff}}.oscuro h2{{color:#fff}}.oscuro .eti{{color:var(--a)}}
.razones{{display:grid;grid-template-columns:repeat(3,1fr);gap:2rem;margin-top:2rem}}
.razon{{padding:1.4rem;border-radius:var(--r);border:1px solid #ffffff14;background:#ffffff08;transition:background .25s,transform .25s}}.razon:hover{{background:#ffffff14;transform:translateY(-4px)}}
.razon .ic{{width:34px;height:34px;color:var(--a)}}.razon h3{{margin:.8rem 0 .3rem;font-size:1.15rem}}.razon p{{margin:0;color:#ffffffb3}}
.resena{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:1.5rem;background:var(--l);border-radius:24px;padding:2.2rem 2.4rem}}
.estrellas{{display:flex;gap:.2rem;color:#f59e0b}}.estrellas .ic{{width:22px;height:22px;fill:currentColor}}
.resena h3{{margin:.4rem 0 0;font-family:Fraunces,Georgia,serif;font-size:1.5rem;color:var(--o)}}
.donde{{display:grid;grid-template-columns:1fr 1.3fr;gap:3rem;align-items:center}}
.mapa{{width:100%;height:380px;border:0;border-radius:24px;background:var(--l)}}
.dato{{display:flex;gap:.8rem;align-items:flex-start;margin:1.1rem 0;font-size:1.05rem}}.dato .ic{{flex:none;width:22px;height:22px;color:var(--c);margin-top:.2rem}}
.dato ul{{margin:0;padding:0;list-style:none}}
.cierre{{position:relative;overflow:hidden;color:#fff;text-align:center;border-radius:28px;padding:4.5rem 1.5rem;background:var(--o) url("{chica(f[1])}") center/cover}}
.cierre:before{{content:"";position:absolute;inset:0;background:linear-gradient(135deg,{c}e6,{oscuro}f0)}}
.cierre>*{{position:relative}}.cierre h2{{color:#fff}}.cierre p{{opacity:.9;margin:0 auto;max-width:32rem}}.cierre .acc{{justify-content:center}}
footer{{color:#6b7280;font-size:.88rem;padding:2.5rem 0 6rem;text-align:center}}
.movil{{display:none}}
@media(max-width:860px){{
 nav>a:not(.btn){{display:none}}
 .serv,.donde{{grid-template-columns:1fr}}.serv .foto{{aspect-ratio:16/10}}
 .razones{{grid-template-columns:1fr;gap:1.5rem}}.franja .w{{grid-template-columns:1fr;gap:.7rem}}
 .galeria{{grid-template-columns:1fr 1fr}}.galeria img{{height:200px}}.gi:first-child{{grid-column:1/-1}}.flota{{display:none}}
}}
@media(max-width:600px){{
 nav .btn{{display:none}}.cards{{grid-template-columns:1fr}}
 .hero{{min-height:0}}.hero .w{{padding-top:3.5rem;padding-bottom:3rem}}.hero:before{{background:linear-gradient(0deg,{oscuro}f5 15%,{oscuro}99)}}
 .acc .btn{{flex:1}}section{{padding:3.8rem 0}}.resena{{padding:1.6rem}}
 .movil{{display:grid;grid-template-columns:1fr 1fr;gap:.5rem;position:fixed;left:.6rem;right:.6rem;bottom:.6rem;z-index:30}}
 .movil .btn{{box-shadow:0 10px 25px -8px #0008}}
}}
{CSS_ESTILO[p['estilo']].replace('OSCURO', oscuro)}
</style></head>
<body class="e-{p['estilo']}">{barra}
<header><div class="w"><a class="marca" href="#"><span class="mono">{e(nombre.strip()[:1].upper())}</span><span>{e(nombre)}</span></a>
<nav><a href="#servicios">{b('Servicios','Services') if not comida else b('Menú','Menu')}</a><a href="#contacto">{b('Contacto','Contact')}</a>
<button class="idioma" onclick="document.body.classList.toggle('en');document.documentElement.lang=document.body.classList.contains('en')?'en':'es'">ES · EN</button>
<a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar','Call')}</a></nav></div></header>
<div class="hero"><div class="bg"></div><div class="w">
<div class="chips"><span class="chip">{icono('pin')}{e(ciudad)}</span><span class="chip">{icono('habla')}{b('Se habla español','English & Español')}</span></div>
<h1>{e(nombre)}</h1>
{b(p['lema_es'], p['lema_en'], 'p', 'lema')}
{b(p['intro_es'], p['intro_en'], 'p', 'lead')}
<div class="acc"><a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar ahora','Call now')}</a>
<a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div></div></div>
<div class="franja"><div class="w">
<div>{icono('habla')}{b('Atención en español e inglés','Service in Spanish and English')}</div>
<div>{icono('rayo')}{b('Respuesta rápida por WhatsApp','Quick replies on WhatsApp')}</div>
<div>{icono('pin')}{b('Servimos ' + zona, 'Serving ' + zona_en)}</div></div></div>
<section id="servicios"><div class="w serv">
<img class="foto" id="fotoserv" src="{chica(f[1])}" alt="">
<div><span class="eti">{b('Servicios','Services') if not comida else b('Nuestro menú','Our menu')}</span>{b(t_serv[0], t_serv[1], 'h2')}
<div class="cards">{servicios}</div></div></div></section>
<section class="oscuro"><div class="w"><span class="eti">{b('Por qué elegirnos','Why choose us')}</span>{b('Clientes que vuelven, y por algo será','Customers keep coming back, for good reason','h2')}
<div class="razones">{razones}</div></div></section>
<section><div class="w"><span class="eti">{b('Galería','Gallery')}</span>{b(t_gal[0], t_gal[1], 'h2')}
<div class="galeria">{galeria}</div>
<dialog class="caja" id="caja"><img alt=""><button aria-label="Cerrar">×</button></dialog>
<div class="resena" style="margin-top:2.5rem"><div><div class="estrellas">{icono('estrella')*5}</div>{b('¿Ya nos conoce? Cuéntelo en Google','Know us already? Tell others on Google','h3')}</div>
<a class="btn p" href="{resenas}" target="_blank" rel="noopener">{b('Ver y dejar reseñas','See and leave reviews')}{icono('flecha')}</a></div></div></section>
<section id="contacto" style="padding-top:0"><div class="w donde"><div><span class="eti">{b('Visítenos','Visit us')}</span>
{b('Dónde estamos','Where to find us','h2')}
<div class="dato">{icono('pin')}<a href="https://www.google.com/maps/search/?api=1&query={q}" target="_blank" rel="noopener">{e(direccion)}</a></div>
<div class="dato">{icono('tel')}<a href="tel:{tel}">{tel_txt}</a></div>
{('<div class="dato">' + icono('reloj') + '<ul>' + horario + '</ul></div>') if horario else ''}
<div class="acc"><a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar','Call')}</a><a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div>
</div><iframe class="mapa" loading="lazy" title="Mapa" src="https://maps.google.com/maps?q={q}&output=embed"></iframe></div></section>
<section style="padding-top:0"><div class="w"><div class="cierre">
{b(cierre[0], cierre[1], 'h2')}
{b(cierre_p[0], cierre_p[1], 'p')}
<div class="acc"><a class="btn blanco" href="tel:{tel}">{icono('tel')}{tel_txt or b('Llamar','Call')}</a><a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div>
</div></div></section>
<footer><div class="w">© {e(nombre)} · {e(direccion)}</div></footer>
<a class="flota" href="https://wa.me/{wa}?text={urllib.parse.quote('Hola, vi su página web y quisiera información.')}" target="_blank" rel="noopener"><span class="bur">{b('¿Le ayudamos? Escríbanos','Need help? Message us')}</span><span class="bola">{icono('wa')}</span></a>
<div class="movil"><a class="btn p" href="tel:{tel}">{icono('tel')}{b('Llamar','Call')}</a><a class="btn wa" href="https://wa.me/{wa}">{icono('wa')}WhatsApp</a></div>
<script>
(function(){{
var h=document.querySelector('header');addEventListener('scroll',function(){{h.classList.toggle('sombra',scrollY>10)}},{{passive:true}});
var quieto=matchMedia('(prefers-reduced-motion: reduce)').matches;
if('IntersectionObserver' in window&&!quieto){{
 var io=new IntersectionObserver(function(es){{es.forEach(function(x){{if(x.isIntersecting){{x.target.classList.add('ver');io.unobserve(x.target)}}}})}},{{threshold:.12}});
 document.querySelectorAll('section h2,.card,.razon,.gi,.resena,.dato,.mapa,.cierre,.serv .foto').forEach(function(el,i){{el.classList.add('rv');el.style.transitionDelay=(i%4)*80+'ms';io.observe(el)}});
}}
var foto=document.getElementById('fotoserv'),cards=[].slice.call(document.querySelectorAll('.card')),toco=false,n=0;
function pon(c){{if(c.classList.contains('activa'))return;cards.forEach(function(x){{x.classList.remove('activa')}});c.classList.add('activa');
 foto.classList.add('cambia');setTimeout(function(){{foto.src=c.dataset.foto;foto.classList.remove('cambia')}},250)}}
cards.forEach(function(c){{new Image().src=c.dataset.foto;['mouseenter','focus'].forEach(function(ev){{c.addEventListener(ev,function(){{toco=true;pon(c)}})}})}});
if(!quieto)setInterval(function(){{if(toco||!cards.length)return;n=(n+1)%cards.length;pon(cards[n])}},3500);
var caja=document.getElementById('caja');
document.querySelectorAll('.gi').forEach(function(g){{g.addEventListener('click',function(){{caja.querySelector('img').src=g.dataset.grande;caja.showModal()}})}});
caja.addEventListener('click',function(){{caja.close()}});
var fl=document.querySelector('.flota');setTimeout(function(){{fl.classList.add('hola');setTimeout(function(){{fl.classList.remove('hola')}},5000)}},4000);
}})();
</script>
</body></html>"""

if __name__ == "__main__":
    perfil = json.load(open(sys.argv[1], encoding="utf-8"))
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(generar(perfil, "--demo" in sys.argv), encoding="utf-8")
    print(out / "index.html")
