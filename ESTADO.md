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
