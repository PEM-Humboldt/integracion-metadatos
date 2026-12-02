#!/usr/bin/env python3
"""Reemplaza los datos personales de los ejemplos por valores ficticios (02/12/2026).

Los ejemplos (``../ejemplos/<n>_<tipo>/``) vienen de registros públicos de GeoNetwork, pero el repositorio es
público: los nombres y correos de las personas de contacto no se publican aquí. El script trabaja sobre las
**entradas** de cada ejemplo (``original_geonetwork_*.xml`` y ``dataverse_json_simulado.json``); las salidas
(``entrada_xslt.xml``, ``salida_iso19139.xml``, ``comparacion.csv``) se regeneran después con
``regenerar_ejemplos.sh``, nunca se editan a mano.

- **Personas**: se toman de ``gmd:individualName`` (XML) y de los campos de nombre de personas del JSON
  (``authorName``, ``datasetContactName``, ``producerName``, ``contributorName``, ``distributorName``,
  ``contractorName``). Una cadena con varias personas («A - B», «A; B») se separa. Las variantes de una misma
  persona («Nombre Apellido», «Apellido, Nombre», con o sin guion) se agrupan y reciben **el mismo nombre
  ficticio** en todos los archivos («Pérez, Pepito» o «Pepito Pérez», según la forma de la variante).
  Se excluyen las organizaciones y los cargos (palabras como «Instituto», «Municipio», «Administrador»…).
- **Correos**: cada dirección distinta pasa a ``exampleN@providor.example`` (``.example`` es un dominio
  reservado que no puede existir). Se conservan las direcciones de ``CONSERVAR``: el buzón institucional
  genérico, que no es de una persona (la migración lo usa como contacto de los registros sin correo).
- **ORCID**: cualquier ORCID pasa a ``0000-0002-1825-0097``, el iD ficticio que documenta ORCID.
- **Se conservan**: organizaciones, direcciones postales y teléfono del Instituto, identificadores ROR,
  UUID de GeoNetwork, títulos y demás contenido.

El reemplazo es textual (en todo el archivo), así que alcanza también los nombres repetidos en textos libres
(créditos, resúmenes). Lo que el script no puede reconocer (una persona citada solo en un texto libre, un
apellido suelto) se busca después con ``--lista-real``: la lista de los valores reales, que se guarda **fuera
del repositorio** y sirve para comprobar que no queda ninguno (``grep -rFf``).

El script no vuelve a tocar un valor ficticio, así que se puede ejecutar dos veces sin cambiar nada.

Uso: python3 anonimizar_ejemplos.py carpeta_ejemplos [--lista-real /fuera/del/repo/valores_reales.txt]
Requisito: lxml.
"""
import argparse
import glob
import json
import os
import re
import unicodedata

from lxml import etree

GMD = "{http://www.isotc211.org/2005/gmd}"
CAMPOS_PERSONA = {"authorName", "datasetContactName", "producerName", "contributorName", "distributorName", "contractorName"}
NO_PERSONA = re.compile(r"(?i)\b(instituto|institute|universidad|fundaci|ministerio|corporaci|municipio|alcald|gobernaci|"
                        r"departamento|grupo|programa|laborator|centro|sistema|servicio|administrador|coordinador|oficina|"
                        r"direcci|unidad|comit|proyecto|red|asociaci|parques|humboldt|colombia)")
CONSERVAR = {"i2d@humboldt.org.co"}  # buzón institucional genérico (regla de contacto de la migración)
FICTICIOS = [("Pepito", "Pérez"), ("Fulanita", "Gómez"), ("Mengano", "Fernández"), ("Zutanita", "Martínez"),
             ("Perencejo", "López"), ("Juanita", "Sánchez"), ("Sutano", "Ortiz"), ("Mariquita", "Herrera"),
             ("Panchito", "Vargas"), ("Rosita", "Castro"), ("Pedrito", "Mendoza"), ("Lolita", "Suárez")]
DOMINIO = "providor.example"
ORCID_FICTICIO = "0000-0002-1825-0097"
RE_CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RE_ORCID = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
AVISO = "<!-- Datos personales reemplazados por valores ficticios (pruebas/anonimizar_ejemplos.py) -->"


def fichas(texto):
    """Palabras de un nombre, sin tildes ni mayúsculas; «Apellido, Nombre» se lee como «Nombre Apellido»."""
    if "," in texto:
        ap, _, no = texto.partition(",")
        texto = f"{no} {ap}"
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return frozenset(w for w in re.split(r"[\s\-.]+", t) if w)


def es_ficticio(texto):
    f = fichas(texto)
    return any(f <= {n.lower(), unicodedata.normalize("NFKD", a).encode("ascii", "ignore").decode().lower()} for n, a in FICTICIOS)


def personas_de(valor):
    for parte in re.split(r"\s+-\s+|;", valor):
        parte = " ".join(parte.split())
        if parte and not NO_PERSONA.search(parte) and not es_ficticio(parte) and not RE_CORREO.search(parte):
            yield parte


def recoger(carpeta):
    variantes, correos = [], []
    for d in sorted(glob.glob(os.path.join(carpeta, "*", ""))):
        for x in sorted(glob.glob(os.path.join(d, "original_geonetwork_*.xml"))):
            for e in etree.parse(x).iter(GMD + "individualName"):
                variantes += personas_de(e.xpath("string(.)"))
        j = os.path.join(d, "dataverse_json_simulado.json")
        if os.path.exists(j):
            def walk(o):
                if isinstance(o, dict):
                    if o.get("typeName") in CAMPOS_PERSONA and isinstance(o.get("value"), str):
                        variantes.extend(personas_de(o["value"]))
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(json.load(open(j, encoding="utf-8")))
        for f in archivos(d):
            correos += RE_CORREO.findall(open(f, encoding="utf-8").read())
    return list(dict.fromkeys(variantes)), [c for c in dict.fromkeys(correos)
                                             if c.lower() not in CONSERVAR and not c.lower().endswith("@" + DOMINIO)]


def agrupar(variantes):
    """Variantes de una misma persona: una incluida en la otra o con dos palabras en común."""
    grupos = []
    for v in variantes:
        f = fichas(v)
        for g in grupos:
            if any(f <= h or h <= f or len(f & h) >= 2 for h in g["fichas"]):
                g["variantes"].append(v); g["fichas"].append(f); break
        else:
            grupos.append({"variantes": [v], "fichas": [f]})
    return grupos


def archivos(d):
    return sorted(glob.glob(os.path.join(d, "original_geonetwork_*.xml")) + glob.glob(os.path.join(d, "dataverse_json_simulado.json")))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("carpeta_ejemplos")
    p.add_argument("--lista-real", help="archivo (fuera del repositorio) donde escribir los valores reales reemplazados")
    a = p.parse_args()

    variantes, correos = recoger(a.carpeta_ejemplos)
    grupos = agrupar(variantes)
    if len(grupos) > len(FICTICIOS):
        raise SystemExit(f"{len(grupos)} personas y solo {len(FICTICIOS)} nombres ficticios: ampliar FICTICIOS")
    reemplazos = {}
    for g, (nombre, apellido) in zip(grupos, FICTICIOS):
        for v in g["variantes"]:
            nuevo = f"{apellido}, {nombre}" if "," in v else f"{nombre} {apellido}"
            reemplazos[v] = nuevo
            reemplazos[v.upper()] = nuevo.upper()
    for i, c in enumerate(correos, 1):
        reemplazos[c] = f"example{i}@{DOMINIO}"
    orden = sorted(reemplazos, key=len, reverse=True)  # las cadenas largas primero
    patron = re.compile("|".join(re.escape(k) for k in orden)) if orden else None

    n_archivos = 0
    orcids = set()
    for d in sorted(glob.glob(os.path.join(a.carpeta_ejemplos, "*", ""))):
        for f in archivos(d):
            texto = open(f, encoding="utf-8").read()
            nuevo = patron.sub(lambda m: reemplazos[m.group(0)], texto) if patron else texto
            orcids |= {o for o in RE_ORCID.findall(nuevo) if o != ORCID_FICTICIO}
            nuevo = RE_ORCID.sub(ORCID_FICTICIO, nuevo)
            if f.endswith(".xml") and AVISO not in nuevo:
                nuevo = re.sub(r"^(<\?xml[^>]*\?>\s*)?", lambda m: (m.group(0) or "") + AVISO + "\n", nuevo, count=1)
            if nuevo != texto:
                open(f, "w", encoding="utf-8").write(nuevo)
                n_archivos += 1

    if a.lista_real:
        reales = set(variantes) | set(correos) | orcids
        for g in grupos:  # palabras sueltas de los nombres, para buscar menciones parciales
            for f in g["fichas"]:
                reales |= {w for w in f if len(w) >= 4}
        with open(a.lista_real, "w", encoding="utf-8") as fo:
            fo.write("\n".join(sorted(reales)) + "\n")
    print(f"{len(grupos)} personas ({len(variantes)} variantes), {len(correos)} correos, {len(orcids)} ORCID; "
          f"{n_archivos} archivos modificados")


if __name__ == "__main__":
    main()
