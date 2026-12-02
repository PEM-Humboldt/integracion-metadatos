# Exportador EML y archivo Darwin Core (DwC-A) para un IPT, desde Dataverse 6.10.1

*29/11/2026; módulo de este repositorio desde el 02/12/2026. Prioridad baja: no bloquea la migración. Módulo hermano: `../iso19139/`.*

Dos piezas para volver a publicar en un IPT (y por él en GBIF) los datasets biológicos que la migración de Ceiba deja en la colección `biologico` de Dataverse:

1. **Exportador EML** (EML 2.2.0, perfil de metadatos GBIF 1.3, el que escribe el IPT actual) para el [exporter-transformer de GDCC](https://github.com/gdcc/exporter-transformer): `config.json` y una XSLT 1.0, sin código Java que compilar. Es la misma mecánica que el exportador ISO 19139 (`../iso19139/`).
2. **Script de empaquetado** (`empaquetado/crear_dwca.py`): un exportador de Dataverse solo produce metadatos, así que el DwC-A (archivos de datos + `meta.xml` + `eml.xml`) lo arma un script, que una persona carga en el IPT.

**Estado: propuesta.** Probado sin conexión con 2 ejemplos: el DwC-A rehecho es igual al original del IPT en archivos, términos y filas; `eml.xml` y `meta.xml` **son válidos contra los esquemas oficiales** (perfil GBIF 1.3 y guía de texto de Darwin Core, comprobado el 02/12/2026). **No está instalado en Dataverse ni probado en un IPT.** Las decisiones pendientes y las fases están en el plan.

**Empezar por `plan_exportacion_dwca_ipt.md`**: objetivo, propuestas, enfoque, formato de los archivos, decisiones pendientes, fases, verificación y riesgos.

## Contenido

| Archivo | Qué es |
|---|---|
| `requirements.txt` | Dependencias de los scripts del módulo (`lxml`), para su entorno virtual (ver «Preparación»). |
| `config.json` | Configuración del exportador (formato `eml`, `application/xml`, no cosechable). |
| `transformer.xsl` | La transformación `dataverse_json` → EML 2.2.0, perfil GBIF 1.3 (XSLT 1.0). |
| `plan_exportacion_dwca_ipt.md` | El plan (documento principal). |
| `instalacion_en_docker.md` | Instalación del exportador (el mismo JAR que el ISO 19139; pasos en `../iso19139/instalacion_en_docker.md`). |
| `referencias.md` | Documentación leída (TDWG, GBIF, IPT, Dataverse 6.10), con lo verificado y lo no verificado. |
| `mapa/mapa_exportacion_eml.md` | Cómo leer el mapa; lo que se pierde, lo que falta completar en la XSLT, un hallazgo para la migración. |
| `mapa/mapa_exportacion_eml.csv` | Mapa campo de Dataverse → ruta EML, con regla, estado y si se exporta (156 filas). Se mantiene a mano. |
| `mapa/verificar_mapa.py` | Comprueba el mapa contra los TSV de los bloques, la XSLT, `crear_dwca.py` y, opcionalmente, una instalación de Dataverse (`--url`). |
| `empaquetado/crear_dwca.py` | Crea el DwC-A de un dataset: archivos de datos originales + `eml.xml` + `meta.xml` rehecho, e informe (con las comprobaciones del validador de GBIF: identificadores del núcleo únicos y no vacíos, `coreid` presentes en el núcleo, sin `NULL` ni `\N` literales). En línea (solo lectura) o sin conexión. Python 3.9+ y `lxml`. |
| `empaquetado/extensiones/` | Las 20 definiciones de extensiones GBIF del IPT Ceiba, que usa `crear_dwca.py` para encontrar el término de cada columna. |
| `pruebas/validar_esquemas.py` | Valida `eml.xml` contra el XSD del perfil GBIF 1.3 y `meta.xml` contra el XSD de la guía de texto de Darwin Core (también dentro de un `.zip`). Los esquemas se descargan una vez (`--descargar`) en `pruebas/esquemas/`, que no va al repositorio. |
| `pruebas/comparar_dwca.py` | Compara un DwC-A rehecho con el original del IPT (archivos, `meta.xml`, filas). Solo biblioteca estándar. |
| `pruebas/comparar_eml.py` | Compara el EML exportado con el original del IPT, ruta por ruta del crosswalk. Requiere `lxml`. |
| `pruebas/crosswalk_eml.csv` | Columnas `block`, `field`, `parent`, `eml_source`, `export_eml` y `export_note` del crosswalk de Ceiba (copia del 29/11/2026), usadas por `comparar_eml.py`. |
| `pruebas/regenerar_ejemplos.sh` | Rehace las salidas de los ejemplos. Ejecutarlo después de cambiar `transformer.xsl` o `crear_dwca.py`. |
| `pruebas/generar_ejemplos.py`, `pruebas/anonimizar_ejemplos.py` | Rehacen las entradas de los ejemplos (ver «Ejemplos y datos personales»). |
| `ejemplos/1_lista_de_especies/` | Recurso `escarabajos_deltochilum_lista` (lista de especies: núcleo Taxon + extensión Distribution). |
| `ejemplos/2_registros_biologicos/` | Recurso `fpv-guajira_peces_flamencos` (registros biológicos: núcleo Occurrence). |

En cada carpeta de ejemplo:

- `original/`: `eml-<v>.xml` y `dwca-<v>.zip` de la última versión publicada en el IPT Ceiba (copia del 24/11/2026);
- `dataverse/`: `dataverse_json_simulado.json` (el dataset tal como lo daría Dataverse, armado con el JSON de carga de la migración y un DOI de prueba `10.5072/FK2/DWCAn`) y `archivos/` (los archivos de datos tal como los carga la migración, `.tsv` sin cambios);
- `salida/`: `dwca.zip` (el DwC-A rehecho), su `eml.xml` y su `meta.xml` (para leerlos sin descomprimir), `informe.json` (el informe de `crear_dwca.py`) y las dos comparaciones con el original (`comparacion_dwca.csv`, `comparacion_eml.csv`).

## Preparación

Los scripts de este módulo (pruebas, respaldo, empaquetado) usan Python 3.9 o más reciente y una sola biblioteca externa, `lxml`. Se instalan en un **entorno virtual propio del módulo**, `.venv/` dentro de esta carpeta (excluido del repositorio por `.gitignore`), para no tocar los otros entornos del repositorio:

```bash
cd dataverse_implementation/exportacion/eml
python3 -m venv .venv
. .venv/bin/activate          # en Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Los comandos de las secciones siguientes se ejecutan desde esta carpeta con el entorno activado (`deactivate` para salir). El exportador instalado en Dataverse no necesita Python.

## Probar sin instalar nada

Desde esta carpeta, con el entorno del módulo activado:

```bash
python3 empaquetado/crear_dwca.py --json ejemplos/1_lista_de_especies/dataverse/dataverse_json_simulado.json \
  --archivos ejemplos/1_lista_de_especies/dataverse/archivos --salida /tmp/dwca.zip
python3 pruebas/comparar_dwca.py ejemplos/1_lista_de_especies/original/dwca-1.1.zip /tmp/dwca.zip /tmp/comparacion_dwca.csv
python3 pruebas/validar_esquemas.py --descargar /tmp/dwca.zip     # --descargar solo la primera vez
# o todos los ejemplos de una vez (reescribe las salidas; revisar luego el diff), y su validación:
bash pruebas/regenerar_ejemplos.sh && python3 pruebas/validar_esquemas.py
```

## Instalación en Dataverse

Ver `instalacion_en_docker.md`: el mismo JAR del exporter-transformer que el ISO 19139, con esta carpeta (o solo `config.json` y `transformer.xsl`) en el directorio de exportadores. `.gitignore` excluye los archivos que el exporter-transformer escribe en la carpeta si se monta directamente desde el repositorio, y la caché de esquemas. Si la carpeta tiene un entorno `.venv/` (ver «Preparación»), es mejor copiar al directorio de exportadores solo `config.json` y `transformer.xsl`.

## Ejemplos y datos personales

Los recursos del IPT Ceiba son públicos, pero este repositorio también: **los ejemplos no llevan los nombres, correos ni ORCID reales de las personas.** `pruebas/anonimizar_ejemplos.py` los reemplaza en las entradas (EML, JSON, archivos de datos y el contenido de los `.zip`) por valores ficticios, la misma persona con el mismo nombre en todos los archivos y en la misma forma («Pérez, Pepito», «Pepito Pérez», «Pérez P»; `givenName` y `surName` por separado en el EML; `example1@providor.example`, dominio reservado que no puede existir; el ORCID ficticio `0000-0002-1825-0097`). Esto vale también para quienes recolectaron o identificaron los ejemplares (`recordedBy`, `identifiedBy`). Las salidas se regeneran a partir de esas entradas, nunca se editan a mano.

Se conservan: las organizaciones (autoras, productoras, comunidades), sus direcciones y teléfonos, los cargos, el buzón institucional genérico, los nombres de los taxones y sus autores (`scientificNameAuthorship`) y los autores de las publicaciones citadas en los textos y en la bibliografía: son nomenclatura y referencias publicadas, no contactos, y cambiarlos alteraría los datos. Los resultados de las comparaciones son los mismos con los datos reales y con los ficticios (comprobado el 02/12/2026, fila por fila).

Para rehacer los ejemplos desde las fuentes:

```bash
python3 -I pruebas/generar_ejemplos.py ejemplos ruta/al/IPT/resources ruta/a/los/json_de_carga   # con los datos reales
python3 -I pruebas/anonimizar_ejemplos.py ejemplos --lista-real /fuera/del/repo/valores_reales.txt
bash pruebas/regenerar_ejemplos.sh                                                           # salidas
```

Antes de hacer *commit*, comprobar que no queda ningún valor real: buscar cada línea de `valores_reales.txt` en `ejemplos/` (también dentro de los `.zip`) sin distinguir mayúsculas ni tildes. La lista incluye palabras sueltas de los nombres, así que habrá coincidencias con la bibliografía o la autoría de los taxones: revisarlas una por una. La lista nunca se guarda en el repositorio.

## Fuentes externas

El módulo no depende de nada fuera del repositorio, salvo para rehacer las entradas de los ejemplos: `pruebas/generar_ejemplos.py` lee la copia del directorio de datos del IPT Ceiba y los JSON de carga de ejemplo de la migración de Ceiba, que se le pasan como argumentos. El mapa se mantiene a mano; `mapa/verificar_mapa.py` solo usa los TSV de los bloques (`../../metadatablocks/`), la XSLT, `crear_dwca.py` y, si se le da una URL, la API de una instalación. `pruebas/validar_esquemas.py` descarga los esquemas oficiales la primera vez.
