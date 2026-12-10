"""Genera las entradas de los ejemplos de ../ejemplos/ (29/11/2026; rutas como argumentos desde el 02/12/2026).

Para cada recurso: copia de la copia del IPT Ceiba (solo lectura) el eml-<v>.xml y el dwca-<v>.zip de la última
versión publicada (original/); arma un dataverse_json simulado (dataverse/dataverse_json_simulado.json) con el
JSON de carga de la migración (preparingMigration/ceiba/codigo_migracion/ejemplos/<recurso>-1.0.json), un DOI de
prueba 10.5072/FK2/DWCAn y los archivos tal como los deja la migración: cada archivo de datos del DwC-A copiado
sin cambios con la extensión de su separador (occurrence.txt → occurrence.tsv, como ceiba_files.py de
dataverse-migration-tools) y descrito como «Darwin Core Archive, core|extension: <rowType>»; después de la
ingesta, Dataverse lo muestra como <nombre>.tab y guarda el original (originalFileName).
Las fuentes no están en este repositorio: la copia del directorio de datos del IPT Ceiba (carpeta resources/) y los
JSON de carga de ejemplo de la migración de Ceiba (<recurso>-1.0.json).

Los archivos generados contienen los datos personales reales de los recursos: hay que pasar después
anonimizar_ejemplos.py y regenerar_ejemplos.sh, antes de cualquier commit.

Uso: python3 -I generar_ejemplos.py carpeta_ejemplos ruta/al/IPT/resources ruta/a/los/json_de_carga
"""
import json, os, re, shutil, sys, zipfile, hashlib
import xml.etree.ElementTree as ET

IPT, PAYLOADS = sys.argv[2], sys.argv[3]
EXAMPLES = [('escarabajos_deltochilum_lista', '1.1', '1_lista_de_especies'),
            ('fpv-guajira_peces_flamencos', '1.3', '2_registros_biologicos')]
out = sys.argv[1]
for i, (name, version, folder) in enumerate(EXAMPLES, 1):
    d = os.path.join(out, folder)
    for sub in ('original', 'dataverse/archivos', 'salida'):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    zip_path = f'{IPT}/{name}/dwca-{version}.zip'
    shutil.copy(f'{IPT}/{name}/eml-{version}.xml', f'{d}/original/eml-{version}.xml')
    shutil.copy(zip_path, f'{d}/original/dwca-{version}.zip')
    payload = json.load(open(f'{PAYLOADS}/{name}-1.0.json', encoding='utf-8'))
    files = []
    with zipfile.ZipFile(zip_path) as z:
        meta = ET.fromstring(z.read('meta.xml'))
        for n, el in enumerate(meta, 1):
            role = el.tag.rsplit('}', 1)[-1]
            if role not in ('core', 'extension'):
                continue
            loc = el.find('{http://rs.tdwg.org/dwc/text/}files/{http://rs.tdwg.org/dwc/text/}location').text.strip()
            stem = os.path.splitext(loc)[0]
            data = z.read(loc)
            open(f'{d}/dataverse/archivos/{stem}.tsv', 'wb').write(data)
            files.append({'label': f'{stem}.tab', 'restricted': False,
                          'description': f"Darwin Core Archive, {role}: {el.get('rowType')}",
                          'categories': ['Data'],
                          'dataFile': {'id': 5000 + 10 * i + n, 'filename': f'{stem}.tab', 'contentType': 'text/tab-separated-values',
                                       'originalFileFormat': 'text/tab-separated-values', 'originalFileName': f'{stem}.tsv',
                                       'originalFileSize': len(data), 'md5': hashlib.md5(data).hexdigest()}})
    ident = f'FK2/DWCA{i}'
    dv = payload['datasetVersion']
    ds = {'id': 3000 + i, 'identifier': ident, 'persistentUrl': f'https://doi.org/10.5072/{ident}', 'protocol': 'doi',
          'authority': '10.5072', 'separator': '/', 'publisher': 'Catálogo de Datos de la I2D', 'publicationDate': '2027-01-15',
          'metadataLanguage': payload.get('metadataLanguage', 'es'),
          'datasetVersion': {'id': 4000 + i, 'versionNumber': 1, 'versionMinorNumber': 0, 'versionState': 'RELEASED',
                             'lastUpdateTime': '2027-01-15T10:00:00Z', 'releaseTime': '2027-01-15T10:00:00Z',
                             'createTime': '2027-01-10T09:00:00Z', **({'license': dv['license']} if dv.get('license') else {}),
                             'metadataBlocks': dv['metadataBlocks'], 'files': files}}
    json.dump(ds, open(f'{d}/dataverse/dataverse_json_simulado.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(d, [f['dataFile']['originalFileName'] for f in files])
