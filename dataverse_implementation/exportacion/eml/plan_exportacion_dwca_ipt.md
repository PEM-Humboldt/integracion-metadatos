# Plan: exportación de los datasets biológicos de Dataverse 6.10.1 a un IPT (archivo Darwin Core)

*29/11/2026. Preparado con una instalación local de prueba de Dataverse 6.10.1 y con el material de `testCeiba` (`mapping/crosswalk.csv`: columnas `eml_source`, `export_eml`, `export_note`), de `preparingMigration/ceiba/` (`reversibilidad_eml.md`, `personas_roles_dataverse.csv`, JSON de carga de ejemplo), del código de la migración (`dataverse-migration-tools/src/mapeo/ceiba/ceiba_files.py`), de la copia del directorio de datos del IPT Ceiba del 24/11/2026 (solo lectura) y de la documentación del IPT, de GBIF y de Dataverse 6.10 leída el 29/11/2026 (`referencias.md`). Nada de esto está instalado todavía. Prioridad baja: no bloquea la migración. Plan hermano: `../iso19139/plan_exportacion_iso19139.md` (mismo enfoque para los datasets geográficos).*

*Actualizado el 02/12/2026: la carpeta pasa a ser el módulo `dataverse_implementation/exportacion/eml/` del repositorio `integracion-metadatos`; las rutas de este documento son relativas a esa carpeta. Se releyeron la guía de texto de Darwin Core (TDWG, versión del 13/10/2026), la guía de archivos Darwin Core y la de gestión de recursos del IPT, y se descargaron los esquemas oficiales (nueva sección 3 bis). Con ellos: `eml.xml` y `meta.xml` se validan contra los XSD (`pruebas/validar_esquemas.py`); la validación encontró un error en la XSLT (orden de los elementos de `collection`), ya corregido; `crear_dwca.py` hace además las comprobaciones del validador de GBIF que le faltaban. El mapa se mantiene a mano y lo comprueba `mapa/verificar_mapa.py` (sin la columna de visibilidad). Los ejemplos llevan datos personales ficticios (`pruebas/anonimizar_ejemplos.py`). Las decisiones de Marius se presentan como propuestas, para validar con el equipo.*

## 1. Objetivo y propuestas

Después de la migración, los conjuntos de datos del IPT Ceiba están en la colección `biologico` de Dataverse. Puede hacer falta volver a publicarlos en un IPT, y por él en GBIF. Un IPT recibe un **archivo Darwin Core (DwC-A)**: un `.zip` con los archivos de datos (núcleo y extensiones), `meta.xml` (qué término tiene cada columna) y `eml.xml` (los metadatos).

Lo que hay en Dataverse después de la migración de Ceiba:
- **metadatos:** los de la última versión publicada de cada recurso, en los bloques (versión 1.0);
- **datos:** cada archivo de datos del DwC-A, copiado sin cambios como `.tsv` o `.csv` para que pase por la ingesta. La descripción del archivo dice su papel y su tipo de fila («Darwin Core Archive, core: http://rs.tdwg.org/dwc/terms/Occurrence»);
- **no está:** ni `meta.xml`, ni `eml.xml`, ni el `.zip` (propuesta del 25/11/2026 para la migración).

Propuestas de Marius (29/11/2026), para validar con el equipo:
- **vía:** un script rehace un DwC-A válido a partir de Dataverse, y una persona lo carga en el IPT («crear un recurso a partir de un archivo»). Además, el EML se ofrece como formato de exportación de Dataverse, con el mismo mecanismo que el ISO 19139;
- **no se cambia la migración:** `meta.xml` se rehace siempre, a partir de las descripciones y las cabeceras de los archivos.

## 2. Qué ofrecen Dataverse, el IPT y GBIF

- **Dataverse 6.10.1 no tiene exportador EML ni Darwin Core.** El exporter-transformer de GDCC (un JAR ya compilado, ver el plan ISO 19139) permite añadir el EML como formato de exportación con una XSLT 1.0. Un exportador solo produce metadatos: **el DwC-A, que lleva los archivos de datos, no puede ser un formato de exportación**; lo arma un script.
- **Archivos en Dataverse.** Los archivos tabulares se descargan por defecto como `.tab` (la forma de la ingesta). La ingesta puede cambiar valores (`null` → 0 en columnas numéricas), así que **el script siempre descarga el original** (`?format=original`). La descarga de un dataset entero en `.zip` añade un `MANIFEST.TXT` y no es un DwC-A.
- **El IPT:**
  - crea un recurso a partir de un DwC-A (hasta 10 GB) o de un EML solo (recurso de solo metadatos);
  - puede leer fuentes desde una URL;
  - **no tiene una API documentada:** la carga es a mano, recurso por recurso, en la interfaz web;
  - los EML que escribe el IPT actual son EML 2.2.0, perfil GBIF 1.3.
- **GBIF** también puede registrar por su API un dataset cuyo DwC-A está en cualquier servidor web (endpoint `DWC_ARCHIVE`), sin IPT. Queda fuera de este plan.

## 3. Enfoque recomendado

Hay dos piezas, que comparten la misma XSLT:

1. **Exportador EML en Dataverse** (esta carpeta: `config.json` y `transformer.xsl`). Es una carpeta más del exporter-transformer, al lado de la del ISO 19139, con el formato `eml`. El EML de cada dataset aparece en el menú de exportación y en `/api/datasets/export?exporter=eml`. Sirve también para crear o actualizar en el IPT un recurso de solo metadatos.
2. **Script de empaquetado** (`empaquetado/crear_dwca.py`). Para un dataset, de forma solo lectura:
   1. lee el `dataverse_json`;
   2. descarga los archivos de datos en su formato original;
   3. produce `eml.xml`, con la exportación `eml` de Dataverse o aplicando la misma XSLT en local;
   4. **rehace `meta.xml`:**
      - papel y tipo de fila, desde la descripción del archivo, o desde su nombre si no hay descripción;
      - término de cada columna, desde la cabecera y las definiciones de extensiones GBIF del IPT Ceiba;
   5. escribe el `.zip` y un informe: filas por archivo, columnas sin término, las comprobaciones del validador de GBIF (identificadores del núcleo únicos y no vacíos, `coreid` presentes en el núcleo, sin `NULL` ni `\N` literales), y el nombre corto, el tipo y el subtipo del recurso, que hay que escribir al crearlo en el IPT.

   Una persona carga el `.zip` en el IPT, revisa y publica.

El script funciona también sin conexión (un `dataverse_json` y una carpeta con los archivos), que es como se probó.

## 3 bis. Formato de los archivos (documentación oficial, releída el 02/12/2026)

Lo que el script y la XSLT producen, y de dónde sale (detalle en `referencias.md`):

- **`meta.xml`** sigue la [guía de texto de Darwin Core](https://dwc.tdwg.org/text/) (TDWG, versión del 13/10/2026): un solo `<core>` y cero o más `<extension>`; cada uno con `rowType` (URI de la clase), `<files>`/`<location>` (ruta relativa a `meta.xml`) y al menos un `<field>` con `index` y `term` (URI del término); `<id>` en el núcleo y `<coreid>` en cada extensión, obligatorios cuando hay extensiones. Los atributos de formato se escriben como los escribe el IPT: `encoding="UTF-8"`, `fieldsTerminatedBy="\t"`, `linesTerminatedBy="\n"`, `ignoreHeaderLines="1"` y `fieldsEnclosedBy=""` (sin comillas; la guía no dice qué significa un valor vacío, pero es lo que escribe el IPT y lo que acepta). Las columnas sin término conocido quedan fuera de `meta.xml` (el archivo las conserva). Validado contra `tdwg_dwc_text.xsd`.
- **`eml.xml`** sigue el perfil de metadatos GBIF 1.3 (EML 2.2.0, `https://rs.gbif.org/schema/eml-gbif-profile/1.3/eml.xsd`), el que escribe el IPT actual (los EML recientes del IPT Ceiba lo usan; los antiguos usan el perfil 1.1, EML 2.1.1). La página del perfil en el manual del IPT todavía describe el 1.1. Validado contra el XSD del perfil 1.3: la validación encontró `collectionIdentifier` después de `collectionName` (el perfil pide `parentCollectionIdentifier`, `collectionIdentifier`, `collectionName`, y que `collectionIdentifier` no esté vacío); corregido el 02/12/2026.
- **Archivos de datos:** texto delimitado por tabuladores en UTF-8, con una fila de cabecera, nombres `.txt`, como los del IPT. Las comprobaciones del validador de GBIF que se pueden hacer sin conexión (identificadores del núcleo únicos, filas de extensión cuyo `coreid` está en el núcleo, sin `NULL` ni `\N` literales) las hace `crear_dwca.py` y las escribe en el informe.
- **`.zip`** con los archivos en la raíz (ZIP es uno de los dos formatos que acepta el IPT, con TAR.GZ).
- **Lo que el IPT hace con un DwC-A importado** (si guarda los archivos como fuentes, si rehace las correspondencias desde `meta.xml`, si toma `eml.xml` como metadatos del recurso) **no está documentado** en el manual: se comprueba en la fase 4.

## 4. Lo que ya está preparado (esta carpeta)

| Material | Estado |
|---|---|
| `mapa/mapa_exportacion_eml.csv` + `.md` | Una fila por campo de los 5 bloques de `biologico` (156), con la ruta EML, la regla y el estado del crosswalk de Ceiba y si se exporta (`eml.xml`, informe o no). Lista de lo que falta decidir. Se mantiene a mano; `mapa/verificar_mapa.py` lo comprueba contra los TSV de los bloques, la XSLT, `crear_dwca.py` y, opcionalmente, los bloques de una instalación. |
| `transformer.xsl` | EML 2.2.0, perfil GBIF 1.3. Exporta todos los campos `directo`, `con regla` y `parcial` del crosswalk, salvo los tres que son ajustes del recurso en el IPT (van en el informe):<br>• título, nombre corto;<br>• `creator` / `metadataProvider` / `associatedParty` / `contact`, con la correspondencia de roles del 05/11/2026 invertida;<br>• idioma, resumen y demás textos (HTML → `<para>`, `<em>` → `<emphasis>`, `<a>` → `<ulink>`);<br>• palabras clave por tesauro, licencia;<br>• coberturas geográfica, temporal y taxonómica;<br>• propósito, introducción, agradecimientos;<br>• métodos;<br>• proyecto (personal, financiación, área de estudio, diseño);<br>• cita, bibliografía, colecciones, método de preservación.<br>**Probada sin conexión** en los 2 ejemplos: salida **válida contra el XSD del perfil GBIF 1.3** (02/12/2026, tras corregir el orden de `collection`). **No probada en Dataverse ni importada en un IPT.** |
| `config.json`, `instalacion_en_docker.md` | Configuración del exportador e instalación (remite a la del ISO 19139: el mismo JAR). |
| `empaquetado/crear_dwca.py` | Script de empaquetado (Python + `lxml`), en línea (solo lectura) o sin conexión. Probado sin conexión: en los 2 ejemplos, el DwC-A rehecho es **igual al original del IPT** en archivos, papeles, tipos de fila, términos de cada columna y filas de datos. |
| `empaquetado/extensiones/` | Las 20 definiciones de extensiones GBIF del IPT Ceiba (nombre corto → término). |
| `pruebas/comparar_dwca.py`, `pruebas/comparar_eml.py`, `pruebas/crosswalk_eml.csv` | Comparación del DwC-A rehecho con el original (archivos, `meta.xml`, filas) y del EML exportado con el original, ruta por ruta del crosswalk. |
| `pruebas/validar_esquemas.py` | Validación de `eml.xml` (perfil GBIF 1.3) y `meta.xml` (guía de texto de Darwin Core) contra los XSD oficiales, también dentro de un `.zip`. |
| `pruebas/generar_ejemplos.py` | Rehace las entradas de los ejemplos desde la copia del IPT Ceiba y los JSON de carga (con los datos reales). |
| `pruebas/anonimizar_ejemplos.py` | Reemplaza los nombres, correos y ORCID de las personas de las entradas por valores ficticios. |
| `pruebas/regenerar_ejemplos.sh` | Rehace las salidas de los ejemplos (DwC-A, informe, comparaciones). |
| `ejemplos/` | 2 recursos públicos del IPT Ceiba, con datos personales ficticios: una lista de especies (núcleo Taxon + extensión Distribution) y registros biológicos (núcleo Occurrence). Cada uno tiene:<br>• `original/`: el `eml-<v>.xml` y el `dwca-<v>.zip`;<br>• `dataverse/`: el `dataverse_json` simulado (JSON de carga de la migración, DOI de prueba `10.5072/FK2/DWCAn`) y los archivos tal como los carga la migración;<br>• `salida/`: el `dwca.zip` rehecho, su `eml.xml` y `meta.xml`, el informe y las dos comparaciones. |
| `referencias.md` | Documentación leída: lo verificado y lo no verificado. |

## 5. Decisiones pendientes (para el equipo)

1. **Mismo dataset de GBIF o uno nuevo.** Los recursos de Ceiba ya están en GBIF, con su propio DOI de GBIF/SiB. ¿Se vuelven a publicar como **el mismo dataset de GBIF** (el IPT permite asociar un recurso a un dataset ya registrado) o como datasets nuevos? Lo primero evita duplicados en GBIF.
2. **Qué IPT:** el IPT Ceiba (si sigue en servicio) u otro.
3. **Versiones.** Dataverse tiene solo la última versión de cada recurso (1.0). El IPT empieza su propia numeración, y las versiones anteriores del IPT Ceiba no vuelven.
4. **Acceso interno o restringido.** Qué texto de derechos se escribe cuando no hay licencia (ver `mapa/mapa_exportacion_eml.md`, sección 2), y si esos datasets se publican en el IPT o no.
5. **Las pérdidas conocidas** de `reversibilidad_eml.md`: roles que no vuelven, datos de las personas, varias coberturas taxonómicas, cita escrita a mano. ¿Se aceptan?
6. **Columnas sin término conocido.** El script las informa y las deja fuera de `meta.xml`. ¿Se corrigen a mano o se aceptan así?
7. **Alcance del formato EML:** ¿en toda la instalación o solo para `biologico`? En las otras colecciones da un EML incompleto.
8. **Cursiva de los nombres científicos.** El JSON de carga de ejemplo no la tiene (ver `mapa/mapa_exportacion_eml.md`, sección 4). Hay que comprobar el JSON de carga actual de la migración.

## 6. Fases

Responsables por asignar.

| Fase | Trabajo | Entrega / comprobación |
|---|---|---|
| **0. Prerrequisitos** | Un IPT de prueba, configurado contra el entorno de pruebas de GBIF (UAT), nunca el de producción. Los esquemas oficiales (`pruebas/validar_esquemas.py --descargar`). Datasets de `biologico` cargados en una instancia de prueba de Dataverse. | IPT de prueba disponible; algunos datasets migrados, con archivos. |
| **1. Exportador EML** | Instalar esta carpeta junto a `../iso19139/` (mismo JAR), regenerar las exportaciones. | `GET /api/datasets/export?exporter=eml&persistentId=…` responde; la entrada real de la XSLT es igual a la de los ejemplos. |
| **2. Validación del EML** | Validar las exportaciones reales con `pruebas/validar_esquemas.py` (ya hecho con los ejemplos) y corregir la XSLT. | 0 errores de esquema en los datasets de prueba. |
| **3. Empaquetado en línea** | `crear_dwca.py --url … --pid …` sobre datasets migrados (con un token para los restringidos), comparando con el DwC-A original del IPT Ceiba (`pruebas/comparar_dwca.py`). Probar los tipos de núcleo (Occurrence, Taxon, Event) y las extensiones más frecuentes (MeasurementOrFact, ResourceRelationship, Distribution, TypesAndSpecimen). | DwC-A iguales al original en datos y términos; avisos revisados. Validación del `.zip` con `pruebas/validar_esquemas.py` y con el [validador de GBIF](https://www.gbif.org/tools/data-validator). |
| **4. Carga en el IPT de prueba** | Crear un recurso a partir del `.zip`, con el nombre corto, el tipo y el subtipo del informe. Revisar qué conserva el IPT (fuentes, correspondencias de columnas, metadatos) y publicar en el entorno de pruebas. Comparar el EML que escribe el IPT con el original (`pruebas/comparar_eml.py`). | Recurso publicado en el IPT de prueba; cada diferencia del EML clasificada (pérdida esperada, decisión tomada o error que se corrige). |
| **5. XSLT completa** | Tomar las decisiones de la sección 5 y completar las partes `PENDIENTE` de `transformer.xsl`. | `mapa/mapa_exportacion_eml.csv` actualizado y sin diferencias con `mapa/verificar_mapa.py`; los campos exportables con `en_exportacion` ≠ `no`. |
| **6. Uso** | Procedimiento escrito para volver a publicar un dataset (o un lote) en el IPT; si son muchos, ver «Riesgos». | Procedimiento en el README del equipo. |

## 7. Verificación final

- **EML:** todo dataset publicado de `biologico` tiene su exportación `eml` y valida contra el XSD del perfil GBIF 1.3.
- **DwC-A:** para una muestra de datasets migrados (todos los tipos de núcleo y las extensiones usadas en Ceiba), el DwC-A rehecho es igual al original en archivos, términos y filas, y pasa el validador de GBIF.
- **IPT:** el IPT de prueba acepta el `.zip` y publica el recurso en el entorno de pruebas de GBIF.
- **Metadatos:** las diferencias entre el EML publicado y el original están todas explicadas en el mapa o en `reversibilidad_eml.md`.

## 8. Riesgos

- **Sin API del IPT.** Cada recurso se carga a mano. Para unos pocos datasets no es un problema; para los unos 1.100 de Ceiba sería mucho trabajo. En ese caso, conviene volver a mirar la publicación directa en GBIF (API de registro con el DwC-A servido desde Dataverse) o automatizar la interfaz del IPT.
- **Exportadores externos de Dataverse.** Son una función experimental (ver el plan ISO 19139). Sin el exportador, el script aplica la XSLT en local.
- **Ingesta.** Descargar siempre con `format=original`: el `.tab` puede tener valores cambiados.
- **Tamaño.** Los datos de Ceiba suman unos 9 GB sin comprimir, y el IPT acepta archivos de hasta 10 GB. Los DwC-A más grandes hay que probarlos aparte.
- **`meta.xml` rehecho:**
  - **valores por defecto.** Un DwC-A con columnas declaradas por valor por defecto (`default` en `meta.xml`, sin columna en el archivo) pierde ese valor, porque la migración no guarda `meta.xml`. Hay que comprobar si alguno de Ceiba los usa;
  - **cabeceras ajenas.** Un archivo cuya cabecera no son los nombres cortos de los términos (datasets creados después en Dataverse) necesita una correspondencia a mano.
- **Identidad en GBIF.** Publicar como datasets nuevos lo que ya está en GBIF crea duplicados (decisión 5.1).
