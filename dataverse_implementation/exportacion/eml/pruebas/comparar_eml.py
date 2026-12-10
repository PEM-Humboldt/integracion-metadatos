#!/usr/bin/env python3
"""Compara el EML exportado desde Dataverse con el eml-<v>.xml original del IPT, ruta por ruta.

Las rutas son las de la columna eml_source de crosswalk_eml.csv (copia de testCeiba/mapping/crosswalk.csv,
columnas block, field, eml_source, export_eml; 29/11/2026), relativas a eml:eml. Para cada ruta se comparan los
conjuntos de valores (texto sin espacios sobrantes): igual / distinto / solo_original / solo_exportado / ninguno.
La columna export_eml indica si una diferencia es esperada (parcial, regenerado por el IPT, no aplica): la
clasificación final la hace el equipo.
Uso: python3 comparar_eml.py original.xml exportado.xml salida.csv      (requisito: lxml)
Escrito el 29/11/2026.
"""
import csv, os, sys
from lxml import etree

CROSSWALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crosswalk_eml.csv")


def values(root, path):
    if path.startswith("@"):
        v = root.get(path[1:]); return {v} if v else set()
    parts = path.split("/")
    attr = parts[-1][1:] if parts[-1].startswith("@") else None
    nodes = [root]
    for p in (parts[:-1] if attr else parts):
        nodes = [c for n in nodes for c in n if isinstance(c.tag, str) and etree.QName(c).localname == p]
    out = set()
    for n in nodes:
        t = n.get(attr) if attr else " ".join("".join(n.itertext()).split())
        if t:
            out.add(t)
    return out


def main(orig, new, out):
    a, b = etree.parse(orig).getroot(), etree.parse(new).getroot()
    rows, seen = [], set()
    for x in csv.DictReader(open(CROSSWALK, encoding="utf-8")):
        for path in [p.strip() for p in x["eml_source"].split("\n") if p.strip()]:
            if (path, x["field"]) in seen:
                continue
            seen.add((path, x["field"]))
            va, vb = values(a, path), values(b, path)
            res = ("ninguno" if not va and not vb else "igual" if va == vb else "solo_original" if not vb
                   else "solo_exportado" if not va else "distinto")
            rows.append({"campo": f"{x['block']}/{x['field']}", "ruta_eml": path, "export_eml": x["export_eml"], "resultado": res,
                         "original": " || ".join(sorted(va))[:400], "exportado": " || ".join(sorted(vb))[:400]})
    with open(out, "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, ["campo", "ruta_eml", "export_eml", "resultado", "original", "exportado"]); w.writeheader(); w.writerows(rows)
    counts = {}
    for r in rows:
        counts[r["resultado"]] = counts.get(r["resultado"], 0) + 1
    print(out, counts)


if __name__ == "__main__":
    main(*sys.argv[1:4])
