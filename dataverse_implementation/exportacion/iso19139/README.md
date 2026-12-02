# Exportador ISO 19139 para Dataverse 6.10.1

*29/11/2026; módulo de este repositorio desde el 02/12/2026. Prioridad baja: no bloquea la migración.*

Exportador de metadatos en **ISO 19139** (`gmd`/`gco`, el formato de los registros de GeoNetwork 3.2.2) para los datasets geográficos que la migración deja en la colección `geog` de Dataverse. Es un exportador para el [exporter-transformer de GDCC](https://github.com/gdcc/exporter-transformer): una carpeta con `config.json` y una XSLT 1.0, sin código Java que compilar. La misma XSLT se puede aplicar fuera de Dataverse con un script de respaldo.

**Estado: propuesta.** La XSLT exporta 61 de los 81 campos que llena la migración de GeoNetwork. Está probada sin conexión con 4 ejemplos; **no está validada contra el XSD de ISO 19139 ni instalada en Dataverse.** Las decisiones pendientes y las fases están en el plan.

**Empezar por `plan_exportacion_iso19139.md`**: objetivo, propuestas, enfoque, decisiones pendientes, fases, verificación y riesgos.

## Contenido

| Archivo | Qué es |
|---|---|
| `requirements.txt` | Dependencias de los scripts del módulo (`lxml`), para su entorno virtual (ver «Preparación»). |
| `config.json` | Configuración del exportador (formato `iso19139`, `application/xml`, cosechable). |
| `transformer.xsl` | La transformación `dataverse_json` → `gmd:MD_Metadata` (XSLT 1.0). |
| `plan_exportacion_iso19139.md` | El plan (documento principal). |
| `instalacion_en_docker.md` | Instalación en el set-up Docker «Dataverse 6.10» (sin probar). |
| `referencias.md` | Documentación leída (Dataverse 6.10, exporter-transformer, exportadores ISO existentes), con lo verificado y lo no verificado. |
| `mapa/mapa_exportacion_iso19139.md` | Cómo leer el mapa y lista de lo que falta decidir. |
| `mapa/mapa_exportacion_iso19139.csv` | Mapa campo de Dataverse → XPath ISO 19139, con regla, estado y número de valores en los registros migrados (164 filas). |
| `mapa/verificar_mapa.py` | Comprueba el mapa contra los TSV de los bloques, la XSLT y, opcionalmente, una instalación de Dataverse (`--url`). El mapa se mantiene a mano. |
| `respaldo/exportar_iso19139.py` | Exportación por script externo con la misma XSLT (opción de respaldo): en línea por la API o sin conexión. Python 3.9+ y `lxml`. |
| `pruebas/comparar_con_original.py` | Compara un registro exportado con el XML original de GeoNetwork, variable por variable. |
| `pruebas/gn_variables.csv` | Variables de GeoNetwork con su XPath (copia de `testGeonetwork/mapping/gn_variables.csv`, 29/11/2026), usadas por la comparación. |
| `pruebas/regenerar_ejemplos.sh` | Rehace las salidas de los ejemplos. Ejecutarlo después de cambiar `transformer.xsl`. |
| `pruebas/generar_ejemplos.py`, `pruebas/anonimizar_ejemplos.py` | Rehacen las entradas de los ejemplos (ver «Ejemplos y datos personales»). |
| `ejemplos/<n>_<tipo>/` | 4 registros de GeoNetwork: vectorial, ráster con periodo, con proyecto y periodo, servicio migrado como dataset. |

En cada carpeta de `ejemplos/`:

- entradas: `original_geonetwork_<uuid>.xml` (registro de GeoNetwork, cosecha del 18–19/11/2026) y `dataverse_json_simulado.json` (el dataset tal como lo daría Dataverse, con un DOI de prueba `10.5072/FK2/EJEMPLOn`);
- salidas: `entrada_xslt.xml` (lo que recibe la XSLT), `salida_iso19139.xml` (el resultado) y `comparacion.csv` (salida de `comparar_con_original.py`).

## Preparación

Los scripts de este módulo (pruebas, respaldo, empaquetado) usan Python 3.9 o más reciente y una sola biblioteca externa, `lxml`. Se instalan en un **entorno virtual propio del módulo**, `.venv/` dentro de esta carpeta (excluido del repositorio por `.gitignore`), para no tocar los otros entornos del repositorio:

```bash
cd dataverse_implementation/exportacion/iso19139
python3 -m venv .venv
. .venv/bin/activate          # en Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Los comandos de las secciones siguientes se ejecutan desde esta carpeta con el entorno activado (`deactivate` para salir). El exportador instalado en Dataverse no necesita Python.

## Probar sin instalar nada

Desde esta carpeta, con el entorno del módulo activado:

```bash
python3 respaldo/exportar_iso19139.py --json ejemplos/2_raster_con_periodo/dataverse_json_simulado.json --salida /tmp/iso
python3 pruebas/comparar_con_original.py ejemplos/2_raster_con_periodo/original_geonetwork_*.xml /tmp/iso/doi_10.5072_FK2_EJEMPLO2.xml /tmp/comparacion.csv
# o todos los ejemplos de una vez (reescribe las salidas; revisar luego el diff):
bash pruebas/regenerar_ejemplos.sh
```

## Instalación en Dataverse

Ver `instalacion_en_docker.md`. En resumen: el JAR del exporter-transformer y esta carpeta (o solo `config.json` y `transformer.xsl`) en el directorio de exportadores (`dataverse.spi.exporters.directory`), reinicio de Dataverse y `reExportAll`. Si se monta la carpeta del repositorio directamente, el exporter-transformer escribe en ella algunos archivos propios (`pre_transformer.json`, `js/`): `.gitignore` los excluye. Si la carpeta tiene un entorno `.venv/` (ver «Preparación»), es mejor copiar al directorio de exportadores solo `config.json` y `transformer.xsl`.

## Ejemplos y datos personales

Los registros de GeoNetwork son públicos, pero este repositorio también: **los ejemplos no llevan los nombres ni los correos reales de las personas de contacto.** `pruebas/anonimizar_ejemplos.py` los reemplaza en las entradas por valores ficticios, la misma persona con el mismo nombre en todos los archivos («Pérez, Pepito», `example1@providor.example`; `.example` es un dominio reservado que no puede existir). Las salidas se regeneran a partir de esas entradas, nunca se editan a mano.

Se conservan: las organizaciones, la dirección y el teléfono del Instituto, el buzón institucional genérico (la migración lo usa como contacto de los registros sin correo), los identificadores ROR y los UUID de GeoNetwork. También quedan los autores de las publicaciones citadas en la bibliografía de los registros: son referencias publicadas, no contactos. Los resultados de las comparaciones son los mismos con los datos reales y con los ficticios (comprobado el 02/12/2026, variable por variable).

Para rehacer los ejemplos desde los datos de la migración:

```bash
python3 -I pruebas/generar_ejemplos.py ejemplos ruta/a/testGeonetwork      # entradas, con los datos reales
python3 -I pruebas/anonimizar_ejemplos.py ejemplos --lista-real /fuera/del/repo/valores_reales.txt
bash pruebas/regenerar_ejemplos.sh                                         # salidas
```

Antes de hacer *commit*, comprobar que no queda ningún valor real: buscar cada línea de `valores_reales.txt` en `ejemplos/` sin distinguir mayúsculas ni tildes (la lista incluye palabras sueltas de los nombres, así que puede haber coincidencias con topónimos o con la bibliografía: revisarlas una por una). La lista nunca se guarda en el repositorio.

## Fuentes externas

El mapa no depende de nada fuera del repositorio: se mantiene a mano y `mapa/verificar_mapa.py` solo usa los TSV de los bloques (`../../metadatablocks/`), la XSLT y, si se le da una URL, la API de una instalación. Solo `pruebas/generar_ejemplos.py`, que rehace las entradas de los ejemplos, lee una fuente externa: el proyecto de trabajo de la migración de GeoNetwork (`testGeonetwork`: `data/`), que se le pasa como argumento.
