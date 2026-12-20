#!/usr/bin/env bash
# Build de Cloudflare Pages: una sola carpeta con las demos y, encima, la web principal.
# webcita.com y demos.webcita.com sirven el mismo proyecto (webcita-demos-git).
set -e
rm -rf publico && mkdir publico
cp -r demos/. publico/
cp -r sitio/. publico/
mkdir -p publico/_f && cp webs/fotos/*.jpg publico/_f/
echo "publico: $(ls publico | wc -l) entradas"
