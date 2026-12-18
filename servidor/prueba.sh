#!/usr/bin/env bash
# Comprueba que el servidor puede leer y escribir en GitHub
clear
sudo -u webcita bash -c 'cd ~/webcita-ops && git pull -q --rebase && date -u "+%F %T UTC servidor activo" > registro/servidor.txt && git add registro/servidor.txt && git commit -qm "Servidor: latido" && git push -q && echo PUSH-OK; git log --oneline -1'
systemctl list-timers "webcita-*" --no-pager
