#!/usr/bin/env python3
"""Crea un archivo Darwin Core (DwC-A) a partir de un dataset de Dataverse, para cargarlo en un IPT.

El DwC-A lleva:
- los archivos de datos del dataset en su formato original (no el .tab de la ingesta: la ingesta puede cambiar
  valores), como .txt delimitados por tabuladores;
- eml.xml: los metadatos del dataset en EML (perfil GBIF 1.3), con ../transformer.xsl (o la
  exportación «eml» de Dataverse si el exportador está instalado: --eml-de-dataverse);
- meta.xml, rehecho: la migración de Ceiba no carga meta.xml ni eml.xml. Para cada archivo:
  * papel (núcleo o extensión) y rowType: de la descripción que la migración escribe en el archivo
    («Darwin Core Archive, core: http://rs.tdwg.org/dwc/terms/Occurrence»); si no hay, del nombre del archivo
    (occurrence → Occurrence, taxon → Taxon, event → Event, extensiones por su nombre, tabla ROW_TYPES);
  * (el informe da además el nombre corto, el tipo y el subtipo del recurso, que se escriben al crearlo en el IPT)
  * columnas: la cabecera (primera fila). La columna 0 es el identificador (id / coreid); cada otra columna es el
    nombre corto de un término, que se busca en las definiciones de extensiones GBIF de ./extensiones/ (primero en
    la del rowType del archivo, luego en las demás). Las columnas sin término conocido se informan y quedan fuera
    de meta.xml (el archivo las conserva).

Uso:
  # sin conexión: dataverse_json de un dataset y la carpeta con sus archivos (nombre original)
  python3 crear_dwca.py --json dataset.json --archivos carpeta/ --salida dwca.zip
  # en línea (solo lectura): DATAVERSE_API_TOKEN en el entorno si hay archivos restringidos o es un borrador
  python3 crear_dwca.py --url https://datos.example.org --pid doi:10.xxxx/XXXX --salida dwca.zip

Requisitos: Python 3.9+ y lxml. Escrito el 29/11/2026; probado sin conexión con los
ejemplos de ../ejemplos/; el modo en línea no se probó contra una instancia.
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile

from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
XSLT_DEFAULT = os.path.join(HERE, "..", "transformer.xsl")
EXTENSIONS_DIR = os.path.join(HERE, "extensiones")
DWC_TEXT = "http://rs.tdwg.org/dwc/text/"
CORE_ROW_TYPES = {"http://rs.tdwg.org/dwc/terms/Occurrence", "http://rs.tdwg.org/dwc/terms/Taxon", "http://rs.tdwg.org/dwc/terms/Event"}
# Nombre del archivo (sin extensión) → rowType, para los archivos sin descripción (nombres que usa el IPT)
ROW_TYPES = {
    "occurrence": "http://rs.tdwg.org/dwc/terms/Occurrence",
    "taxon": "http://rs.tdwg.org/dwc/terms/Taxon",
    "event": "http://rs.tdwg.org/dwc/terms/Event",
    "measurementorfact": "http://rs.tdwg.org/dwc/terms/MeasurementOrFact",
    "measurementorfacts": "http://rs.tdwg.org/dwc/terms/MeasurementOrFact",
    "extendedmeasurementorfact": "http://rs.iobis.org/obis/terms/ExtendedMeasurementOrFact",
    "resourcerelationship": "http://rs.tdwg.org/dwc/terms/ResourceRelationship",
    "identification": "http://rs.tdwg.org/dwc/terms/Identification",
    "distribution": "http://rs.gbif.org/terms/1.0/Distribution",
    "typesandspecimen": "http://rs.gbif.org/terms/1.0/TypesAndSpecimen",
    "description": "http://rs.gbif.org/terms/1.0/Description",
    "multimedia": "http://rs.gbif.org/terms/1.0/Multimedia",
    "identifier": "http://rs.gbif.org/terms/1.0/Identifier",
    "reference": "http://rs.gbif.org/terms/1.0/Reference",
    "vernacularname": "http://rs.gbif.org/terms/1.0/VernacularName",
    "dnaderiveddata": "http://rs.gbif.org/terms/1.0/DNADerivedData",
    "preparation": "http://data.ggbn.org/schemas/ggbn/terms/Preparation",
    "preservation": "http://data.ggbn.org/schemas/ggbn/terms/Preservation",
    "materialsample": "http://data.ggbn.org/schemas/ggbn/terms/MaterialSample",
    "amplification": "http://data.ggbn.org/schemas/ggbn/terms/Amplification",
}
DESCRIPTION_RE = re.compile(r"Darwin Core Archive,\s*(core|extension):\s*(\S+)")


# --- Conversión dataverse_json → entrada de la XSLT (igual que el exporter-transformer de GDCC) -------------
# Misma conversión que ../../iso19139/respaldo/exportar_iso19139.py, copiada para que este módulo no dependa del otro.

def map_sub_field(value, multiple):
    if isinstance(value, str):
        return value
    items = value if isinstance(value, list) else [value]
    res = [{k: map_sub_field(v.get("value"), v.get("multiple")) for k, v in item.items()} if isinstance(item, dict) else item
           for item in items]
    return res if multiple else (res[0] if res else None)


def pre_transform(dataset_json):
    res = json.loads(json.dumps(dataset_json))
    dv = res.get("datasetVersion", {})
    if "metadataBlocks" in dv:
        dv["metadataBlocks"] = {b: {f["typeName"]: map_sub_field(f.get("value"), f.get("multiple")) for f in c.get("fields", [])}
                                for b, c in dv["metadataBlocks"].items()}
    return res


_ESC = {"<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&apos;", "&": "&amp;"}


def _as_xml(value, out, tag):
    if isinstance(value, dict):
        for key, val in value.items():
            for item in (val if isinstance(val, list) else [val]):
                out.append(f"<{key}>"); _as_xml(item, out, key); out.append(f"</{key}>")
    elif isinstance(value, list):
        for item in value:
            out.append(f"<{tag}>"); _as_xml(item, out, tag); out.append(f"</{tag}>")
    elif value is None:
        out.append("null")
    elif isinstance(value, bool):
        out.append("true" if value else "false")
    elif isinstance(value, str):
        out.append(re.sub(r"[<>\"'&]", lambda m: _ESC[m.group(0)], value))
    else:
        out.append(str(value))


def json_to_xml(obj):
    out = ['<?xml version="1.0" ?><root>']
    _as_xml(obj, out, "root")
    out.append("</root>")
    return "".join(out)


def eml_from_json(dataset_json, xslt_path=XSLT_DEFAULT):
    xslt = etree.XSLT(etree.parse(xslt_path))
    source = etree.fromstring(json_to_xml(pre_transform(dataset_json)).encode("utf-8"))
    return etree.tostring(xslt(source), pretty_print=True, xml_declaration=True, encoding="UTF-8")


# --- Términos de las extensiones GBIF --------------------------------------------------------------------------------

def load_extensions(folder=EXTENSIONS_DIR):
    """{rowType: {nombre corto: URI del término}} a partir de las definiciones de extensiones GBIF."""
    res = {}
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".xml"):
            continue
        root = etree.parse(os.path.join(folder, name)).getroot()
        terms = {p.get("name"): p.get("qualName") for p in root if isinstance(p.tag, str) and p.tag.endswith("property")}
        res[root.get("rowType")] = terms
    return res


def term_for(column, row_type, extensions):
    if column in extensions.get(row_type, {}):
        return extensions[row_type][column]
    for terms in extensions.values():
        if column in terms:
            return terms[column]
    return None


# --- Archivos del dataset -------------------------------------------------------------------------------------------

def data_files(dataset_json):
    """Archivos de la versión con su nombre original, papel y rowType: [{name, id, role, row_type, source}]."""
    res = []
    for f in dataset_json.get("datasetVersion", {}).get("files", []):
        df = f.get("dataFile", {})
        name = df.get("originalFileName") or df.get("filename") or f.get("label")
        m = DESCRIPTION_RE.search(f.get("description") or df.get("description") or "")
        stem = os.path.splitext(os.path.basename(name))[0].lower()
        if m:
            role, row_type, source = m.group(1), m.group(2), "descripción"
        elif stem in ROW_TYPES:
            row_type = ROW_TYPES[stem]
            role, source = ("core" if row_type in CORE_ROW_TYPES else "extension"), "nombre del archivo"
        else:
            continue  # no es un archivo de datos del DwC-A (documento, imagen…)
        res.append({"name": name, "id": df.get("id"), "role": role, "row_type": row_type, "source": source,
                    "restricted": f.get("restricted", False)})
    cores = [x for x in res if x["role"] == "core"]
    if len(cores) > 1:  # p. ej. occurrence y taxon sin descripción: el núcleo es Event > Taxon > Occurrence
        order = ["http://rs.tdwg.org/dwc/terms/Event", "http://rs.tdwg.org/dwc/terms/Taxon", "http://rs.tdwg.org/dwc/terms/Occurrence"]
        keep = min(cores, key=lambda x: order.index(x["row_type"]) if x["row_type"] in order else 9)
        for x in cores:
            if x is not keep:
                x["role"] = "extension"
    return res


def read_table(raw, name):
    """Filas de un archivo de datos (.tsv/.txt por tabuladores, .csv por comas)."""
    text = raw.decode("utf-8-sig")
    if name.lower().endswith(".csv"):
        return list(csv.reader(io.StringIO(text)))
    return [line.split("\t") for line in text.split("\n") if line != ""]


def build_meta(files, tables, extensions):
    """meta.xml y la lista de avisos (columnas sin término, comprobaciones de identificadores)."""
    warnings = []
    archive = etree.Element(f"{{{DWC_TEXT}}}archive", nsmap={None: DWC_TEXT}, metadata="eml.xml")
    core_ids = None
    for f in sorted(files, key=lambda x: 0 if x["role"] == "core" else 1):
        rows = tables[f["name"]]
        header = rows[0]
        el = etree.SubElement(archive, f"{{{DWC_TEXT}}}{f['role']}", encoding="UTF-8", fieldsTerminatedBy="\\t",
                              linesTerminatedBy="\\n", fieldsEnclosedBy="", ignoreHeaderLines="1", rowType=f["row_type"])
        etree.SubElement(etree.SubElement(el, f"{{{DWC_TEXT}}}files"), f"{{{DWC_TEXT}}}location").text = txt_name(f["name"])
        etree.SubElement(el, f"{{{DWC_TEXT}}}{'id' if f['role'] == 'core' else 'coreid'}", index="0")
        for i, col in enumerate(header[1:], 1):
            term = term_for(col.strip(), f["row_type"], extensions)
            if term:
                etree.SubElement(el, f"{{{DWC_TEXT}}}field", index=str(i), term=term)
            else:
                warnings.append(f"{f['name']}: columna {i} «{col}» sin término conocido, fuera de meta.xml")
        ids = [r[0] for r in rows[1:]]
        # Comprobaciones del validador de GBIF (guía DwC-A del IPT, leída el 02/12/2026): sin NULL ni \N literales
        nulls = sum(1 for r in rows[1:] for c in r if c.strip() in ("NULL", "\\N"))
        if nulls:
            warnings.append(f"{f['name']}: {nulls} valores «NULL» o «\\N» literales (el validador de GBIF los rechaza)")
        if f["role"] == "core":
            core_ids = set(ids)
            if len(core_ids) != len(ids):
                warnings.append(f"{f['name']}: {len(ids) - len(core_ids)} identificadores repetidos en el núcleo")
            vacios = sum(1 for i in ids if not i.strip())
            if vacios:
                warnings.append(f"{f['name']}: {vacios} filas del núcleo sin identificador")
        elif core_ids is not None:
            missing = sum(1 for i in ids if i not in core_ids)
            if missing:
                warnings.append(f"{f['name']}: {missing} filas cuyo coreid no está en el núcleo")
        if f["source"] != "descripción":
            warnings.append(f"{f['name']}: papel y rowType deducidos del {f['source']} ({f['role']}, {f['row_type']})")
    return etree.tostring(archive, pretty_print=True, xml_declaration=True, encoding="UTF-8"), warnings


def txt_name(name):
    return os.path.splitext(os.path.basename(name))[0] + ".txt"


def to_tab(rows):
    return ("\n".join("\t".join(r) for r in rows) + "\n").encode("utf-8")


# --- API de Dataverse (solo lectura) ----------------------------------------------------------------------------

def _get(url, token=None):
    req = urllib.request.Request(url, headers={"X-Dataverse-key": token} if token else {})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return resp.read()


def fetch_dataset(base, pid, token, eml_from_dataverse):
    q = urllib.parse.urlencode({"exporter": "dataverse_json", "persistentId": pid})
    ds = json.loads(_get(f"{base}/api/datasets/export?{q}", token))
    raw = {f["name"]: _get(f"{base}/api/access/datafile/{f['id']}?format=original", token) for f in data_files(ds)}
    eml = None
    if eml_from_dataverse:
        eml = _get(f"{base}/api/datasets/export?{urllib.parse.urlencode({'exporter': 'eml', 'persistentId': pid})}", token)
    return ds, raw, eml


# ---------------------------------------------------------------------------------------------------------------

def build_archive(ds, raw, out_zip, eml=None, xslt=XSLT_DEFAULT, extensions=None):
    extensions = extensions or load_extensions()
    files = data_files(ds)
    if not files:
        raise SystemExit("El dataset no tiene archivos de datos de un DwC-A (descripción «Darwin Core Archive, …» o nombre conocido).")
    tables = {f["name"]: read_table(raw[f["name"]], f["name"]) for f in files}
    meta, warnings = build_meta(files, tables, extensions)
    eml = eml or eml_from_json(ds, xslt)
    # Fecha de los miembros del .zip: la de la última actualización de la versión del dataset, para que el mismo
    # dataset dé siempre el mismo archivo (si falta, la hora actual).
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})", ds.get("datasetVersion", {}).get("lastUpdateTime") or "")
    fecha = tuple(int(x) for x in m.groups()) if m else time.localtime()[:6]

    def miembro(nombre):
        info = zipfile.ZipInfo(nombre, date_time=fecha)
        info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
        return info

    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.writestr(miembro(txt_name(f["name"])), to_tab(tables[f["name"]]))
        z.writestr(miembro("meta.xml"), meta)
        z.writestr(miembro("eml.xml"), eml)
    bio = pre_transform(ds).get("datasetVersion", {}).get("metadataBlocks", {}).get("biologicalMetadata", {})
    report = {"archivo": out_zip,
              # Datos que se escriben a mano al crear el recurso en el IPT (no son elementos del EML)
              "para_el_ipt": {"nombre_corto": bio.get("emlShortName"), "tipo": bio.get("coreType"), "subtipo": bio.get("subtype")},
              "archivos": {txt_name(f["name"]): {"papel": f["role"], "rowType": f["row_type"],
              "filas": len(tables[f["name"]]) - 1} for f in files}, "avisos": warnings}
    return report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--json", help="dataverse_json del dataset (sin conexión)")
    src.add_argument("--url", help="URL de la instalación de Dataverse (en línea, solo lectura)")
    p.add_argument("--archivos", help="carpeta con los archivos del dataset por su nombre original (con --json)")
    p.add_argument("--pid", help="identificador persistente del dataset (con --url)")
    p.add_argument("--eml-de-dataverse", action="store_true", help="usar la exportación «eml» de Dataverse en lugar de la XSLT local")
    p.add_argument("--xslt", default=XSLT_DEFAULT)
    p.add_argument("--salida", required=True, help="archivo .zip de salida")
    p.add_argument("--informe", help="escribir el informe (JSON) en este archivo")
    a = p.parse_args(argv)
    if a.json:
        if not a.archivos:
            p.error("--archivos es obligatorio con --json")
        ds = json.load(open(a.json, encoding="utf-8"))
        raw = {f["name"]: open(os.path.join(a.archivos, f["name"]), "rb").read() for f in data_files(ds)}
        eml = None
    else:
        if not a.pid:
            p.error("--pid es obligatorio con --url")
        ds, raw, eml = fetch_dataset(a.url.rstrip("/"), a.pid, os.environ.get("DATAVERSE_API_TOKEN"), a.eml_de_dataverse)
    report = build_archive(ds, raw, a.salida, eml=eml, xslt=a.xslt)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if a.informe:
        open(a.informe, "w", encoding="utf-8").write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
