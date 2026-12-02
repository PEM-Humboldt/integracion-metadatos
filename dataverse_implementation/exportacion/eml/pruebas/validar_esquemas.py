#!/usr/bin/env python3
"""Valida eml.xml y meta.xml contra los esquemas oficiales (02/12/2026).

- ``eml.xml`` contra el XSD del **perfil de metadatos GBIF 1.3** (EML 2.2.0), el que escribe el IPT actual:
  https://rs.gbif.org/schema/eml-gbif-profile/1.3/eml.xsd (importa ``eml-gbif-profile.xsd``, ``dc.xsd`` y el
  ``xml.xsd`` del W3C);
- ``meta.xml`` contra el XSD de la **guía de texto de Darwin Core** (TDWG):
  https://dwc.tdwg.org/text/tdwg_dwc_text.xsd

Los esquemas se descargan una vez (``--descargar``) en una carpeta de caché (por defecto ``esquemas/`` al lado de
este script, excluida del repositorio por ``.gitignore``), con las importaciones apuntando a las copias locales: la
validación no usa la red.

Argumentos: archivos ``eml.xml``, ``meta.xml`` o ``.zip`` de un DwC-A (se validan su ``eml.xml`` y su ``meta.xml``).
Sin argumentos, valida las salidas de ``../ejemplos/*/salida/``. Sale con código 1 si algún archivo no es válido.

Uso:
  python3 validar_esquemas.py --descargar                 # la primera vez (red)
  python3 validar_esquemas.py                             # salidas de los ejemplos
  python3 validar_esquemas.py dwca.zip otro/eml.xml       # archivos propios
Requisito: lxml.
"""
import argparse
import glob
import os
import re
import sys
import urllib.request
import zipfile

from lxml import etree

AQUI = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(AQUI, "esquemas")
GBIF = "https://rs.gbif.org/schema/eml-gbif-profile/1.3/"
DESCARGAS = {"eml.xsd": GBIF + "eml.xsd", "eml-gbif-profile.xsd": GBIF + "eml-gbif-profile.xsd", "dc.xsd": GBIF + "dc.xsd",
             "xml.xsd": "https://www.w3.org/2001/xml.xsd", "tdwg_dwc_text.xsd": "https://dwc.tdwg.org/text/tdwg_dwc_text.xsd"}
# importaciones de xml.xsd por URL en los esquemas de GBIF → copia local
XML_XSD = re.compile(r'schemaLocation="https?://(www\.w3\.org/2001|rs\.gbif\.org/schema)/xml\.xsd"')


def descargar(cache):
    os.makedirs(cache, exist_ok=True)
    for nombre, url in DESCARGAS.items():
        req = urllib.request.Request(url, headers={"User-Agent": "validar_esquemas.py"})
        with urllib.request.urlopen(req, timeout=60) as r:
            texto = r.read().decode("utf-8")
        if nombre != "xml.xsd":
            texto = XML_XSD.sub('schemaLocation="xml.xsd"', texto)
        open(os.path.join(cache, nombre), "w", encoding="utf-8").write(texto)
        print("descargado", nombre, "←", url)


def esquema(cache, nombre):
    ruta = os.path.join(cache, nombre)
    if not os.path.exists(ruta):
        raise SystemExit(f"Falta {ruta}: ejecutar antes «python3 {os.path.basename(__file__)} --descargar».")
    return etree.XMLSchema(etree.parse(ruta))


def documentos(rutas):
    """(nombre para el informe, tipo 'eml'|'meta', bytes) de cada archivo o .zip."""
    for r in rutas:
        r = os.path.relpath(r)
        if r.endswith(".zip"):
            with zipfile.ZipFile(r) as z:
                nombres = z.namelist()
                for n, tipo in (("eml.xml", "eml"), ("meta.xml", "meta")):
                    if n in nombres:
                        yield f"{r}:{n}", tipo, z.read(n)
                    else:
                        yield f"{r}:{n}", tipo, None
        else:
            yield r, "meta" if os.path.basename(r) == "meta.xml" else "eml", open(r, "rb").read()


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("archivos", nargs="*")
    p.add_argument("--descargar", action="store_true", help="descargar los esquemas en la caché")
    p.add_argument("--cache", default=CACHE, help="carpeta de los esquemas (por defecto pruebas/esquemas/)")
    a = p.parse_args()
    if a.descargar:
        descargar(a.cache)
        if not a.archivos:
            return
    rutas = a.archivos or sorted(glob.glob(os.path.join(AQUI, "..", "ejemplos", "*", "salida", "*.xml")))
    rutas = [r for r in rutas if r.endswith((".zip", "eml.xml", "meta.xml"))]
    xsd = {"eml": esquema(a.cache, "eml.xsd"), "meta": esquema(a.cache, "tdwg_dwc_text.xsd")}
    invalidos = 0
    for nombre, tipo, contenido in documentos(rutas):
        etiqueta = nombre
        if contenido is None:
            print(f"FALTA    {etiqueta}")
            invalidos += 1
            continue
        doc = etree.fromstring(contenido).getroottree()
        if xsd[tipo].validate(doc):
            print(f"válido   {etiqueta}  ({'perfil GBIF 1.3' if tipo == 'eml' else 'texto DwC'})")
        else:
            invalidos += 1
            print(f"INVÁLIDO {etiqueta}")
            for e in list(xsd[tipo].error_log)[:10]:
                print(f"    línea {e.line}: {e.message}")
    sys.exit(1 if invalidos else 0)


if __name__ == "__main__":
    main()
