# Mapa de exportación EML (`mapa_exportacion_eml.csv`)

*29/11/2026, elaborado por script a partir de estas fuentes: los TSV finales de los bloques (`dataverse_implementation/metadatablocks/` de este repositorio, commit `ab28414`, 12/11/2026); `testCeiba/mapping/crosswalk.csv` (columnas `eml_source`, `export_eml`, `export_note`, revisadas por Marius el 10/11/2026 como propuesta); los 2 JSON de carga de ejemplo de Ceiba (`preparingMigration/ceiba/codigo_migracion/ejemplos/`).*

*Actualizado el 02/12/2026: módulo `dataverse_implementation/exportacion/eml/` del repositorio. El mapa **se mantiene a mano** (el crosswalk de `testCeiba` y los JSON de carga no son dependencias): se edita a medida que se toman las decisiones pendientes y se comprueba con `verificar_mapa.py` (en esta misma carpeta) contra los TSV de los bloques, contra `../transformer.xsl` y `../empaquetado/crear_dwca.py` (columna `en_exportacion`) y, si se quiere, contra los bloques de una instalación de Dataverse por la API. Se quitó la columna `visible`: la visibilidad de los campos en el formulario no influye en la exportación.*

## Contenido

Una fila por campo de los 5 bloques de la colección `biologico` (`citation`, `geospatial`, `biologicalMetadata`, `externalReferences`, `institutional`): 156 filas, 27 de ellas campos compuestos (contenedores).

Estados (columna `export_eml` del crosswalk): no aplica 60, con regla 32, contenedor 27, directo 20, regenerado por el IPT 9, parcial 8. El crosswalk de Ceiba no tiene filas «pendiente» ni vacías.

## Columnas

- `block`, `field`, `parent`, `fieldType`, `allowmultiples`, `required`: copiados del TSV del bloque.
- `valores_ejemplos`: fotografía del 29/11/2026, no se actualiza desde este repositorio: número de valores del campo en los 2 JSON de carga de ejemplo; solo indica si el campo se usa.
- `en_exportacion`:
  - `eml.xml`: lo escribe `../transformer.xsl`;
  - `informe`: lo da el informe de `../empaquetado/crear_dwca.py` (nombre corto, tipo y subtipo del recurso, que se escriben al crearlo en el IPT y no son elementos del EML);
  - `no`.
- `estado`, `regla`, `ruta_eml`: `export_eml`, `export_note` y `eml_source` del crosswalk (rutas relativas a `eml:eml`; varias separadas por ` | `).

De los campos con estado `directo`, `con regla` o `parcial`: 57 van en `eml.xml`, 3 en el informe, 0 sin exportar. La XSLT escribe además `authorAffiliation` (como `organizationName` del `creator`) cuando tiene valor, aunque la migración de Ceiba no lo llena (corregido en el mapa el 02/12/2026: decía `no`).

## Lo que falta decidir o completar

### 1. Lo que se pierde en la exportación (ya documentado en `reversibilidad_eml.md`)

- **Roles.** Los tipos de colaborador compartidos no devuelven el rol original: `Data Curator` sale como `curator` (era `curator` o `processor`) y `Related Person` como `user` (era `user`, `publisher`, `programmer`, `distributor` o sin rol). Los `associatedParty` con rol `author`, `pointOfContact` o `metadataProvider` salen como `creator`, `contact` o `metadataProvider`.
- **Datos de las personas.** Cargo (`positionName`), dirección, teléfono, y el correo de quien no es contacto, no se migraron y no vuelven.
- **Coberturas taxonómicas.** Si había varias, se exportan en una sola.
- **Cita.** Se exporta la que construye Dataverse (autores, año, título, editor, DOI), no el texto escrito a mano en el IPT.
- **No se migraron y no vuelven:** unidades curatoriales, logo del recurso, frecuencia de actualización (`maintenance`).

### 2. Partes de la XSLT por completar (marcadas `PENDIENTE` en `transformer.xsl`)

- **Acceso interno o restringido.** Texto de `intellectualRights` cuando no hay licencia. Ahora es «Acceso: <categoría> (hasta <fecha>). <justificación>». El texto original de Ceiba (p. ej. «La I2D se compromete a no compartir la información…») no está en el JSON de carga de ejemplo.
- **`award` de EML 2.2.0.** Se puede rehacer leyendo las etiquetas fijas de `projectFunding` («Financiador: …; Número: …»).
- **Otros tipos de colaborador.** Los que la migración de Ceiba no usa (`Funder`, `Sponsor`, `Research Group`, `Other`…) se exportan como `user` por defecto: datasets creados después en Dataverse.
- **Idiomas** distintos de español, inglés, portugués y francés.

### 3. Campos con valores en los ejemplos que no se exportan

| Bloque | Campo | Estado | Regla (`export_note`) |
|---|---|---|---|
| `citation` | `otherIdAgency` | regenerado por el IPT | El IPT construye el packageId. |
| `citation` | `otherIdValue` | regenerado por el IPT | El IPT construye el packageId. |
| `citation` | `dsDescriptionDate` | regenerado por el IPT | El IPT escribe pubDate al publicar. |
| `citation` | `subject` | no aplica | Sin fuente: nada que exportar. |
| `citation` | `producerAbbreviation` | no aplica | Sin fuente: nada que exportar. |
| `citation` | `producerLogoURL` | no aplica | Sin fuente: nada que exportar. |
| `citation` | `distributionDate` | regenerado por el IPT | El IPT escribe pubDate al publicar. |
| `externalReferences` | `externalReferenceNote` | no aplica | Sin fuente: nada que exportar. |
| `institutional` | `projectShortName` | no aplica | EML no tiene nombre corto del proyecto. |
| `institutional` | `contractCode` | no aplica | Derivado del texto de financiación, que sigue entero en projectFunding. |
| `institutional` | `contractorName` | no aplica | El cargo sigue en positionName del EML; contractor no se exporta. |

### 4. Hallazgo para la migración

El EML original de `escarabajos_deltochilum_lista` tiene nombres científicos en cursiva (`<emphasis>Deltochilum</emphasis>`). El JSON de carga de ejemplo del 25/11/2026 no tiene `<em>`, cuando la regla de los textos HTML (10/11/2026, `destino/textos_html_textbox.md`) dice que `<emphasis>` → `<em>`. La XSLT sí convierte `<em>` → `<emphasis>` (probado con un texto de prueba). Si el JSON de carga actual tampoco lo tiene, la cursiva se pierde en la migración y no en la exportación: hay que comprobarlo en la migración.
