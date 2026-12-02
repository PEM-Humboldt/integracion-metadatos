# Mapa de exportación ISO 19139 (`mapa_exportacion_iso19139.csv`)

*29/11/2026, elaborado por script a partir de estas fuentes: los TSV finales de los bloques (`dataverse_implementation/metadatablocks/` de este repositorio, commit `ab28414`, 12/11/2026); `testGeonetwork/mapping/export_iso.csv` (07/11/2026), `crosswalk.csv` y `gn_variables.csv`; la columna `iso19139` de la hoja `dvmetadatablock_geographic` del Excel de definición (`…_20261112.xlsx`); los 636 registros de GeoNetwork transformados (`testGeonetwork/data/dataverse_fields/`).*

*Actualizado el 02/12/2026: módulo `dataverse_implementation/exportacion/iso19139/` del repositorio. El mapa **se mantiene a mano** en el repositorio (el Excel y `testGeonetwork` no son dependencias): se edita a medida que se toman las decisiones pendientes y se comprueba con `verificar_mapa.py` (en esta misma carpeta) contra los TSV de los bloques, contra `../transformer.xsl` (columna `en_xslt`) y, si se quiere, contra los bloques de una instalación de Dataverse por la API. Se quitó la columna `visible`: la visibilidad de los campos en el formulario no influye en la exportación (los campos ocultos también se guardan y se exportan).*

## Contenido

Una fila por campo de los 5 bloques de la colección `geog` (`citation`, `geospatial`, `geographic`, `externalReferences`, `institutional`): 164 filas, de las que 30 son campos compuestos (contenedores) y 134 campos con valor. 81 de esos campos tienen algún valor en los registros migrados de GeoNetwork.

## Columnas

- `block`, `field`, `parent`, `fieldType`, `allowmultiples`, `required`: copiados del TSV del bloque.
- `valores_geog`: fotografía del 29/11/2026, no se actualiza desde este repositorio: número de valores del campo en los 636 registros migrados (un campo repetible cuenta una vez por valor); 0 = la migración no lo llena.
- `en_xslt`: `sí` si `../transformer.xsl` ya lo exporta.
- `estado`, `regla`: columnas `export_iso` y `export_note` de `export_iso.csv` (`directo`, `con regla`, `parcial`, `pendiente`, `no aplica`, vacío = sin revisar); `contenedor` para los campos compuestos, que no tienen fila allí.
- `xpath_iso19139`: dónde va el valor en el registro ISO. Para `geographic`, la columna `iso19139` del Excel; para los demás bloques, el XPath de las variables de origen (`gn_variables.csv`), separadas por ` | ` cuando son varias.
- `origen_xpath`: de dónde sale `xpath_iso19139` (`columna iso19139`, `crosswalk + gn_variables`, `sin XPath (dato del inventario I2D, no del registro ISO)`, `sin fuente`).
- `variables_origen`: las variables de GeoNetwork del crosswalk (`source_vars`).

## Lo que falta decidir o completar

### 1. Estado de exportación sin revisar (36 campos llenados por la migración)

`export_iso.csv` tiene 40 filas vacías. Estas son las que tienen valores en los registros migrados, así que son las primeras que hay que revisar:

| Bloque | Campo | Valores | En la XSLT |
|---|---|---|---|
| `citation` | `alternativeTitle` | 415 | sí |
| `citation` | `alternativeURL` | 50 | no |
| `citation` | `authorName` | 971 | sí |
| `citation` | `datasetContactAffiliation` | 1686 | sí |
| `citation` | `dsDescriptionValue` | 636 | sí |
| `citation` | `language` | 636 | sí |
| `citation` | `distributorAffiliation` | 41 | sí |
| `citation` | `distributorURL` | 3 | sí |
| `geospatial` | `geographicCoverageDescription` | 8 | sí |
| `geospatial` | `country` | 636 | no |
| `geographic` | `geogStartDate` | 24 | sí |
| `geographic` | `geogEndDate` | 24 | sí |
| `geographic` | `geogSoftwareName` | 1435 | sí |
| `geographic` | `geogSoftwareVersion` | 1181 | sí |
| `geographic` | `referenceSystemIdentifier` | 565 | sí |
| `geographic` | `distributionFormat` | 625 | sí |
| `geographic` | `geogOnlineService` | 34 | no |
| `geographic` | `resolutionDistanceValue` | 151 | sí |
| `geographic` | `resolutionDistanceUnit` | 151 | sí |
| `geographic` | `attributeDescription` | 191 | sí |
| `geographic` | `pathrowReference` | 9 | no |
| `geographic` | `pathrow` | 13 | no |
| `geographic` | `geographicQualityControl` | 532 | sí |
| `geographic` | `lineage` | 595 | sí |
| `geographic` | `illustrationDescription` | 70 | sí |
| `geographic` | `illustrationFormat` | 623 | sí |
| `externalReferences` | `externalReferenceType` | 840 | no |
| `externalReferences` | `citationText` | 840 | sí |
| `externalReferences` | `externalReferenceURL` | 833 | sí |
| `externalReferences` | `externalReferenceOtherId` | 699 | no |
| `externalReferences` | `externalReferenceNote` | 691 | sí |
| `externalReferences` | `externalFileFormat` | 99 | sí |
| `institutional` | `projectName` | 109 | no |
| `institutional` | `projectID` | 177 | no |
| `institutional` | `contractCode` | 129 | no |
| `institutional` | `contractorName` | 129 | no |

### 2. Filas «pendiente» que ya no lo están (17 campos)

En `export_iso.csv`, `pendiente` remite a una decisión pendiente del crosswalk, pero desde el 18/11/2026 `crosswalk.csv` ya no tiene ninguna fila en «decisión pendiente». `export_iso.csv` es del 07/11/2026 y no se actualizó: hay que revisar estas filas con las propuestas del crosswalk (autores desde `credit`, contactos sin correo → i2d@humboldt.org.co, proyectos y contratos desde el inventario I2D, `accessType`…):

| Bloque | Campo | Valores | En la XSLT |
|---|---|---|---|
| `citation` | `authorAffiliation` | 0 | sí |
| `citation` | `authorIdentifierScheme` | 583 | sí |
| `citation` | `authorIdentifier` | 583 | no |
| `citation` | `datasetContactEmail` | 2645 | sí |
| `citation` | `keywordVocabularyURI` | 50 | sí |
| `citation` | `producerAffiliation` | 1005 | sí |
| `citation` | `producerAbbreviation` | 10 | no |
| `citation` | `producerURL` | 10 | sí |
| `citation` | `producerLogoURL` | 10 | no |
| `citation` | `distributorAbbreviation` | 560 | no |
| `citation` | `distributorLogoURL` | 560 | no |
| `citation` | `relatedMaterial` | 0 | no |
| `citation` | `relatedDatasets` | 0 | no |
| `geospatial` | `city` | 0 | no |
| `institutional` | `projectShortName` | 176 | no |
| `institutional` | `projectDescription` | 109 | no |
| `institutional` | `accessType` | 632 | sí |

### 3. Campos llenados por la migración que la XSLT todavía no exporta (20)

| Bloque | Campo | Valores | Origen del XPath |
|---|---|---|---|
| `citation` | `alternativeURL` | 50 | crosswalk + gn_variables |
| `citation` | `authorIdentifier` | 583 | sin fuente |
| `citation` | `dsDescriptionDate` | 598 | crosswalk + gn_variables |
| `citation` | `subject` | 636 | sin fuente |
| `citation` | `producerAbbreviation` | 10 | sin fuente |
| `citation` | `producerLogoURL` | 10 | sin fuente |
| `citation` | `distributorAbbreviation` | 560 | sin fuente |
| `citation` | `distributorLogoURL` | 560 | sin fuente |
| `geospatial` | `country` | 636 | sin fuente |
| `geographic` | `geogOnlineService` | 34 | columna iso19139 |
| `geographic` | `pathrowReference` | 9 | columna iso19139 |
| `geographic` | `pathrow` | 13 | columna iso19139 |
| `externalReferences` | `externalReferenceType` | 840 | sin fuente |
| `externalReferences` | `externalReferenceOtherId` | 699 | crosswalk + gn_variables |
| `institutional` | `projectName` | 109 | sin XPath (dato del inventario I2D, no del registro ISO) |
| `institutional` | `projectShortName` | 176 | sin XPath (dato del inventario I2D, no del registro ISO) |
| `institutional` | `projectID` | 177 | sin XPath (dato del inventario I2D, no del registro ISO) |
| `institutional` | `projectDescription` | 109 | sin XPath (dato del inventario I2D, no del registro ISO) |
| `institutional` | `contractCode` | 129 | sin XPath (dato del inventario I2D, no del registro ISO) |
| `institutional` | `contractorName` | 129 | sin XPath (dato del inventario I2D, no del registro ISO) |

Notas:
- `institutional` (proyecto, contrato, código de contrato) viene del inventario I2D y no tiene lugar en el registro ISO de origen. Opciones: `gmd:aggregationInfo` (proyecto como iniciativa relacionada), palabras clave con el vocabulario «Proyecto», o no exportarlo.
- `country` (siempre «Colombia») podría ir en `gmd:EX_GeographicDescription` o como palabra clave de lugar.
- `geogOnlineService` duplica el protocolo de las referencias externas (`externalFileFormat`), que la XSLT ya usa en `gmd:protocol`.
- `externalReferenceOtherId` contiene el UUID de GeoNetwork: se podría exportar como un segundo `gmd:identifier` o en `gmd:parentIdentifier`, si se quiere conservar el vínculo con el registro original.
- `subject` (vocabulario de Dataverse, siempre «Earth and Environmental Sciences») no tiene equivalente ISO; `topicCategory` ya cumple esa función.
