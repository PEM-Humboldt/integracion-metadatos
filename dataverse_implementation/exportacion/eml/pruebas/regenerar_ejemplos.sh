#!/usr/bin/env bash
# Regenera las salidas de los ejemplos a partir de sus entradas (02/12/2026).
#
# Para cada ejemplo de ../ejemplos/<n>_<tipo>/: crea el DwC-A con empaquetado/crear_dwca.py a partir de
# dataverse/ (dataverse_json simulado + archivos), copia su eml.xml y su meta.xml en salida/ para leerlos sin
# descomprimir, y lo compara con el DwC-A y el EML originales del IPT (comparacion_dwca.csv, comparacion_eml.csv).
# Ejecutar después de cambiar transformer.xsl, crear_dwca.py o las entradas, y revisar el diff de las salidas.
#
# Uso: bash pruebas/regenerar_ejemplos.sh   (desde cualquier carpeta; requiere Python 3.9+ y lxml)
set -euo pipefail
cd "$(dirname "$0")/.."
for d in ejemplos/*/; do
  d=${d%/}
  python3 empaquetado/crear_dwca.py --json "$d/dataverse/dataverse_json_simulado.json" --archivos "$d/dataverse/archivos" \
    --salida "$d/salida/dwca.zip" --informe "$d/salida/informe.json" >/dev/null
  python3 - "$d/salida" <<'PY'
import sys, zipfile
d = sys.argv[1]
with zipfile.ZipFile(f"{d}/dwca.zip") as z:
    for n in ("eml.xml", "meta.xml"):
        open(f"{d}/{n}", "wb").write(z.read(n))
PY
  python3 pruebas/comparar_dwca.py "$d"/original/dwca-*.zip "$d/salida/dwca.zip" "$d/salida/comparacion_dwca.csv"
  python3 pruebas/comparar_eml.py "$d"/original/eml-*.xml "$d/salida/eml.xml" "$d/salida/comparacion_eml.csv"
done
