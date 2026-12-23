#!/usr/bin/env python3
"""Envía la secuencia de correo en frío (1 primer contacto + 2 seguimientos) a los prospectos con demo.

Credenciales SOLO por variables de entorno (secretos de GitHub Actions):
  BUZONES   JSON: [{"usuario":"denis@holawebcita.com","clave":"...","host":"smtppro.zoho.eu","puerto":465,
                    "imap":"imappro.zoho.eu","nombre":"Equipo Webcita"}, ...]
  DIRECCION_POSTAL   dirección física obligatoria por CAN-SPAM.
  Alternativa en el servidor: CLAVEHOLA y CLAVETU (contraseñas de aplicación de Zoho de
  equipo@holawebcita.com y equipo@tuwebcita.com) y POSTAL.
Límites: --por-buzon (por defecto 40/día), solo de lunes a viernes, pausa aleatoria entre envíos.
Estado en registro/envios.csv; bajas en registro/exclusion.txt (se leen también por IMAP).
"""
import argparse, urllib.parse, urllib.request, csv, datetime as dt, email.utils, glob, imaplib, json, os, random, re, smtplib, ssl, sys, time
from email.message import EmailMessage
from email.header import decode_header

ENVIOS = "registro/envios.csv"; EXCL = "registro/exclusion.txt"; RESP = "registro/respondidos.txt"
CAMPOS = ["email", "nombre", "demo", "buzon", "paso", "fecha", "message_id"]
ESPERA = {1: 3, 2: 5}  # días tras el paso anterior para el paso 2 y 3
# Proveedores de correo gratuitos: el email puede no coincidir con el dominio de la web
GRATIS = {"gmail.com", "yahoo.com", "yahoo.es", "yahoo.com.mx", "ymail.com", "rocketmail.com", "hotmail.com", "hotmail.es",
          "outlook.com", "live.com", "msn.com", "aol.com", "icloud.com", "me.com", "att.net", "sbcglobal.net", "bellsouth.net",
          "comcast.net", "verizon.net", "cox.net", "charter.net", "earthlink.net", "prodigy.net.mx", "protonmail.com"}
EMAIL_OK = re.compile(r"^[a-z0-9][a-z0-9._%+-]*@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,10}$")
UA = {"User-Agent": "Mozilla/5.0 (compatible; Webcita/1.0; +https://webcita.com)"}

def base(host):
    host = re.sub(r"^(www\d?|m)\.", "", (host or "").lower().split(":")[0])
    return ".".join(host.split(".")[-2:])

def email_fiable(p):
    """Solo se escribe a emails del propio negocio: mismo dominio que su web o un buzón gratuito (gmail, yahoo...).
    Evita escribir a la agencia que hizo la web, a cadenas o a direcciones mal extraídas."""
    e = p["email"].strip().lower()
    if not EMAIL_OK.match(e) or re.search(r"\.(png|jpe?g|gif|webp|avif|svg)$", e): return False
    dominio = e.split("@")[1]
    return dominio in GRATIS or base(dominio) == base(urllib.parse.urlparse(p.get("web", "")).hostname)

RETRASO = re.compile(r"\b(delay(ed)?|warning|retras\w*|aviso de demora)\b", re.I)

def rebotados(msg, cuerpo, contactados):
    """Direcciones con rebote definitivo en un aviso del servidor de correo. Los avisos de retraso no cuentan:
    el servidor sigue reintentando y puede acabar entregando."""
    fallidas = set()
    for part in msg.walk():
        if part.get_content_type() == "message/delivery-status":
            # Bloques por destinatario: Final-Recipient: rfc822; x@y.com / Action: failed|delayed|delivered
            texto = "\n".join(str(h) for h in part.get_payload()) if part.is_multipart() else str(part.get_payload(decode=True) or b"", "utf-8", "replace")
            for bloque in re.split(r"\n\s*\n", texto):
                dest = re.search(r"Final-Recipient:\s*[^;]*;\s*<?([^>\s]+)", bloque, re.I)
                accion = re.search(r"Action:\s*(\w+)", bloque, re.I)
                if dest and accion and accion.group(1).lower() == "failed": fallidas.add(dest.group(1).lower())
    for e in msg.get_all("X-Failed-Recipients", []): fallidas.update(x.strip().lower() for x in e.split(","))
    if not fallidas and not RETRASO.search(str(msg.get("Subject", ""))):
        # Sin informe estructurado: direcciones contactadas que aparezcan en el texto del aviso de fallo
        fallidas = {e.lower() for e in re.findall(r"[\w.+-]+@[\w.-]+\.\w+", cuerpo)}
    return fallidas & contactados

_mx = {}
def dominio_recibe(dominio):
    """True si el dominio tiene servidor de correo (MX, o A como respaldo). Consulta DNS por HTTPS a Cloudflare.
    Si la consulta falla, no se bloquea el envío."""
    if dominio in GRATIS: return True
    if dominio not in _mx:
        def consulta(tipo):
            url = f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(dominio)}&type={tipo}"
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"accept": "application/dns-json"}), timeout=10))
            return r.get("Status"), [a for a in r.get("Answer", []) if a.get("type") == {"MX": 15, "A": 1}[tipo]]
        try:
            estado, mx = consulta("MX")
            if estado == 3: _mx[dominio] = False  # NXDOMAIN: el dominio no existe
            elif mx: _mx[dominio] = any((a.get("data", "").split() or ["."])[-1] != "." for a in mx)  # "0 ." = no acepta correo
            else: _mx[dominio] = bool(consulta("A")[1])
        except Exception as e:
            print(f"[aviso] DNS {dominio}: {e}", file=sys.stderr); _mx[dominio] = True
    return _mx[dominio]

BAJA = re.compile(r"\b(baja|unsubscribe|remove|stop|no me interesa|not interested|no gracias)\b", re.I)

def cargar(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []

def plantilla(paso, p, firma):
    txt = open(f"plantillas/paso{paso}.txt", encoding="utf-8").read()
    asunto, cuerpo = txt.split("\n", 1)
    datos = {"nombre": p["nombre"], "demo": p["demo"], "web": p.get("web", ""), "firma": firma}
    return asunto.replace("Asunto: ", "").format(**datos).strip(), cuerpo.format(**datos).strip()

def leer_bajas(buzones, excl, resp, contactados):
    """Marca como baja a quien la pida o rebote, y como respondido a quien conteste (no recibe más seguimientos).
    Revisa los últimos 14 días, no solo los no leídos, por si alguien abre el buzón antes que el script."""
    nuevas = set(); respondidos = set()
    desde = (dt.date.today() - dt.timedelta(days=14)).strftime("%d-%b-%Y")
    for b in buzones:
        try:
            m = imaplib.IMAP4_SSL(b["imap"]); m.login(b["usuario"], b["clave"]); m.select("INBOX")
            _, ids = m.search(None, "SINCE", desde)
            for i in ids[0].split():
                _, d = m.fetch(i, "(BODY.PEEK[])")
                msg = email.message_from_bytes(d[0][1])
                remit = email.utils.parseaddr(msg.get("From", ""))[1].lower()
                asunto = "".join(t.decode(c or "utf-8", "replace") if isinstance(t, bytes) else t for t, c in decode_header(msg.get("Subject", "")))
                cuerpo = ""
                for part in msg.walk():
                    if part.get_content_type() == "text/plain":
                        cuerpo = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", "replace")[:5000]; break
                if "mailer-daemon" in remit or "postmaster" in remit:
                    r = rebotados(msg, cuerpo, contactados)
                    if r - excl: print(f"REBOTE: {', '.join(sorted(r - excl))}")
                    nuevas |= r
                elif BAJA.search(asunto + " " + cuerpo[:400]):
                    nuevas.add(remit)
                elif remit in contactados:
                    if remit not in resp: print(f"RESPUESTA de {remit}: {asunto}")
                    respondidos.add(remit)
            m.logout()
        except Exception as e:
            print(f"[aviso] IMAP {b['usuario']}: {e}", file=sys.stderr)
    nuevas -= excl; respondidos -= resp
    if nuevas:
        with open(EXCL, "a") as f: f.writelines(e + "\n" for e in sorted(nuevas))
    if respondidos:
        with open(RESP, "a") as f: f.writelines(e + "\n" for e in sorted(respondidos))
    return excl | nuevas, resp | respondidos

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--por-buzon", type=int, default=40)
    ap.add_argument("--simular", action="store_true"); a = ap.parse_args()
    buzones = json.loads(os.environ.get("BUZONES", "[]"))
    # En el servidor, nombres sin guion bajo (la consola VNC no los teclea bien): CLAVEHOLA, CLAVETU, POSTAL
    for var, usuario in (("CLAVEHOLA", "equipo@holawebcita.com"), ("CLAVETU", "equipo@tuwebcita.com")):
        if os.environ.get(var) and not any(b["usuario"] == usuario for b in buzones):
            buzones.append({"usuario": usuario, "clave": os.environ[var], "host": "smtppro.zoho.eu",
                            "puerto": 465, "imap": "imappro.zoho.eu", "nombre": "Equipo Webcita"})
    postal = os.environ.get("DIRECCION_POSTAL") or os.environ.get("POSTAL", "")
    if not a.simular and (not buzones or not postal):
        print("Faltan BUZONES o DIRECCION_POSTAL: no se envía nada."); return
    if not a.simular and dt.date.today().weekday() >= 5:
        print("Fin de semana: no se envía."); return
    # Festivos en EE. UU. sin envíos (primeros contactos ni seguimientos; los seguimientos salen el siguiente día laborable)
    if not a.simular and dt.date.today().strftime("%m-%d") in {"12-24", "12-25", "01-01"}:
        print("Festivo: no se envía."); return
    if a.simular and not buzones:
        buzones = [{"usuario": "prueba@holawebcita.com", "nombre": "Equipo Webcita"}]
    leer = lambda f: {l.strip().lower() for l in open(f) if l.strip()} if os.path.exists(f) else set()
    excl, resp = leer(EXCL), leer(RESP)
    envios = cargar(ENVIOS); hoy = dt.date.today()
    if not a.simular: excl, resp = leer_bajas(buzones, excl, resp, {e["email"] for e in envios})

    ultimo = {}
    for e in envios: ultimo[e["email"]] = e
    prospectos = {}
    for f in sorted(glob.glob("prospectos/*.csv")):
        for p in cargar(f):
            if p.get("demo") and p.get("email") and p.get("estado", "demo") == "demo" and email_fiable(p):
                prospectos.setdefault(p["email"].strip().lower(), p)

    vivas = {}
    def demo_viva(url):
        # No se escribe a nadie cuya demo aún no esté publicada
        if a.simular: return True
        if url not in vivas:
            try:
                r = urllib.request.urlopen(urllib.request.Request(url, method="HEAD", headers=UA), timeout=15); vivas[url] = r.status == 200
            except Exception: vivas[url] = False
        return vivas[url]

    cola = []
    for mail, p in prospectos.items():
        if mail in excl or mail in resp: continue
        if mail not in ultimo and not demo_viva(p["demo"]): continue
        if mail not in ultimo and not a.simular and not dominio_recibe(mail.split("@")[1]):
            print(f"Sin servidor de correo, se salta: {mail}"); continue
        u = ultimo.get(mail)
        if not u: cola.append((1, p, None))
        elif int(u["paso"]) < 3 and (hoy - dt.date.fromisoformat(u["fecha"])).days >= ESPERA[int(u["paso"])]:
            cola.append((int(u["paso"]) + 1, p, u))
    cola.sort(key=lambda c: -c[0])  # primero los seguimientos
    # Calentamiento: buzones nuevos empiezan con 8/día y suben 4 por cada día laborable con envíos, hasta --por-buzon
    dias = {}
    for e in envios: dias.setdefault(e["buzon"], set()).add(e["fecha"])
    cuota = {b["usuario"]: min(a.por_buzon, 8 + 4 * len(dias.get(b["usuario"], ()))) for b in buzones}
    print("Cuota de hoy:", cuota)
    porusuario = {b["usuario"]: b for b in buzones}
    conexiones = {}; nuevos = []
    for paso, p, u in cola:
        usuario = u["buzon"] if u else max(cuota, key=cuota.get)  # el seguimiento sale del mismo buzón
        if cuota.get(usuario, 0) <= 0: continue
        b = porusuario[usuario]
        firma = (f"{b['nombre']}\nWebcita · webcita.com\n{postal or '[dirección postal]'}\n\n"
                 "Este es un mensaje comercial. Le escribimos porque su email aparece públicamente en la web de su negocio. "
                 "Si no quiere recibir más correos, responda \"baja\" y no volveremos a escribirle.")
        asunto, cuerpo = plantilla(paso, p, firma)
        if paso > 1 and not asunto.lower().startswith("re:"): asunto = "Re: " + plantilla(1, p, firma)[0]
        msg = EmailMessage(); msg["From"] = email.utils.formataddr((b["nombre"], usuario)); msg["To"] = p["email"]
        msg["Subject"] = asunto; msg["Date"] = email.utils.formatdate(localtime=True)
        mid = email.utils.make_msgid(domain=usuario.split("@")[1]); msg["Message-ID"] = mid
        if u: msg["In-Reply-To"] = msg["References"] = u["message_id"]
        msg["List-Unsubscribe"] = f"<mailto:{usuario}?subject=baja>"
        msg.set_content(cuerpo)
        if a.simular:
            print(f"--- [{usuario}] paso {paso} -> {p['email']}\nAsunto: {asunto}\n{cuerpo}\n")
        else:
            enviado = False
            for intento in (1, 2):
                # Zoho corta las conexiones inactivas durante las pausas entre envíos: si falla, se reconecta una vez
                try:
                    if usuario not in conexiones:
                        s = smtplib.SMTP_SSL(b["host"], int(b.get("puerto", 465)), context=ssl.create_default_context())
                        s.login(usuario, b["clave"]); conexiones[usuario] = s
                    conexiones[usuario].send_message(msg); enviado = True; break
                except smtplib.SMTPRecipientsRefused as e:
                    print(f"[aviso] destinatario rechazado {p['email']}: {e}", file=sys.stderr); enviado = None; break
                except (smtplib.SMTPServerDisconnected, ConnectionError, OSError) as e:
                    conexiones.pop(usuario, None)
                    if intento == 2: print(f"[aviso] envío a {p['email']}: {e}", file=sys.stderr)
                except Exception as e:
                    print(f"[aviso] envío a {p['email']}: {e}", file=sys.stderr); break
            if enviado is None: continue  # dirección inválida: se salta sin cortar el buzón
            if not enviado:
                cuota[usuario] = 0; continue
            time.sleep(random.uniform(45, 120))
        cuota[usuario] -= 1
        nuevos.append({"email": p["email"].lower(), "nombre": p["nombre"], "demo": p["demo"], "buzon": usuario,
                       "paso": paso, "fecha": hoy.isoformat(), "message_id": mid})
    for s in conexiones.values():
        try: s.quit()
        except Exception: pass
    if not a.simular and nuevos:
        nuevo = not os.path.exists(ENVIOS)
        with open(ENVIOS, "a", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=CAMPOS)
            if nuevo: w.writeheader()
            w.writerows(nuevos)
    print(f"{len(nuevos)} correos {'simulados' if a.simular else 'enviados'}; cola restante {len(cola) - len(nuevos)}")

if __name__ == "__main__":
    main()
