#!/usr/bin/env bash
# Diagnóstico del acceso del servidor a GitHub (sin caracteres especiales al teclear en la consola)
clear
echo "== llave real =="; cat /home/webcita/.ssh/id_ed25519.pub
od -An -tx1 -v /home/webcita/.ssh/id_ed25519.pub
echo "== iguales? =="; cmp /etc/webcita-llave.pub /home/webcita/.ssh/id_ed25519.pub && echo SI
echo "== prueba github =="; sudo -u webcita ssh -o StrictHostKeyChecking=accept-new -T git@github.com 2>&1 | head -3
