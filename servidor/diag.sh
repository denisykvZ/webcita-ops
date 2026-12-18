#!/usr/bin/env bash
clear
sudo -u webcita ssh -v -o StrictHostKeyChecking=accept-new -T git@github.com 2>&1 | grep -iE "offering|authenticat|denied|server accepts|Hi |identity file" | head -12
echo "== https =="; git ls-remote https://github.com/denisykvZ/webcita-ops.git HEAD 2>&1 | head -2
