# Referencias: exportación DwC-A / IPT desde Dataverse 6.10

*29/11/2026. Documentación leída en línea ese día; se indica qué está documentado y qué es una deducción. Lo que vale también para el exportador ISO 19139 (exportadores externos de Dataverse, exporter-transformer de GDCC) está en `../iso19139/referencias.md`.*

*Actualizado el 02/12/2026: módulo `dataverse_implementation/exportacion/eml/` del repositorio; nueva sección «Formato de los archivos» (documentación releída y esquemas descargados ese día).*

## IPT (manual del GBIF IPT, versión `latest`)

| Página | Lo que dice |
|---|---|
| [Manage Resources](https://ipt.gbif.org/manual/en/ipt/latest/manage-resources) | Un recurso nuevo se puede crear a partir de un archivo Darwin Core («The IPT is able to import valid Darwin Core Archive files up to 10GB in size»). Un recurso de solo metadatos se crea con un archivo EML. Los datos de origen pueden venir de una URL («delimited text files … or archives directly from a URL»). Los metadatos de un recurso se pueden reemplazar subiendo un EML (Opciones → Subir). Hay publicación automática a intervalos. |
| [GBIF Metadata Profile – How-to Guide](https://ipt.gbif.org/manual/en/ipt/latest/gbif-metadata-profile) | El perfil se basa en EML; la guía aún muestra el perfil 1.1 (EML 2.1.1). |

**No documentado / por probar:**
- **API.** Ninguna página del manual describe una API REST o una herramienta de línea de órdenes para crear, actualizar o publicar recursos: todo pasa por la interfaz web.
- **Qué guarda el IPT de un DwC-A importado.** No se dice si guarda los datos como fuentes, las correspondencias de columnas y el `eml.xml`.
- **Fuentes por URL.** No se dice si una fuente de tipo URL se vuelve a descargar en cada publicación automática.

**Versión del EML.** Los EML recientes del IPT Ceiba (copia del 24/11/2026, p. ej. `escarabajos_deltochilum_lista/eml-1.1.xml`) son **EML 2.2.0, perfil GBIF 1.3** (`https://rs.gbif.org/schema/eml-gbif-profile/1.3/eml.xsd`). Los más antiguos son EML 2.1.1, perfil 1.1. La exportación usa EML 2.2.0, perfil 1.3.

## Formato de los archivos (releído el 02/12/2026)

| Fuente | Lo que dice |
|---|---|
| [Darwin Core text guide](https://dwc.tdwg.org/text/) (TDWG, versión del 13/10/2026, `http://rs.tdwg.org/dwc/terms/guides/text/2026-10-13`; normativa salvo los ejemplos) | El metarchivo se llama `meta.xml`, espacio de nombres `http://rs.tdwg.org/dwc/text/`, esquema `https://dwc.tdwg.org/text/tdwg_dwc_text.xsd`. `<archive>` (atributo `metadata` recomendado) con exactamente un `<core>` y cero o más `<extension>`. Atributos de `core`/`extension`: `rowType` obligatorio (URI de la clase; no hay lista cerrada); `fieldsTerminatedBy` (por defecto `,`; tabulador = `\t`), `linesTerminatedBy` (`\n`), `fieldsEnclosedBy` (`"`; la guía no dice qué significa un valor vacío), `encoding` (`UTF-8`), `ignoreHeaderLines` (`0`), `dateFormat` (`YYYY-MM-DD`). `<files>` con uno o más `<location>` (URL o ruta relativa a `meta.xml`). `<id>` en el núcleo y `<coreid>` en cada extensión, obligatorios si hay extensiones; las extensiones no necesitan identificador propio (relación muchos a uno con el núcleo). Al menos un `<field>` con `term` (URI, obligatorio), `index` (desde 0) y, opcionalmente, `default` (constante para todas las filas, sin `index`) y `vocabulary`. |
| [Darwin Core Archives – How-to Guide](https://ipt.gbif.org/manual/en/ipt/latest/dwca-guide) (manual del IPT) | Un DwC-A es texto delimitado por comas o tabuladores + `meta.xml` + metadatos (`eml.xml`, «best practice»). Núcleos y su identificador: Occurrence (`occurrenceID`), Checklist/Taxon (`taxonID`), Sampling event (`eventID`); definiciones en `https://rs.gbif.org/core/`. Extensiones: las registradas en `https://rs.gbif.org/extensions.html`. UTF-8 recomendado. Compresión: ZIP o TAR.GZ. El [validador de GBIF](https://www.gbif.org/tools/data-validator) comprueba `meta.xml` contra la guía de texto, los términos y extensiones contra el registro, `eml.xml` contra el perfil GBIF y EML, la integridad referencial, la unicidad de los identificadores del núcleo y que no haya `NULL` ni `\N` literales. |
| [Manage Resources](https://ipt.gbif.org/manual/en/ipt/latest/manage-resources) (manual del IPT) | El IPT importa DwC-A válidos de hasta 10 GB; el tipo del recurso se deduce del archivo. No se describe qué guarda del archivo (fuentes, correspondencias, metadatos) ni cómo reemplazar los datos de un recurso subiendo otro DwC-A. Un EML conforme al perfil GBIF reemplaza los metadatos de un recurso (Opciones → Subir). |
| [GBIF Metadata Profile – How-to Guide](https://ipt.gbif.org/manual/en/ipt/latest/gbif-metadata-profile) | Todavía describe el perfil 1.1 (EML 2.1.1). Licencias aceptadas por GBIF: CC0 1.0, CC BY 4.0, CC BY-NC 4.0. ORCID como identificador de las personas. |
| [Esquemas del perfil GBIF 1.3](https://rs.gbif.org/schema/eml-gbif-profile/1.3/) | `eml.xsd` (EML 2.2.0, `https://eml.ecoinformatics.org/eml-2.2.0`), que importa `eml-gbif-profile.xsd`, `dc.xsd` y el `xml.xsd` del W3C. Es el perfil de los EML recientes del IPT Ceiba. |

**Comprobado con los esquemas** (`pruebas/validar_esquemas.py`, 02/12/2026): los `meta.xml` originales del IPT Ceiba y los rehechos son válidos; el `eml.xml` reciente del IPT Ceiba (perfil 1.3) es válido; el `eml.xml` exportado del ejemplo 2 no lo era (orden de `collection`), corregido en la XSLT; el EML antiguo del ejemplo 2 (perfil 1.1) no se valida con el 1.3, como era de esperar.

## GBIF

- [Data publishing](https://techdocs.gbif.org/en/data-publishing/): el IPT es «the most common way to publish data to GBIF». Los sistemas propios que generan DwC-A y los dejan en un servidor web pueden pedir el registro a la mesa de ayuda (casos ocasionales) o registrar los datasets por la API.
- [Register a dataset with the API](https://techdocs.gbif.org/en/data-publishing/register-dataset-api): `POST /v1/dataset` y luego `POST /v1/dataset/{key}/endpoint` con `{"type": "DWC_ARCHIVE", "url": …}`. Requisitos: la organización publicadora y la instalación ya registradas, y derechos de edición dados por la mesa de ayuda. No crear datasets de prueba en GBIF.org.
- El validador de datos de GBIF valida DwC-A comprimidos. La página `gbif.org/tools/data-validator` respondió 403 el 29/11/2026; la herramienta se cita desde techdocs.

Publicar en GBIF sin IPT (DwC-A servido desde Dataverse y registrado por la API) es posible, pero queda fuera de este plan.

## Dataverse 6.10

- [Data Access API](https://guides.dataverse.org/en/6.10/api/dataaccess.html):
  - `GET /api/access/datafile/{id}` descarga un archivo. Los archivos tabulares ingeridos se descargan por defecto en su forma «de archivo» (`.tab`); `?format=original` devuelve el archivo tal como se cargó.
  - `GET /api/access/dataset/:persistentId/?persistentId=…` descarga todos los archivos en un `.zip`, que incluye un `MANIFEST.TXT`: no es un DwC-A.
- [Tabular ingest, CSV/TSV](https://guides.dataverse.org/en/6.10/user/tabulardataingest/csv-tsv.html): la ingesta convierte los CSV/TSV en datos tabulares. En las columnas numéricas, `NA` y los vacíos pasan a faltantes y `null` a cero, y un valor mal formado puede convertir una columna numérica en texto. Por eso **siempre se descarga el original** (`format=original`).
- Exportadores: la lista de [gdcc/dataverse-exporters](https://github.com/gdcc/dataverse-exporters) no tiene ningún exportador EML ni Darwin Core (Example, Debug, DDI-PDF, Croissant, RO-Crate, Transformer).

## Del proyecto (fuentes internas)

- `testCeiba/mapping/crosswalk.csv`: 130 filas revisadas por Marius el 10/11/2026 (propuesta de correspondencia), con `eml_source`, `export_eml` y `export_note`. Copia de las columnas útiles en `pruebas/crosswalk_eml.csv`.
- `preparingMigration/ceiba/reversibilidad_eml.md` (05/11/2026, actualizada): qué se reconstruye, con qué regla, qué se pierde.
- `preparingMigration/ceiba/personas_roles_dataverse.csv` (05/11/2026): correspondencia de los roles de EML con los campos y tipos de Dataverse; la exportación la invierte.
- `dataverse-migration-tools/src/mapeo/ceiba/ceiba_files.py`: la migración copia cada archivo de datos del DwC-A sin cambios, con la extensión de su separador (`occurrence.txt` → `occurrence.tsv`). Escribe en la descripción del archivo «Darwin Core Archive, core|extension: <rowType>». No carga `meta.xml`, `eml.xml` ni el `.zip` (propuesta del 25/11/2026).
- `preparingMigration/destino/ingesta_tabular.md`: reglas de la ingesta de los archivos de texto.
- Definiciones de extensiones GBIF (`empaquetado/extensiones/`): copia de las 20 definiciones instaladas en el IPT Ceiba (`.extensions/` de la copia del directorio de datos). Son las versiones que usó el IPT del Instituto.
