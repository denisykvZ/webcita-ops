# Cuentas, dominios y servicios

Todos a nombre o bajo control de Denis. Sin credenciales en este archivo.

| Fecha | Servicio | Uso | Titular | Coste |
| --- | --- | --- | --- | --- |
| 2026-12-17 | GitHub (denisykvZ) | Código y automatización | Denis | 0 € |
| 2026-12-17 | Cloudflare (cuenta aeb92bcb…) | Registrador, DNS, Pages, Workers | Denis | 0 € |
| 2026-12-17 | Token API Cloudflare `webcita-claude` | Automatización (DNS edit, Zone read, Pages/Workers edit) | Denis; guardado solo como secreto cifrado de GitHub Actions `CLOUDFLARE_API_TOKEN` | 0 € |
| 2026-12-17 | Claude in Chrome | Control del navegador de Denis | Denis | 0 € |
| 2026-12-17 | Dominios webcita.com, holawebcita.com, tuwebcita.com | Marca y envío | Denis (Cloudflare Registrar, renovación automática) | 33,51 $ |
| 2026-12-17 | Cloudflare Pages: proyectos `webcita` y `webcita-demos` | Web de la marca y demos | Denis | 0 € |
| 2026-12-17 | Cloudflare Email Routing: hola@webcita.com → Gmail de Denis | Correo entrante | Denis | 0 € |

## Hetzner (18/12/2026)
- Cuenta de Denis (email y contraseña suyos). Verificada con saldo prepago.
- Servidor `webcita`: CPX02, Ubuntu, Helsinki, IP 2.29.206.143. 6,64 €/mes. Sustituye a GitHub Actions (desactivado por GitHub en la cuenta de Denis el 17/12).
- Contraseña root: solo Denis. La primera se expuso en el chat y se cambia en el primer acceso.
- Secretos del servidor en /etc/webcita/secretos.env (600), se introducen con `webcita-secreto NOMBRE`.
- 18/12 17:30: servidor conectado a GitHub con llave de despliegue "servidor-hetzner" (lectura/escritura, solo este repo). Temporizadores activos: actualizar (15 min), comprobar (diario 07:00 UTC), prospectar (lunes 06:05 UTC), enviar (L-V 14:17 UTC).
- Publicación en Cloudflare desde el servidor: pendiente (falta token en el servidor o integración Git de Pages).

## Cloudflare Pages (18/12)
- webcita-demos-git: conectado a GitHub denisykvZ/webcita-ops (rama main, build `bash scripts/publicar.sh`, salida `publico`). Sirve webcita.com, www.webcita.com y demos.webcita.com. Cada push publica solo.
- webcita y webcita-demos (antiguos, subida directa): sin dominio, se pueden borrar.
- Zoho: equipo@holawebcita.com (admin) y equipo@tuwebcita.com, IMAP activado en ambos.

## Stripe (18/12)
- Cuenta de Denis. Activación real (datos personales, banco) pendiente hasta alta de autónomo.
- Entorno de prueba acct_1UnQmnRcozVsqSYp: producto "Webcita - web bilingüe" (prod_VplKc2PnoK6MLH), 39 USD/mes y 390 USD/año.
- Enlaces de prueba: mensual https://buy.stripe.com/test_9B64gB88RdwObAc70c0Ba00 · anual https://buy.stripe.com/test_28E14p74NeAS0VyfwI0Ba01
- Al activar: copiar producto al modo real y crear los enlaces reales.
