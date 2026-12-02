#!/usr/bin/env python3
"""Compara un DwC-A rehecho desde Dataverse con el DwC-A original del IPT.

Comprueba: los mismos archivos de datos (eml.xml aparte); en meta.xml, para cada archivo, el mismo papel (núcleo o
extensión), el mismo rowType y el mismo término en cada índice; en los datos, las mismas filas (comparadas con un
resumen SHA-1 por fila, sin importar el orden). Escribe un CSV con una fila por comprobación.
Uso: python3 comparar_dwca.py original.zip rehecho.zip salida.csv      (requisito: solo la biblioteca estándar)
Escrito el 29/11/2026.
"""
import csv, hashlib, sys, zipfile
import xml.etree.ElementTree as ET

NS = "{http://rs.tdwg.org/dwc/text/}"


def describe(z):
    root = ET.fromstring(z.read("meta.xml"))
    res = {}
    for el in root:
        role = el.tag.replace(NS, "")
        if role not in ("core", "extension"):
            continue
        loc = el.find(f"{NS}files/{NS}location").text.strip()
        fields = {int(f.get("index")): f.get("term") for f in el.findall(f"{NS}field") if f.get("index") is not None}
        res[loc] = {"role": role, "rowType": el.get("rowType"), "fields": fields,
                    "header": int(el.get("ignoreHeaderLines", "0"))}
    return res


def rows(z, loc, header):
    lines = [l for l in z.read(loc).decode("utf-8-sig").split("\n") if l.strip() != ""]
    return lines[:header], sorted(hashlib.sha1(l.rstrip("\r").encode()).hexdigest() for l in lines[header:])


def main(orig, new, out):
    a, b = zipfile.ZipFile(orig), zipfile.ZipFile(new)
    da, db = describe(a), describe(b)
    res = []
    add = lambda check, ok, detail="": res.append({"comprobacion": check, "resultado": "igual" if ok else "distinto", "detalle": detail})
    add("archivos de datos", set(da) == set(db), f"original: {sorted(da)}; rehecho: {sorted(db)}")
    for loc in sorted(set(da) & set(db)):
        x, y = da[loc], db[loc]
        add(f"{loc}: papel", x["role"] == y["role"], f"{x['role']} / {y['role']}")
        add(f"{loc}: rowType", x["rowType"] == y["rowType"], f"{x['rowType']} / {y['rowType']}")
        diff = [f"{i}: {x['fields'].get(i)} / {y['fields'].get(i)}" for i in sorted(set(x["fields"]) | set(y["fields"]))
                if x["fields"].get(i) != y["fields"].get(i)]
        add(f"{loc}: términos por índice", not diff, "; ".join(diff))
        ha, ra = rows(a, loc, x["header"])
        hb, rb = rows(b, loc, y["header"])
        add(f"{loc}: filas de datos", ra == rb, f"{len(ra)} / {len(rb)} filas")
    with open(out, "w", newline="", encoding="utf-8") as fo:
        w = csv.DictWriter(fo, ["comprobacion", "resultado", "detalle"]); w.writeheader(); w.writerows(res)
    print(out, {k: sum(1 for r in res if r["resultado"] == k) for k in ("igual", "distinto")})


if __name__ == "__main__":
    main(*sys.argv[1:4])
