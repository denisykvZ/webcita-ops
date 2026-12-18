#!/usr/bin/env bash
# Segunda fase, tras añadir la llave a GitHub. Ejecutar como root.
set -euo pipefail
sudo -u webcita bash -c 'cd ~ && ([ -d webcita-ops ] || git clone -q git@github.com:denisykvZ/webcita-ops.git) && cd webcita-ops && git pull -q &&
  python3 -m venv ~/venv && ~/venv/bin/pip install -q duckdb && git config user.name "Webcita servidor" && git config user.email "noreply@anthropic.com"'
cp /home/webcita/webcita-ops/servidor/systemd/* /etc/systemd/system/
systemctl daemon-reload
for t in webcita-prospectar webcita-enviar webcita-comprobar webcita-actualizar; do systemctl enable --now $t.timer; done
systemctl list-timers 'webcita-*'
