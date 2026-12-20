"""Filtro de calidad de prospectos: decide si a un negocio tiene sentido enviarle una demo.

Se descarta si la "web" no es realmente suya (enlace de reservas, red social, blog de otro, web de otro
negocio), si el negocio está fuera de EE. UU., o si es un tipo de negocio al que no vendemos (franquicias
de seguros, ingenierías, galerías y artistas, clínicas). Un correo que dice "vi su página" a quien no tiene
página, o una demo de taller para un agente de seguros, nos quita credibilidad.
"""
import re, unicodedata, urllib.parse

PLATAFORMAS = ("app.link", "booksy", "linkedin.", "facebook.", "instagram.", "yelp.", "wilcu.com", "restaurantlogin.",
               "thetacotrail.", "square.site", "toasttab.", "doordash.", "ubereats.", "grubhub.", "vagaro.", "styleseat.")
NOMBRES_FUERA = r"insurance|state farm|allstate|farmers agent|engineer|associates|gallery|galer[ií]a|art center|fine arts|" \
                r"caricatur|medicina|\bdr\.|s\.?\s?a\.? de c\.?\s?v|attorney|abogad|law firm|dental|dentist|clinic"
VACIAS = {"the", "and", "los", "las", "del", "inc", "llc", "co", "de", "la", "el", "y", "&", "restaurant", "mexican",
          "grill", "shop", "service", "services", "company"}
# Revisados a mano el 20/12/2026 (motivo entre paréntesis)
MANUAL = {
    "rafael salazar": "no se sabe a qué se dedica",
    "gomez international inc": "no se sabe a qué se dedica",
    "jennifer sanchez": "web personal, no de un negocio",
}
SIEMPRE_SI = {"lannes garcia"}  # dominio con siglas (l-and-g.com)

def _plano(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", "", s.replace("-", " "))

def motivo_descarte(f):
    nombre, web = f.get("nombre", ""), f.get("web", "")
    clave = re.sub(r"\s+", " ", _plano(nombre)).strip()
    if clave in SIEMPRE_SI: return ""
    if clave in MANUAL: return MANUAL[clave]
    host = urllib.parse.urlparse(web if "//" in web else "http://" + web).hostname or ""
    host = host.lower().removeprefix("www.")
    if any(x in host or x in web.lower() for x in PLATAFORMAS):
        return "no tiene web propia (enlace de plataforma)"
    if re.search(r"\.(mx|co\.uk|uk|es|ca|com\.mx)$", host) or re.search(r"mx\.|juarez", host):
        return "negocio fuera de EE. UU."
    if re.search(NOMBRES_FUERA, nombre.lower()):
        return "tipo de negocio al que no vendemos"
    fichas = [t for t in _plano(nombre).split() if len(t) >= 3 and t not in VACIAS]
    dominio = _plano(host.split(".")[0] if not host.endswith(("blogspot.com", "wordpress.com", "weebly.com")) else host.split(".")[0]).replace(" ", "")
    if fichas and not any(t in dominio for t in fichas):
        return "la web es de otro negocio"
    return ""
