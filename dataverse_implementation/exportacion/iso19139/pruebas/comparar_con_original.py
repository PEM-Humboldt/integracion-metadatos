#!/usr/bin/env python3
"""Compara un registro ISO 19139 exportado desde Dataverse con el registro original de GeoNetwork.

Para cada variable de ``gn_variables.csv`` (copia de testGeonetwork/mapping/gn_variables.csv, 29/11/2026:
nombre de la variable y XPath completo desde gmd:MD_Metadata) lee los valores de los dos XML y escribe
una fila: ``igual`` / ``distinto`` / ``solo_original`` / ``solo_exportado`` / ``ninguno``. Los valores se
comparan como conjuntos, sin espacios sobrantes. La clasificación «pérdida esperada» (estado ``parcial``
o ``no aplica`` en ../mapa/mapa_exportacion_iso19139.csv) la hace el equipo: el script no la decide.

Uso: python3 comparar_con_original.py original.xml exportado.xml salida.csv
Requisito: lxml. Escrito el 29/11/2026.
"""
import csv, os, sys
from lxml import etree

NS = {"gmd": "http://www.isotc211.org/2005/gmd", "gco": "http://www.isotc211.org/2005/gco", "gml": "http://www.opengis.net/gml",
      "srv": "http://www.isotc211.org/2005/srv", "gmx": "http://www.isotc211.org/2005/gmx", "xlink": "http://www.w3.org/1999/xlink"}
VARS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gn_variables.csv")


def values(tree, path):
    try:
        res = tree.xpath("/" + path, namespaces=NS)
    except etree.XPathError:
        return None
    out = set()
    for r in res:
        text = r if isinstance(r, str) else r.xpath("string(.)")
        text = " ".join(str(text).split())
        if text:
            out.add(text)
    return out


def main(original, exported, out_csv):
    a, b = etree.parse(original), etree.parse(exported)
    rows = []
    for v in csv.DictReader(open(VARS, encoding="utf-8")):
        va, vb = values(a, v["full_path"]), values(b, v["full_path"])
        if va is None or vb is None:
            res = "xpath_no_valido"
        elif not va and not vb:
            res = "ninguno"
        elif va == vb:
            res = "igual"
        elif va and not vb:
            res = "solo_original"
        elif vb and not va:
            res = "solo_exportado"
        else:
            res = "distinto"
        rows.append({"variable": v["name"], "xpath": v["full_path"], "resultado": res,
                     "original": " || ".join(sorted(va or []))[:500], "exportado": " || ".join(sorted(vb or []))[:500]})
    with open(out_csv, "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, ["variable", "resultado", "original", "exportado", "xpath"])
        w.writeheader(); w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r["resultado"]] = counts.get(r["resultado"], 0) + 1
    print(out_csv, counts)


if __name__ == "__main__":
    main(*sys.argv[1:4])
