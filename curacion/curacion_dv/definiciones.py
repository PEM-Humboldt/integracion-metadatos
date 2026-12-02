"""Lectura de las definiciones de los bloques de metadatos de Dataverse (archivos .tsv y _es.properties)."""

import csv
import re
from pathlib import Path


def leer_properties(ruta):
    """Lee un archivo .properties (claves y valores, con los escapes \\uXXXX de Java)."""
    valores = {}
    if not Path(ruta).exists():
        return valores
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.lstrip().startswith(("#", "!")) or "=" not in linea:
            continue
        clave_, valor = linea.split("=", 1)
        valor = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), valor)
        valor = valor.replace("\\n", "\n").replace("\\:", ":").replace("\\=", "=").replace("\\ ", " ")
        valores[clave_.strip()] = valor.strip()
    return valores


def leer_bloques(carpeta, bloques):
    """Campos de los bloques: nombre del campo -> diccionario con su definición.

    Claves de cada campo: block, name, parent, title, label (etiqueta en español), description (descripción en
    español), field_type (text, textbox, date, url, email, float, int, none…), multiple, required, vocabulary
    (conjunto de valores, o None si el campo no tiene vocabulario controlado), display_order.
    """
    campos = {}
    for bloque in bloques:
        tsv = Path(carpeta) / f"{bloque}.tsv"
        etiquetas = leer_properties(Path(carpeta) / f"{bloque}_es.properties")
        seccion = None
        filas = csv.reader(tsv.read_text(encoding="utf-8").splitlines(), delimiter="\t")
        for fila in filas:
            if not fila:
                continue
            if fila[0].startswith("#"):
                seccion = fila[0]
                cabecera = fila
                continue
            if seccion == "#datasetField":
                d = dict(zip(cabecera[1:], fila[1:]))
                nombre = d["name"]
                campos[nombre] = {
                    "block": bloque,
                    "name": nombre,
                    "parent": d.get("parent", ""),
                    "title": d.get("title", ""),
                    "label": etiquetas.get(f"datasetfieldtype.{nombre}.title", d.get("title", "")),
                    "description": etiquetas.get(f"datasetfieldtype.{nombre}.description", d.get("description", "")),
                    "field_type": d.get("fieldType", ""),
                    "multiple": d.get("allowmultiples", "").upper() == "TRUE",
                    "required": d.get("required", "").upper() == "TRUE",
                    "vocabulary": set() if d.get("allowControlledVocabulary", "").upper() == "TRUE" else None,
                    "display_order": int(d.get("displayOrder") or 0),
                }
            elif seccion == "#controlledVocabulary":
                d = dict(zip(cabecera[1:], fila[1:]))
                campo = campos.get(d.get("DatasetField"))
                if campo is not None and campo["vocabulary"] is not None:
                    campo["vocabulary"].add(d.get("Value"))
    return campos


def ruta_campo(definicion):
    """Ruta de un campo en la forma bloque/padre/campo (o bloque/campo si no tiene padre)."""
    if definicion["parent"]:
        return f"{definicion['block']}/{definicion['parent']}/{definicion['name']}"
    return f"{definicion['block']}/{definicion['name']}"
