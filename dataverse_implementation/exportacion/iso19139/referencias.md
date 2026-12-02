# Referencias: exportación ISO desde Dataverse 6.10

*29/11/2026. Documentación leída en línea ese día; se indica qué está documentado y qué es una deducción.*

*Actualizado el 02/12/2026: la carpeta pasa a ser el módulo `dataverse_implementation/exportacion/iso19139/` del repositorio `integracion-metadatos`; las rutas de este documento son relativas a esa carpeta. Los ejemplos llevan datos personales ficticios (`pruebas/anonimizar_ejemplos.py`).*

## Dataverse 6.10 (guías oficiales)

| Página | Lo que dice |
|---|---|
| [Native API, «Export Metadata of a Dataset»](https://guides.dataverse.org/en/6.10/api/native-api.html) | `GET /api/datasets/export?exporter=<formato>&persistentId=<pid>`; versión publicada por defecto, `:draft` con un token con acceso. Formatos incluidos: `croissant`, `croissantSlim`, `Datacite`, `dataverse_json`, `dcterms`, `ddi`, `oai_datacite`, `oai_dc`, `oai_ddi`, `OAI_ORE`, `schema.org`. **No hay ISO 19139 ni 19115.** |
| [Installation, «External Metadata Exporters»](https://guides.dataverse.org/en/6.10/installation/advanced.html) | Desde 5.14 se pueden añadir exportadores externos (función «experimental»): JAR en la carpeta de `dataverse.spi.exporters.directory`. |
| [Configuration, `dataverse.spi.exporters.directory`](https://guides.dataverse.org/en/6.10/installation/config.html#dataverse-spi-exporters-directory) | Ruta de los JAR de exportadores; también la variable de entorno `DATAVERSE_SPI_EXPORTERS_DIRECTORY`. Sin valor (por defecto) no se carga ningún exportador externo. Un JAR nuevo requiere reiniciar Payara. Un exportador que reemplaza un formato incluido requiere borrar las exportaciones en caché o regenerarlas. |
| [Developers, «Metadata Export Formats»](https://guides.dataverse.org/en/6.10/developers/metadataexport.html) | Un exportador implementa `io.gdcc.spi.export.Exporter` (los XML, también `XMLExporter`, que añade *namespace*, esquema y versión). Recibe los metadatos por `ExportDataProvider` (`getDatasetJson()`, `getDatasetORE()`, `getDatasetSchemaDotOrg()`, `getDataCiteXml()`). Puede declarar un formato previo (`getPrerequisiteFormatName()`). |
| [Admin, «Metadata Export»](https://guides.dataverse.org/en/6.10/admin/metadataexport.html) | Publicar un dataset lanza su exportación; una tarea nocturna exporta lo que falta. Exportación en lote: `/api/admin/metadata/exportAll`, `reExportAll` (opcional `?olderThan=AAAA-MM-DD`), `clearExportTimestamps`, `:persistentId/reExportDataset`. |
| [Admin, «Managing Harvesting Server and Sets»](https://guides.dataverse.org/en/6.10/admin/harvestserver.html) | Servidor OAI-PMH en `/oai`, conjuntos (*sets*); solo los datasets publicados son cosechables. No lista los formatos. |

**Deducciones (sin documentar en lo leído):**
- Un exportador externo aparece como formato OAI solo si es `harvestable`. En el servidor de demostración `ListMetadataFormats` mostraba `Datacite`, `oai_dc`, `oai_datacite`, `oai_ddi` y `dataverse_json`.
- No se comprobó si un exportador que no implementa `XMLExporter` (como el exporter-transformer) sale en `ListMetadataFormats`.
- Tampoco se comprobó si los formatos externos aparecen en el menú «Exportar metadatos» de la página del dataset, aunque es lo esperado cuando `availableToUsers` = `true`.

## GDCC exporter-transformer

[github.com/gdcc/exporter-transformer](https://github.com/gdcc/exporter-transformer), licencia Apache-2.0, versión 1.1.0 (30/03/2026), Dataverse 6.0 en adelante. Leídos: README, `TransformerExporter.java`, `Config.java`, `pom.xml`, `src/main/resources/pre_transformer.json` y `js/map_metadata_fields.js`, y los ejemplos `debug-xml`, `short-example-xml` y `html-example`.

- **Instalación.** Un JAR (`exporter-transformer-1.1.0-jar-with-dependencies.jar`) en la carpeta de exportadores, con una subcarpeta por exportador: `config.json` más `transformer.xsl`, `transformer.py` (Jython) o `transformer.json`. Hasta 100 exportadores con el mismo JAR. Si hay `transformer.xsl`, el exportador es XML y tiene prioridad sobre `transformer.json`.
- **`config.json`.** Claves: `formatName` (si coincide con un formato incluido, lo reemplaza), `displayName` (y `displayName_<idioma>`), `mediaType`, `harvestable` (por defecto `false`), `availableToUsers` (por defecto `true`), `prerequisiteFormatName`, `includeDefaultInputWithPrerequisiteInput`. No tiene claves para el *namespace* ni el esquema XML: la clase implementa `Exporter`, no `XMLExporter`.
- **Entrada de la XSLT.** Se parte de `getDatasetJson()` (lo mismo que la exportación `dataverse_json`) y se hacen dos conversiones:
  1. `map_metadata_fields.js` pasa `datasetVersion.metadataBlocks` a la forma simple `{bloque: {campo: valor}}`. Los hijos de los compuestos van por su nombre, y los múltiples quedan como listas;
  2. la conversión a XML pone como raíz `<root>`. Cada clave es un elemento; una lista es el elemento repetido una vez por valor; no hay atributos. En los valores se escapan `< > " ' &`, pero las claves no se comprueban.

  Con un `prerequisiteFormatName`, la XSLT recibe en cambio la salida de ese formato tal cual.
- **Procesador.** El de JAXP del JDK (no hay Saxon en el `pom.xml`): **XSLT 1.0**. Pasa a la XSLT el parámetro `language-code`, tomado de la variable `LANG`.
- **Caché.** Las exportaciones quedan en caché: un cambio de la XSLT no se ve hasta regenerarlas.
- **Docker.** Ninguna mención en el repositorio.

`respaldo/exportar_iso19139.py` reproduce en Python las dos conversiones, para que el respaldo dé la misma salida que el exportador interno.

## Exportadores geográficos existentes (descartados)

- [gdcc/exporter-iso19115-3](https://github.com/gdcc/exporter-iso19115-3): exportador Java (Maven), formato `iso19115_3`, **ISO 19115-3** (`mdb`, `cit`, `mri`…), no ISO 19139. Valida contra `mdb.xsd`. Solo lee `citation` y los campos del bloque `geospatial` estándar de Dataverse. No es cosechable (`isHarvestable()` = `false`). Tiene 14 *commits* (el último el 15/06/2026), no tiene README ni *releases*.
- [gdcc/dataverse-geo-exporter](https://github.com/gdcc/dataverse-geo-exporter): exportador Java, formato `geo`, que convierte la salida ISO 19115-3 del anterior en un JSON para geoportales (XSLT con Saxon). Tiene 2 *commits* (el último el 27/07/2026) y no tiene licencia.
- No se encontró ningún exportador ISO 19139 para Dataverse (búsqueda en GitHub, 29/11/2026).

Se descartan porque no producen ISO 19139, no leen los bloques del Instituto (`geographic`, `institutional`, `externalReferences`) y tienen poco uso.

## GeoNetwork

No verificado: la página de la documentación de GeoNetwork sobre el cosechador OAI-PMH devolvió 404 el 29/11/2026. Hay que comprobar con el geoportal destino qué protocolo y qué prefijo aceptan (OAI-PMH con `iso19139`, CSW…).

## Del proyecto (fuentes internas)

- `testGeonetwork/mapping/export_iso.csv` (07/11/2026): estado de exportación de cada fila del crosswalk.
- `preparingMigration/destino/exportacion_desde_dataverse.md` (05/11/2026): método común para todas las fuentes.
- `testGeonetwork/04_mapping.qmd`, «Roles en la exportación ISO 19139»: tabla de roles; códigos de 2014 conservados (propuesta del 18/11/2026, `open_questions.csv`, fila `roles-iso`).
- Hoja `dvmetadatablock_geographic` del Excel de definición de los metadatos (`…_20261112.xlsx`), columna `iso19139`.
- `preparingMigration/destino/textos_html_textbox.md`: los campos `textbox` se guardan en HTML.
