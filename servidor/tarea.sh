#!/usr/bin/env bash
# Ejecuta una tarea de Webcita. Uso: tarea.sh prospectar|enviar|desplegar|comprobar|actualizar
set -uo pipefail
cd ~/webcita-ops; set -a; . /etc/webcita/secretos.env; set +a
PY=~/venv/bin/python3; hoy=$(date +%F); export CLOUDFLARE_ACCOUNT_ID=aeb92bcbd64244417c7c0c4f95bf1d04
guardar() { git add -A prospectos demos registro 2>/dev/null; git commit -qm "$1" && git pull -q --rebase && git push -q; true; }
desplegar() {
  # Con la integración Git de Cloudflare Pages, el push ya publica; wrangler solo si hay token
  [ -n "${CLOUDFLARE_API_TOKEN:-}" ] || { echo "sin token: publica Cloudflare desde GitHub"; return 0; }
  for p in webcita:sitio webcita-demos:demos; do
    npx -y wrangler@4 pages deploy "${p#*:}" --project-name "${p%%:*}" --branch main --commit-dirty=true >/dev/null && echo "desplegado ${p%%:*}"
  done
}
case "$1" in
  actualizar) a=$(git rev-parse HEAD); git pull -q --rebase; [ "$a" != "$(git rev-parse HEAD)" ] && git diff --quiet "$a" HEAD -- sitio demos || { [ "$a" != "$(git rev-parse HEAD)" ] && desplegar; } ;;
  prospectar)
    git pull -q --rebase
    REL=$(curl -s "https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/?list-type=2&prefix=release/&delimiter=/" | grep -o "release/[0-9.-]*/" | sort | tail -1 | cut -d/ -f2)
    $PY scripts/overture.py --release "$REL" --salida /tmp/candidatos.csv || exit 1
    for c in "Houston" "San Antonio" "Dallas" "Fort Worth" "Austin" "El Paso" "Phoenix" "Los Angeles" "San Diego" "Miami" "Chicago" "Denver"; do
      slug=$(echo "$c" | tr '[:upper:] ' '[:lower:]-'); echo "$c|$slug"
    done | xargs -P 2 -I{} bash -c 'c="${1%%|*}"; s="${1##*|}"; timeout 40m '"$PY"' scripts/prospectar.py --ciudad "$c" --limite 300 --analizar 2500 --candidatos /tmp/candidatos.csv --salida "prospectos/'"$hoy"'-$s.csv"' _ {}
    $PY scripts/generar_demos.py prospectos/$hoy-*.csv || true
    guardar "Prospectos $hoy"; desplegar ;;
  enviar)
    # El resumen de cada ejecución queda en registro/envios-log/ para poder revisarlo desde GitHub
    git pull -q --rebase; mkdir -p registro/envios-log
    $PY scripts/enviar.py 2>&1 | tee "registro/envios-log/$hoy.txt"; guardar "Envíos $hoy" ;;
  desplegar) git pull -q --rebase; desplegar ;;
  comprobar)
    for u in https://webcita.com https://demos.webcita.com/; do echo "$u $(curl -s -o /dev/null -w '%{http_code}' -L -m 20 $u)"; done ;;
esac
