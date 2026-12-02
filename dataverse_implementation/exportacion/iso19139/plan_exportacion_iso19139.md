# Plan: exportación ISO 19139 de los datasets geográficos desde Dataverse 6.10.1

*29/11/2026. Preparado con una instalación local de prueba de Dataverse 6.10.1, con el material de `testGeonetwork` (`mapping/export_iso.csv`, `crosswalk.csv`, `gn_variables.csv`, tabla de roles de `04_mapping.qmd`), la columna `iso19139` del Excel de definición de los metadatos (`…_20261112.xlsx`) y la documentación de Dataverse 6.10 y del exporter-transformer de GDCC leída el 29/11/2026 (detalle en `referencias.md`). Nada de esto está instalado todavía. Prioridad baja: no bloquea la migración.*

*Actualizado el 02/12/2026: la carpeta pasa a ser el módulo `dataverse_implementation/exportacion/iso19139/` del repositorio `integracion-metadatos`; las rutas de este documento son relativas a esa carpeta. Los ejemplos llevan datos personales ficticios (`pruebas/anonimizar_ejemplos.py`). Las decisiones de Marius se presentan como propuestas, para validar con el equipo.*

## 1. Objetivo y propuestas

Después de la migración, los conjuntos de datos de GeoNetwork están en la colección `geog` de Dataverse. Hay que poder volver a publicar sus metadatos en ISO para dos usos:

- **descarga por dataset**: el registro ISO de un dataset, desde su página o por la API;
- **cosecha por un geoportal**: que un geoportal (otro GeoNetwork, una IDE…) recoja los registros de Dataverse.

Propuestas de Marius (29/11/2026), para validar con el equipo:

- formato **ISO 19139** (`gmd`/`gco`), el mismo de los registros de GeoNetwork 3.2.2, en el que ya se basan `export_iso.csv` y la columna `iso19139` del Excel;
- producido **dentro de Dataverse** si se puede, con un script externo como respaldo;
- roles: se conservan los códigos de ISO 19115-1:2014 (propuesta del 18/11/2026, fila `roles-iso` de `open_questions.csv`).

## 2. Qué ofrece Dataverse 6.10.1

- **No hay exportador ISO.** Los formatos incluidos son `Datacite`, `dataverse_json`, `ddi`, `dcterms`, `oai_dc`, `oai_datacite`, `oai_ddi`, `OAI_ORE`, `schema.org` y `croissant`.
- **Exportadores externos.** Son JAR en la carpeta de `dataverse.spi.exporters.directory` (función «experimental» desde 5.14). Un dataset se exporta al publicarse, y las exportaciones se regeneran con `/api/admin/metadata/reExportAll`. Por la API, un borrador se puede exportar con un token.
- **El exporter-transformer de GDCC** es un JAR ya compilado que permite definir exportadores con carpetas: `config.json` más una XSLT, un script Python o una transformación JSON. **No hay que compilar Java.** La XSLT recibe el `dataverse_json` del dataset convertido a XML (raíz `<root>`, bloques y campos por su nombre). El procesador es el del JDK, así que la XSLT es **1.0**.
- **Exportadores ISO existentes:** `gdcc/exporter-iso19115-3` produce ISO 19115-3 (no 19139) y solo lee `citation` y el bloque `geospatial` estándar. No se encontró ninguno en ISO 19139. Se descarta.
- **OAI-PMH** (`/oai`) solo ofrece los datasets **publicados**, y solo los formatos cuyo exportador es cosechable (`harvestable`).

## 3. Enfoque recomendado

**Una sola XSLT 1.0** (`transformer.xsl`) que convierte el `dataverse_json` en un registro `gmd:MD_Metadata`. Se usa de dos maneras y da la misma salida:

1. **dentro de Dataverse (objetivo):** exporter-transformer + carpeta `iso19139/` (`config.json`: formato `iso19139`, `application/xml`, cosechable). El formato aparece en el menú de exportación de cada dataset, en `/api/datasets/export?exporter=iso19139` y, si funciona, en OAI-PMH;
2. **respaldo (script externo):** `respaldo/exportar_iso19139.py` descarga el `dataverse_json` por la API, hace las mismas conversiones que el exporter-transformer y aplica la misma XSLT. No instala nada en Dataverse, pero así los registros no se ven en la página ni se pueden cosechar.

El exportador vale para toda la instalación: un dataset de `biologico` o `biocultural` también tendrá un registro ISO, mínimo (citación, contactos, extensión geográfica). Ver la decisión 5.2.

## 4. Lo que ya está preparado (esta carpeta)

| Material | Estado |
|---|---|
| `mapa/mapa_exportacion_iso19139.csv` + `.md` | Una fila por campo de los 5 bloques de `geog` (164), con el XPath ISO, la regla, el estado de `export_iso.csv`, si la XSLT ya lo exporta y cuántos valores tiene en los 636 registros migrados. Lista de lo que falta decidir. Se mantiene a mano; `mapa/verificar_mapa.py` lo comprueba contra los TSV de los bloques, la XSLT y, opcionalmente, los bloques de una instalación. |
| `transformer.xsl` | Exporta **61 de los 81 campos** que llena la migración de GeoNetwork: citación (título, títulos alternativos, fechas, DOI, autores, productores, colaboradores con sus roles), resumen, propósito, `credit` y `supplementalInformation` (separados de `notesText`), estado, contactos, mantenimiento, imagen de muestra, palabras clave agrupadas por tipo o tesauro, licencia, representación espacial (vectorial y ráster), resolución, idioma, `topicCategory`, software, extensión (bbox y periodo), sistemas de referencia, contenido de los ráster, formatos, distribuidores, enlaces (página del dataset y referencias externas), calidad y linaje. Los textos HTML se pasan a texto. **Probada sin conexión** con `lxml` en los 4 ejemplos: salida bien formada, sin HTML ni elementos vacíos. **No validada contra el XSD de ISO 19139 ni probada dentro de Dataverse.** |
| `config.json` | Configuración del exportador. |
| `instalacion_en_docker.md` | Pasos para el set-up Docker «Dataverse 6.10»: volumen y opción JVM en `compose.yml`, reinicio, `reExportAll`, comprobaciones, OAI. Sin probar. |
| `respaldo/exportar_iso19139.py` | Script de respaldo (Python + `lxml`): en línea (`--url`, `--coleccion`, token en `DATAVERSE_API_TOKEN`) o sin conexión (`--json`), con validación XSD opcional (`--xsd`). Probado sin conexión con los ejemplos. |
| `ejemplos/` | 4 registros públicos de GeoNetwork, con datos personales ficticios (vectorial, ráster con periodo, con proyecto y periodo, servicio migrado como dataset). Para cada uno: el XML original, el `dataverse_json` simulado (a partir de la transformación de la migración, con un DOI de prueba `10.5072/FK2/EJEMPLOn`), la entrada de la XSLT, la salida ISO y la comparación con el original. |
| `pruebas/comparar_con_original.py` | Compara un registro exportado con el original de GeoNetwork, variable por variable (`gn_variables.csv`): igual, distinto, solo en el original, solo en el exportado. |
| `pruebas/generar_ejemplos.py` | Rehace las entradas de los ejemplos desde el proyecto de la migración de GeoNetwork (con los datos reales). |
| `pruebas/anonimizar_ejemplos.py` | Reemplaza los nombres y correos de las personas de las entradas por valores ficticios. |
| `pruebas/regenerar_ejemplos.sh` | Rehace las salidas de los ejemplos (entrada de la XSLT, registro ISO, comparación). |
| `referencias.md` | Documentación leída: qué está documentado y qué no. |

## 5. Decisiones pendientes (para el equipo)

1. **Completar el mapa** (`mapa/mapa_exportacion_iso19139.md`, sección «Lo que falta decidir»):
   - revisar los 36 campos con estado vacío que la migración llena;
   - actualizar las 17 filas «pendiente» de `export_iso.csv`: remiten a puntos del crosswalk que ya tienen una propuesta desde el 18/11/2026;
   - decidir qué hacer con los 20 campos que la XSLT no exporta todavía (proyecto y contrato del inventario, país, UUID de GeoNetwork, abreviaturas y logos…).
2. **Alcance:** ¿se ofrece el formato en toda la instalación (registros mínimos para `biologico` y `biocultural`) o la XSLT debe producir el registro solo para los datasets con el bloque `geographic`?
3. **Identificador del registro** (`gmd:fileIdentifier`): ahora es el DOI. Para un geoportal que ya tiene los registros de GeoNetwork, conservar el **UUID de GeoNetwork** (guardado en `externalReferenceOtherId`) en los datasets migrados permitiría actualizar sus registros en lugar de duplicarlos. ¿DOI para todos, o UUID para los migrados y DOI para los nuevos?
4. **Fechas de la citación:** la XSLT exporta `productionDate` como `creation`, `distributionDate` como `publication`, y la fecha de publicación del dataset en Dataverse como `revision`. ¿Es lo que se quiere?
5. **Ráster:** los registros de GeoNetwork usan `gmd:MD_Georectified` (variables `georect_*`). La XSLT escribe `gmd:MD_GridSpatialRepresentation`, porque el bloque `geographic` no guarda los datos propios de `MD_Georectified` (puntos de esquina, punto central). ¿Se acepta?
6. **Condiciones de acceso:** la XSLT pone `accessType` en `otherConstraints`. ¿Se exporta o se omite?
7. **Rol del tipo «Other»** de `contributorType`: la tabla del equipo no lo define. La XSLT usa `collaborator`.
8. **Archivos del dataset:** ¿se añaden como enlaces de descarga (`gmd:onLine`) además de la página del dataset?
9. **Geoportal destino:** cuál cosecha, con qué protocolo (OAI-PMH, CSW) y qué prefijo o esquema acepta. Que GeoNetwork coseche OAI-PMH con `iso19139` no se pudo verificar (página de la documentación caída el 29/11/2026).

## 6. Fases

Responsables por asignar. Cada fase dice qué entrega y cómo se comprueba.

| Fase | Trabajo | Entrega / comprobación |
|---|---|---|
| **0. Prerrequisitos** | Descargar el JAR del exporter-transformer (última versión). Conseguir los XSD de ISO 19139 (por ejemplo del plugin `iso19139` de GeoNetwork, con su schematron). Tener datasets de prueba publicados en `geog`, en una instancia de prueba (algunos registros de la migración de GeoNetwork). | JAR y esquemas en una carpeta conocida; datasets de prueba publicados. |
| **1. Instalación de prueba** | Seguir `instalacion_en_docker.md` en una instancia de prueba. Instalar primero también el ejemplo `debug-xml` del exporter-transformer, para ver la entrada real de la XSLT. | `GET /api/datasets/export?exporter=iso19139&persistentId=…` responde. El formato está en el menú de exportación. La entrada real (Debug XML) es igual a `ejemplos/*/entrada_xslt.xml`, o se anotan las diferencias. Punto a mirar: los compuestos no repetibles (`gridSpatialRepresentation`, `access`). |
| **2. Validación** | Validar las exportaciones contra el XSD (`exportar_iso19139.py --xsd`, o `xmllint`) y, si existe, el schematron de GeoNetwork. Corregir la XSLT. | 0 errores de esquema en los datasets de prueba. |
| **3. XSLT completa** | Tomar las decisiones de la sección 5 y completar la XSLT. Las partes marcadas `PENDIENTE` en `transformer.xsl` son las de las decisiones 5.1 a 5.8. | `mapa/mapa_exportacion_iso19139.csv` actualizado y sin diferencias con `mapa/verificar_mapa.py`: todo campo con valores tiene `en_xslt` = `sí` o un estado `no aplica` justificado. |
| **4. Ida y vuelta** | Para los datasets de prueba, comparar cada exportación con el XML original de GeoNetwork (`pruebas/comparar_con_original.py`). | Cada diferencia queda clasificada: pérdida esperada (`parcial` / `no aplica` en el mapa), decisión tomada (sección 5), o error que se corrige. |
| **5. Cosecha** | Activar el servidor OAI (`:OAIServerEnabled`), crear un conjunto con `geog` y probar `ListMetadataFormats`, `ListRecords&metadataPrefix=iso19139` y `GetRecord`. Luego, una cosecha de prueba desde el geoportal destino o desde un GeoNetwork de prueba. | `iso19139` en `ListMetadataFormats`. Los registros publicados se cosechan y los borradores no. El geoportal muestra los registros. Si `iso19139` no aparece por OAI, ver «Riesgos». |
| **6. Producción y documentación** | Llevar el exportador al set-up definitivo (carpeta `exporters/`, `compose.yml`). Ejecutar `reExportAll` después de cada cambio de la XSLT. Documentar en el README del set-up. | Formato disponible en producción; README actualizado. |

## 7. Verificación final

- **Descarga:** todo dataset publicado de `geog` tiene su exportación `iso19139` (API y menú). Con un token, también los borradores por la API.
- **Esquema:** todas las exportaciones validan contra el XSD de ISO 19139 (y el schematron, si se adopta).
- **Ida y vuelta:** en una muestra de registros migrados (los 4 tipos de los ejemplos como mínimo), cada diferencia con el original de GeoNetwork está explicada.
- **Cosecha:** el geoportal destino cosecha el conjunto `geog` sin errores.
- **Respaldo:** `exportar_iso19139.py` da el mismo XML que el exportador interno para el mismo dataset (sirve también de prueba de la XSLT fuera de Dataverse).

## 8. Riesgos

- **Función experimental:** los exportadores externos están marcados así en la guía de Dataverse; hay que volver a probarlos en cada actualización de Dataverse.
- **Poco uso:** el exporter-transformer tiene pocos usuarios (1 estrella en GitHub el 29/11/2026). Si falla en 6.10.1, queda el script de respaldo.
- **OAI-PMH y `XMLExporter`:** el exporter-transformer implementa `Exporter` y no `XMLExporter`, que es la interfaz que declara el *namespace* y el esquema del formato. Puede que Dataverse no lo ofrezca por OAI aunque sea `harvestable`. En ese caso, para la cosecha haría falta un exportador Java pequeño que implemente `XMLExporter` y aplique la misma `transformer.xsl`. Sería trabajo de desarrollo, con la XSLT ya hecha.
- **Caché:** las exportaciones se guardan en caché; después de cambiar la XSLT hay que ejecutar `reExportAll`.
- **Borradores:** no se cosechan. Los datasets que se cargan como borrador (regla DRAFT de la migración) no salen por OAI hasta publicarse.
- **Compuestos no repetibles:** la conversión previa del exporter-transformer (`map_metadata_fields.js`) no tiene un caso explícito para ellos (`gridSpatialRepresentation`, `access`). Hay que comprobarlo en la fase 1.
