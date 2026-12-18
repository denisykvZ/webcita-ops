#!/usr/bin/env bash
# Prueba el acceso SMTP e IMAP de los dos buzones sin mostrar las claves.
set -a; . /etc/webcita/secretos.env; set +a
python3 - <<'P'
import os, smtplib, imaplib, ssl
for var, u in (("CLAVEHOLA", "equipo@holawebcita.com"), ("CLAVETU", "equipo@tuwebcita.com")):
    c = os.environ.get(var, "")
    print(f"{var}: {'definida' if c else 'FALTA'} ({len(c)} caracteres)")
    if not c: continue
    try:
        s = smtplib.SMTP_SSL("smtppro.zoho.eu", 465, context=ssl.create_default_context(), timeout=20); s.login(u, c); s.quit(); print(f"  SMTP {u}: OK")
    except Exception as e: print(f"  SMTP {u}: ERROR {type(e).__name__} {str(e)[:120]}")
    try:
        m = imaplib.IMAP4_SSL("imappro.zoho.eu", timeout=20); m.login(u, c); m.logout(); print(f"  IMAP {u}: OK")
    except Exception as e: print(f"  IMAP {u}: ERROR {type(e).__name__} {str(e)[:120]}")
P
