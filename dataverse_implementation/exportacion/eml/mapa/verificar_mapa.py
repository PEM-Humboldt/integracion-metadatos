#!/usr/bin/env python3
"""Comprueba mapa_exportacion_eml.csv contra los bloques de metadatos, la XSLT y el script de empaquetado (02/12/2026).

El mapa es un archivo que se mantiene a mano en este repositorio (ver mapa_exportacion_eml.md). Este script
comprueba que sigue de acuerdo con:

1. **los TSV de los bloques de este repositorio** (``dataverse_implementation/metadatablocks/``): cada campo de los
   bloques del mapa está en el mapa, no sobra ninguno, y ``parent``, ``fieldType``, ``allowmultiples`` y
   ``required`` son los del TSV;
2. **la XSLT** (``../transformer.xsl``) y **el script de empaquetado** (``../empaquetado/crear_dwca.py``):
   ``en_exportacion`` = ``eml.xml`` exactamente para los campos que la XSLT lee (nombres de campo en las expresiones
   XPath y en las plantillas de valor de atributo ``{…}``), ``informe`` para los que el script lee del bloque
   ``biologicalMetadata`` para su informe (``bio.get("<campo>")``) y la XSLT no, y ``no`` para los demás;
3. opcionalmente, **una instalación de Dataverse** (``--url``): los mismos campos y propiedades en los bloques
   instalados, leídos con ``GET /api/metadatablocks/<bloque>`` (llamada pública, de solo lectura).

Uso:
  python3 verificar_mapa.py                                 # TSV + XSLT
  python3 verificar_mapa.py --url http://dataverse.localhost   # además, la instalación
Sale con código 1 si encuentra alguna diferencia. Requiere lxml.
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.request

from lxml import etree

AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA = os.path.join(AQUI, "mapa_exportacion_eml.csv")
EMPAQUETADO = os.path.join(AQUI, "..", "empaquetado", "crear_dwca.py")
TSV_DIR = os.path.join(AQUI, "..", "..", "..", "metadatablocks")
XSLT = os.path.join(AQUI, "..", "transformer.xsl")
PROPS = ["parent", "fieldType", "allowmultiples", "required"]


def norm(prop, v):
    """Tipos de campo y valores lógicos sin mayúsculas; los nombres (parent) tal cual."""
    v = (v or "").strip()
    return v.lower() if prop == "fieldType" or v.upper() in ("TRUE", "FALSE") else v


def campos_tsv(bloque):
    out, sec, hdr = {}, None, None
    for line in open(os.path.join(TSV_DIR, f"{bloque}.tsv"), encoding="utf-8"):
        c = line.rstrip("\n").split("\t")
        if c[0].startswith("#"):
            sec, hdr = c[0], c
            continue
        if sec == "#datasetField" and len(c) > 1 and c[1]:
            d = dict(zip(hdr, c))
            out[d["name"]] = {p: norm(p, d.get(p)) for p in PROPS}
    return out


def campos_api(url, bloque):
    with urllib.request.urlopen(f"{url.rstrip('/')}/api/metadatablocks/{bloque}", timeout=60) as r:
        data = json.load(r)["data"]
    out = {}

    def add(f, parent):
        out[f["name"]] = {"parent": parent, "fieldType": norm("fieldType", f.get("type")),
                          "allowmultiples": norm("allowmultiples", str(f.get("multiple"))),
                          "required": norm("required", str(f["isRequired"])) if "isRequired" in f else None}
        for ch in (f.get("childFields") or {}).values():
            add(ch, f["name"])

    for f in data["fields"].values():
        add(f, "")
    return out


def campos_xslt(nombres):
    x = etree.parse(XSLT)
    exprs = []
    for e in x.iter():
        if not isinstance(e.tag, str):
            continue
        for k, v in e.attrib.items():
            if k in ("select", "test", "match", "use"):
                exprs.append(v)
            else:
                exprs += re.findall(r"\{([^}]*)\}", v)  # plantillas de valor de atributo
    texto = re.sub(r"'[^']*'|\"[^\"]*\"", " ", " ".join(exprs))  # sin literales de cadena
    fichas = set(re.findall(r"(?<![\$@\w:-])([A-Za-z_][\w-]*)", texto))
    return {n for n in nombres if n in fichas}


def comparar(nombre_fuente, ref, mapa_bloque, bloque, errores):
    for f in sorted(set(ref) - set(mapa_bloque)):
        errores.append(f"{bloque}.{f}: en {nombre_fuente}, falta en el mapa")
    for f in sorted(set(mapa_bloque) - set(ref)):
        errores.append(f"{bloque}.{f}: en el mapa, no en {nombre_fuente}")
    for f in sorted(set(ref) & set(mapa_bloque)):
        for p in PROPS:
            if ref[f].get(p) is not None and ref[f][p] != norm(p, mapa_bloque[f][p]):
                errores.append(f"{bloque}.{f}: {p} = {mapa_bloque[f][p]!r} en el mapa, {ref[f][p]!r} en {nombre_fuente}")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--url", help="URL de una instalación de Dataverse para comparar también con sus bloques")
    a = p.parse_args()

    filas = list(csv.DictReader(open(MAPA, encoding="utf-8")))
    bloques = list(dict.fromkeys(r["block"] for r in filas))
    mapa = {b: {r["field"]: r for r in filas if r["block"] == b} for b in bloques}
    errores = []

    for b in bloques:
        comparar("el TSV", campos_tsv(b), mapa[b], b, errores)
        if a.url:
            comparar(f"la instalación ({a.url})", campos_api(a.url, b), mapa[b], b, errores)

    leidos = campos_xslt({r["field"] for r in filas})
    informe = set(re.findall(r'bio\.get\("(\w+)"\)', open(EMPAQUETADO, encoding="utf-8").read()))
    for r in filas:
        esperado = "eml.xml" if r["field"] in leidos else ("informe" if r["field"] in informe else "no")
        if r["en_exportacion"] != esperado:
            errores.append(f"{r['block']}.{r['field']}: en_exportacion = {r['en_exportacion']!r}, según la XSLT y "
                           f"crear_dwca.py debería ser {esperado!r}")

    print(f"{len(filas)} filas, {len(bloques)} bloques ({', '.join(bloques)}); "
          f"comparado con el TSV{', la instalación' if a.url else ''}, la XSLT ({len(leidos)} campos leídos) "
          f"y crear_dwca.py ({len(informe - leidos)} campos para el informe)")
    for e in errores:
        print("  " + e)
    print("sin diferencias" if not errores else f"{len(errores)} diferencias")
    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
