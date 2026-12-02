#!/usr/bin/env python3
"""Exportación ISO 19139 desde Dataverse sin instalar nada en Dataverse (opción de respaldo).

Aplica la misma XSLT que el exportador interno (``../transformer.xsl``) a la
exportación ``dataverse_json`` de cada dataset. Reproduce en Python las dos conversiones que hace
el exporter-transformer de GDCC antes de la XSLT, para que la salida sea la misma en los dos modos:

1. ``map_metadata_fields.js``: ``datasetVersion.metadataBlocks`` pasa de la forma nativa
   (``{"citation": {"fields": [{"typeName": "title", "value": ...}]}}``) a la forma simple
   (``{"citation": {"title": ...}}``): cada campo por su nombre, los hijos de los compuestos
   también, los campos múltiples como listas;
2. JSON → XML: raíz ``<root>``, un elemento por clave, una lista = el elemento repetido una vez por
   valor, sin atributos; en los valores se escapan ``< > " ' &``.

Uso:

  # en línea: todos los datasets publicados de una colección
  python3 exportar_iso19139.py --url https://datos.example.org --coleccion geog --salida iso/
  # con token (también borradores): variable DATAVERSE_API_TOKEN, nunca en la línea de órdenes
  # sin conexión: un archivo dataverse_json ya descargado
  python3 exportar_iso19139.py --json dataset.json --salida iso/
  # validar contra el XSD de ISO 19139 (gmd.xsd local, por ejemplo del plugin iso19139 de GeoNetwork)
  python3 exportar_iso19139.py --json dataset.json --salida iso/ --xsd schemas/gmd/gmd.xsd

Requisitos: Python 3.9+ y ``lxml``. Escrito el 29/11/2026; sin probar
contra una instancia (el modo ``--json`` sí se probó con los ejemplos de ``../ejemplos/``).
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from lxml import etree

XSLT_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "transformer.xsl")


# --- 1. equivalente de map_metadata_fields.js -------------------------------------------------

def map_sub_field(value, multiple):
    """Mismo comportamiento que ``mapSubField`` del exporter-transformer."""
    if isinstance(value, str):
        return value
    items = value if isinstance(value, list) else [value]  # un compuesto simple llega como objeto
    res = []
    for item in items:
        if isinstance(item, dict):
            res.append({k: map_sub_field(v.get("value"), v.get("multiple")) for k, v in item.items()})
        else:
            res.append(item)
    if multiple:
        return res
    return res[0] if res else None


def map_metadata_fields(metadata_blocks):
    """``datasetVersion.metadataBlocks`` nativo → forma simple ``{bloque: {campo: valor}}``."""
    return {block: {f["typeName"]: map_sub_field(f.get("value"), f.get("multiple")) for f in content.get("fields", [])}
            for block, content in metadata_blocks.items()}


def pre_transform(dataset_json):
    """Copia del dataset con los bloques en forma simple (lo que recibe la XSLT dentro de Dataverse)."""
    res = json.loads(json.dumps(dataset_json))
    dv = res.get("datasetVersion", {})
    if "metadataBlocks" in dv:
        dv["metadataBlocks"] = map_metadata_fields(dv["metadataBlocks"])
    return res


# --- 2. equivalente del conversor JSON → XML (TransformerExporter.jsonToXml) ---------------------

_ESCAPES = {"<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;", "&": "&amp;"}


def _escape(text):
    return re.sub(r"[<>\"'&]", lambda m: _ESCAPES[m.group(0)], text)


def _as_xml(value, out, tag):
    if isinstance(value, dict):
        for key, val in value.items():
            if isinstance(val, list):
                for item in val:  # lista = elemento repetido; lista vacía = nada
                    out.append(f"<{key}>")
                    _as_xml(item, out, key)
                    out.append(f"</{key}>")
            else:
                out.append(f"<{key}>")
                _as_xml(val, out, key)
                out.append(f"</{key}>")
    elif isinstance(value, list):
        for item in value:
            out.append(f"<{tag}>")
            _as_xml(item, out, tag)
            out.append(f"</{tag}>")
    elif value is None:
        out.append("null")
    elif isinstance(value, bool):
        out.append("true" if value else "false")
    elif isinstance(value, str):
        out.append(_escape(value))
    else:
        out.append(str(value))


def json_to_xml(obj):
    out = ['<?xml version="1.0" ?><root>']
    _as_xml(obj, out, "root")
    out.append("</root>")
    return "".join(out)


# --- 3. API de Dataverse (solo lectura) -----------------------------------------------------------

def _get(url, token=None):
    req = urllib.request.Request(url, headers={"X-Dataverse-key": token} if token else {})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def list_datasets(base_url, collection, token=None):
    """PID de los datasets de una colección (búsqueda, incluye subcolecciones)."""
    pids, start = [], 0
    while True:
        q = urllib.parse.urlencode({"q": "*", "type": "dataset", "subtree": collection, "per_page": 100, "start": start})
        data = json.loads(_get(f"{base_url}/api/search?{q}", token))["data"]
        pids += [item["global_id"] for item in data["items"]]
        start += 100
        if start >= data["total_count"]:
            return pids


def export_dataverse_json(base_url, pid, token=None):
    q = urllib.parse.urlencode({"exporter": "dataverse_json", "persistentId": pid})
    return json.loads(_get(f"{base_url}/api/datasets/export?{q}", token))


# --- 4. XSLT y salida --------------------------------------------------------------------------------

def transform(dataset_json, xslt, language_code="es"):
    source = etree.fromstring(json_to_xml(pre_transform(dataset_json)).encode("utf-8"))
    return xslt(source, **{"language-code": etree.XSLT.strparam(language_code)})


def file_name(dataset_json):
    pid = f'{dataset_json.get("protocol", "")}:{dataset_json.get("authority", "")}/{dataset_json.get("identifier", "")}'
    return re.sub(r"[^A-Za-z0-9._-]+", "_", pid.strip(":/") or str(dataset_json.get("id", "dataset"))) + ".xml"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--json", nargs="+", help="archivos dataverse_json ya descargados (sin conexión)")
    src.add_argument("--url", help="URL de la instalación de Dataverse, p. ej. https://datos.example.org")
    p.add_argument("--coleccion", default="geog", help="alias de la colección (con --url)")
    p.add_argument("--salida", required=True, help="carpeta de salida")
    p.add_argument("--xslt", default=XSLT_DEFAULT)
    p.add_argument("--xsd", help="gmd.xsd local para validar cada registro")
    p.add_argument("--entrada-xml", action="store_true", help="guardar también la entrada de la XSLT (<root>…)")
    a = p.parse_args(argv)

    xslt = etree.XSLT(etree.parse(a.xslt))
    schema = etree.XMLSchema(etree.parse(a.xsd)) if a.xsd else None
    token = os.environ.get("DATAVERSE_API_TOKEN")
    os.makedirs(a.salida, exist_ok=True)

    if a.json:
        datasets = [json.load(open(f, encoding="utf-8")) for f in a.json]
    else:
        datasets = (export_dataverse_json(a.url.rstrip("/"), pid, token) for pid in list_datasets(a.url.rstrip("/"), a.coleccion, token))

    n_ok = n_invalid = 0
    for ds in datasets:
        name = file_name(ds)
        result = transform(ds, xslt)
        with open(os.path.join(a.salida, name), "wb") as fo:
            fo.write(etree.tostring(result, pretty_print=True, xml_declaration=True, encoding="UTF-8"))
        if a.entrada_xml:
            with open(os.path.join(a.salida, name[:-4] + ".entrada.xml"), "w", encoding="utf-8") as fo:
                fo.write(json_to_xml(pre_transform(ds)))
        if schema is not None and not schema.validate(result):
            n_invalid += 1
            print(f"{name}: NO VÁLIDO", *[f"  {e.line}: {e.message}" for e in schema.error_log], sep="\n", file=sys.stderr)
        else:
            n_ok += 1
    print(f"{n_ok + n_invalid} registros escritos en {a.salida}" + (f"; {n_invalid} no válidos" if schema is not None else ""))
    return 1 if n_invalid else 0


if __name__ == "__main__":
    sys.exit(main())
