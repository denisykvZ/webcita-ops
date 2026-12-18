#!/usr/bin/env bash
# Instala Webcita en un servidor Ubuntu 24.04 limpio (Hetzner). Ejecutar como root:
#   curl -fsSL https://raw.githubusercontent.com/denisykvZ/webcita-ops/main/servidor/instalar.sh | bash
# (si el repo es privado, Claude te dará el comando equivalente)
set -euo pipefail
# 2 GB de swap: el servidor tiene 1 GB de RAM
[ -f /swapfile ] || { fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo "/swapfile none swap sw 0 0" >> /etc/fstab; }
apt-get update -q && DEBIAN_FRONTEND=noninteractive apt-get install -yq git python3-venv curl unattended-upgrades ufw
curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -yq nodejs
ufw default deny incoming; ufw allow OpenSSH; ufw --force enable
id webcita >/dev/null 2>&1 || useradd -m -s /bin/bash webcita
install -d -m 700 -o webcita /etc/webcita
touch /etc/webcita/secretos.env && chown webcita /etc/webcita/secretos.env && chmod 600 /etc/webcita/secretos.env
# Llave de despliegue para que el servidor pueda leer y escribir el repositorio
sudo -u webcita bash -c '[ -f ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N "" -f ~/.ssh/id_ed25519 -C webcita-servidor; ssh-keyscan github.com >> ~/.ssh/known_hosts 2>/dev/null'
cat > /usr/local/bin/webcita-secreto <<'X'
#!/usr/bin/env bash
# Uso: webcita-secreto NOMBRE   (pega el valor; no se muestra en pantalla)
set -e; n="$1"; read -rsp "Pega el valor de $n y pulsa Enter: " v; echo
f=/etc/webcita/secretos.env; grep -v "^$n=" "$f" > "$f.tmp" || true
printf '%s=%q\n' "$n" "$v" >> "$f.tmp"; cat "$f.tmp" > "$f"; rm -f "$f.tmp"; echo "Guardado $n."
X
chmod 755 /usr/local/bin/webcita-secreto
echo; echo "=== Llave pública del servidor (Claude la añade a GitHub) ==="; cat /home/webcita/.ssh/id_ed25519.pub ; cp /home/webcita/.ssh/id_ed25519.pub /etc/webcita-llave.pub; chmod 644 /etc/webcita-llave.pub
