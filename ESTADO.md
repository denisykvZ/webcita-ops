# Estado del proyecto

Actualizado: 2026-12-17

## Fase
Días 1–3 del plan de 30 días: marca e infraestructura.

## Hecho
- Investigación y elección de negocio (ver informe).
- Plan aprobado por Denis el 2026-12-17.
- Repositorio webcita-ops conectado; carpeta de trabajo en el Escritorio: Webcita.
- Cuenta de Cloudflare creada; token de API creado y guardado como secreto de GitHub Actions (verificado con el workflow `Comprobar Cloudflare`).

## Bloqueos (esperando a Denis)
- Crear cuenta de Stripe.

## Hecho hoy (tarde)
- Dominios comprados (33,51 $).
- Web de la marca publicada en webcita.pages.dev (dominio webcita.com en activación) con despliegue automático desde `sitio/`.
- Demos en webcita-demos.pages.dev / demos.webcita.com desde `demos/`.
- hola@webcita.com reenvía al Gmail de Denis.

## Próximas acciones
1. Marca elegida: Webcita. Dominios libres comprobados.
2. Tras el pago: activar zonas, Email Routing y proyecto de Pages para las demos.
3. Crear buzones Zoho y registros SPF/DKIM/DMARC.
4. Plantilla base de web bilingüe y motor de prospectos.

## 17/12/2026 tarde
- Motor de prospectos: fuente cambiada de OpenStreetMap (casi vacío) a **Overture Maps Places** (abierto, gratis, ~480.000 negocios de los sectores con web en 12 áreas metropolitanas).
- Filtros de calidad: la web debe ser del propio negocio, sin dominios aparcados, sin redes sociales/PDF/plataformas, sin cadenas ni concesionarios, solo EE. UU., y la web NO debe estar adaptada al móvil (argumento principal de venta).
- Resultado primera tanda: **94 prospectos cualificados con demo** en demos.webcita.com. Cron semanal (lunes) saca una muestra nueva sin repetir.
- Envío de correo listo (scripts/enviar.py + plantillas/ + cron laborables). Inactivo hasta tener secretos BUZONES y DIRECCION_POSTAL.
- Pendiente de Denis: buzones Zoho (Mail Lite, ~24 $/año para 2), dirección postal (tarjeta enviada), cuenta Stripe.

## 18/12/2026
- GitHub desactivó Actions en la cuenta de Denis ("GitHub Actions is currently disabled for your account"). Sin correo explicativo. Todo lo automático pasa a un servidor Hetzner.
- Servidor `webcita` creado (CPX02, Helsinki, 2.29.206.143, 6,64 €/mes). Instalador ejecutado por cloud-init.
- Pendiente con Denis: resetear contraseña root (se expuso en el chat) y entrar en consola; añadir llave del servidor a GitHub; token Cloudflare nuevo en el servidor; Zoho; Stripe; dirección postal; repo privado (pendiente de su sí).
- Nuevo: scripts/alta_cliente.py (demo -> web definitiva en Pages con dominio del cliente).
- Prospectos limpios: 91 con demo.

## 18/12 tarde
- Zoho Mail Lite (21,60 €/año): equipo@holawebcita.com y equipo@tuwebcita.com, ambos dominios verificados (SPF, DKIM, DMARC).
- Servidor: CLAVEHOLA, CLAVETU (contraseñas de aplicación) y POSTAL guardadas en /etc/webcita/secretos.env. SMTP e IMAP probados OK en los dos buzones.
- enviar.py: calentamiento 8/día por buzón +4 por día con envíos (máx. 40); solo escribe si la demo responde 200.
- webcita.com y demos.webcita.com responden 200 desde el servidor.
- Gastado 77,60 € de 250 €. Recurrente: servidor 6,64 €/mes (del saldo prepago).
- Demos: publicación automática con Cloudflare Pages conectado a GitHub (webcita-demos-git → demos.webcita.com).
- Pendiente: Stripe.
- 18/12 noche: rediseño de webcita.com (ejemplos, precio, garantía, preguntas) y de la plantilla de demos. Un solo proyecto Pages (webcita-demos-git, build `scripts/publicar.sh` → `publico/`) sirve webcita.com y demos.webcita.com.

## 20/12/2026: demos de mejor calidad
- Plantilla nueva (webs/generar.py): foto de cabecera a pantalla completa con el nombre del negocio, servicios con foto, galería, enlace a reseñas de Google, mapa y llamada final. Fotos libres de Unsplash alojadas en `webs/fotos/` y publicadas en `/_f/`.
- 27 tipos de negocio (webs/tipos.py) detectados por el nombre: taquería, mariscos, cafetería, barbería, llantas, yonke, techos, cercas… cada uno con sus textos, servicios, colores y fotos.
- Filtro de prospectos (scripts/revisar.py), aplicado también en cada tanda nueva: fuera los que no tienen web propia (Booksy, LinkedIn…), la web es de otro negocio, están en México, o son seguros/ingenierías/galerías/clínicas. 31 descartados (incluidos 2 duplicados); quedan **60 demos buenas**.
- La barra de la demo avisa de que fotos y textos son de muestra y que la versión final lleva los suyos.
- Siguiente mejora posible: sacar fotos, horario y servicios reales de la web actual de cada negocio desde el servidor.
