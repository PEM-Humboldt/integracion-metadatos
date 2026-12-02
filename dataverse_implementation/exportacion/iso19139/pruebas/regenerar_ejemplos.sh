#!/usr/bin/env bash
# Regenera las salidas de los ejemplos a partir de sus entradas (02/12/2026).
#
# Para cada ejemplo de ../ejemplos/<n>_<tipo>/: aplica transformer.xsl con el script de respaldo
# (misma conversión previa que el exporter-transformer) y escribe entrada_xslt.xml y salida_iso19139.xml;
# luego compara la salida con el XML original de GeoNetwork (comparacion.csv).
# Ejecutar después de cambiar transformer.xsl o las entradas, y revisar el diff de las salidas.
#
# Uso: bash pruebas/regenerar_ejemplos.sh   (desde la carpeta del exportador; requiere Python 3.9+ y lxml)
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for d in ejemplos/*/; do
  n=$(basename "$d")
  python3 respaldo/exportar_iso19139.py --json "$d/dataverse_json_simulado.json" --salida "$tmp/$n" --entrada-xml >/dev/null
  salida=$(ls "$tmp/$n"/*.xml | grep -v '\.entrada\.xml$')
  cp "$salida" "$d/salida_iso19139.xml"
  cp "$tmp/$n"/*.entrada.xml "$d/entrada_xslt.xml"
  python3 pruebas/comparar_con_original.py "$d"/original_geonetwork_*.xml "$d/salida_iso19139.xml" "$d/comparacion.csv"
done
