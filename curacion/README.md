# Código de la fase de curación (propuesta)

> **Estado: propuesta (02/12/2026).** Este código es una propuesta para revisar y probar, no una herramienta validada.
> Solo está probado **sin conexión**: con registros inventados (`pruebas/`) y con la orden `comprobar --local` sobre la salida del mapeo de GeoNetwork. **No se ha probado todavía contra una instalación de Dataverse.** Antes de usarlo en la instalación de producción hay que probarlo en una instalación de pruebas, revisar los informes de `comprobar` y ajustar lo que haga falta.

Aplica en el nuevo Dataverse (6.10.1) las correcciones aceptadas en los libros de curación `curacion_<catalogo>.xlsx` (GeoNetwork I2D, IPT Ceiba, plataforma Biocultural).

## Los libros de curación

**Los libros no están en este repositorio y no se deben subir a él**: contienen datos personales (nombres y correos de las personas de los conjuntos de datos). Están en la carpeta de Google Drive del equipo de curación, con la guía de curación, que explica cómo revisar los casos. El `.gitignore` excluye los `.xlsx`, el `.env` y los informes.

Su formato (hojas, columnas, listas, qué lee y qué escribe el código) está descrito en **[`formato_libros.md`](formato_libros.md)**.

### Trabajar con la copia de Google Drive

La copia de Drive es la de referencia: allí el equipo revisa los casos y pone «Aceptada» o «Rechazada». Las órdenes `identificadores`, `relaciones` y `aplicar` escriben en el libro, así que:

1. Mantener los libros en Drive en formato **.xlsx** (no convertirlos en hojas de cálculo de Google), para que se conserven las columnas y las listas desplegables que lee el código.
2. Avisar al equipo y **descargar la versión actual** del libro. Nadie debe editarlo en Drive mientras se trabaja con la copia descargada: esos cambios se perderían al volver a subirlo.
3. Ejecutar las órdenes sobre la copia descargada (ver «Instalación y uso»): primero `comprobar` y leer el informe, después `aplicar`.
4. **Subir el libro actualizado a Drive en lugar del anterior** (como nueva versión del mismo archivo, para conservar el enlace y el historial). La copia de seguridad `<libro>_antes_….xlsx` y los informes CSV se quedan en la máquina local o en una carpeta de trabajo del equipo; no van al repositorio.
5. Revisar los borradores en Dataverse y publicarlos (`publicar`), o publicarlos a mano.

En resumen: el equipo revisa en Drive → descarga → `identificadores` (GeoNetwork y Ceiba, una vez) → `relaciones` (GeoNetwork) → `comprobar` → `aplicar` → subida a Drive → revisión de los borradores → `publicar`.

## Qué hace

El equipo revisa los casos de cada libro y pone el estado **Aceptada** en los que se corrigen. Este código:

1. **`identificadores`**: llena la columna `id_dataverse` (el DOI del conjunto de datos en el nuevo Dataverse) con la tabla que deja la carga. Hace falta para GeoNetwork y Ceiba, cuyos conjuntos de datos reciben un DOI nuevo; en Biocultural el DOI se conserva y ya está escrito.
2. **`relaciones`**: escribe la propuesta de las referencias que apuntan todavía a otro registro de la plataforma de origen (hoja `relacion-fuente` de GeoNetwork): el DOI del conjunto de datos migrado desde ese registro. Lo toma del propio libro (columna `id_dataverse`, después de `identificadores`) o, con `--buscar`, de una búsqueda en Dataverse (comprobada en los metadatos). Solo llena filas sin propuesta, con estado «Propuesta»: el equipo las revisa y las acepta como las demás. No cambia nada en Dataverse.
3. **`comprobar`**: simula las correcciones. Lee la versión actual de cada conjunto de datos, aplica los casos aceptados en memoria y escribe un informe CSV con lo que se puede aplicar y por qué no se puede el resto. No cambia nada, ni en Dataverse ni en el libro.
4. **`aplicar`**: hace lo mismo y además envía los cambios. Quedan en el **borrador** de cada conjunto de datos: todos los casos de un conjunto de datos van en un solo envío. En el libro marca los casos **Aplicada** con la fecha, y anota en el comentario los que no se aplicaron. Antes guarda una copia del libro.
5. **`publicar`**: publica los borradores de los conjuntos de datos con casos aplicados, como una versión nueva (`minor` por defecto).

### Las protecciones

- **El valor actual es el control.** Un caso solo se aplica si el campo tiene todavía el `valor_actual` de la fila. Si alguien lo cambió a mano entretanto, el caso se salta y queda anotado.
- **Envío con `sourceLastUpdateTime`.** Si el conjunto de datos cambió entre la lectura y el envío, Dataverse rechaza el cambio.
- **Solo se envían los campos modificados.** El resto de los metadatos no se toca. Un campo compuesto se envía entero (todas sus entradas), porque así lo reemplaza la API.

## Qué no hace

- **No aplica los casos que no son de un campo de los bloques.** Son la licencia o las condiciones de uso escritas a mano, el estado de publicación, la fecha de la cita y los archivos. Se corrigen a mano; el informe los marca «se corrige a mano».
  - La licencia sí se aplica cuando la fila tiene el campo `licencia` y un nombre de licencia en `valor_propuesto`.
  - La fecha de la cita se cambia con `PUT /api/datasets/:persistentId/citationdate`, después de poner el año en un campo de fecha.
- **Entradas nuevas de un compuesto.** Las filas con `entrada` = `+1`, `+2`… llenan una entrada nueva: las del mismo conjunto de datos con la misma marca van a la misma entrada (por ejemplo el tipo de objeto geométrico y su número). Fuera de eso, solo cambia, añade o borra un valor, o borra una entrada entera de un compuesto.
- **No genera los libros.** Los libros son una foto de los metadatos migrados en una fecha: los casos nuevos no aparecen solos.

## Instalación y uso

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
cp .env.ejemplo .env        # llenar DV_URL, DV_API_TOKEN y METADATABLOCKS_DIR

python -m curacion_dv identificadores curacion_geonetwork.xlsx --tabla identificadores_carga.csv
python -m curacion_dv relaciones curacion_geonetwork.xlsx           # DOI de las relaciones (después de identificadores)
python -m curacion_dv comprobar curacion_geonetwork.xlsx            # revisar el informe CSV
python -m curacion_dv aplicar curacion_geonetwork.xlsx --limite 5   # empezar con pocos conjuntos de datos
python -m curacion_dv aplicar curacion_geonetwork.xlsx --errores texto-plantilla,valor-relleno
python -m curacion_dv publicar curacion_geonetwork.xlsx --tipo minor
```

Recomendaciones:
- Probar primero en una instalación de pruebas.
- Ir por tipos de error (`--errores`) y con pocos conjuntos de datos (`--limite`).
- Revisar el borrador en la interfaz antes de publicar.

`comprobar --local CARPETA` trabaja sin conexión, con los JSON de la salida del mapeo (`<identificador>-<versión>.json`).

## Cómo se interpreta una fila

Solo se aplican las filas con `estado` = **Aceptada**. `campo` y `entrada` dicen qué valor se corrige, `valor_actual` es el control, `accion` dice qué se hace (Reemplazar, Añadir, Borrar; Revisar y Mantener no cambian nada) y `valor_propuesto` es el valor nuevo. La sintaxis completa y un ejemplo están en [`formato_libros.md`](formato_libros.md).

## Archivos

| Archivo | Contenido |
|---|---|
| `curacion_dv/__main__.py` | órdenes y flujo |
| `curacion_dv/libro.py` | lectura de los casos y escritura de estados en el libro |
| `curacion_dv/correccion.py` | aplicación de un caso a los metadatos (JSON nativo), con el control del valor actual |
| `curacion_dv/relaciones.py` | propuestas de la orden relaciones (DOI de los registros relacionados) |
| `curacion_dv/dataverse.py` | llamadas a la API nativa de Dataverse 6.10 |
| `curacion_dv/definiciones.py` | lectura de los `.tsv` de los bloques (tipo de cada campo) |
| `pruebas/` | pruebas con un registro inventado (`python -m pytest pruebas`) |
| `formato_libros.md` | formato de los libros de curación |

El código no contiene datos de los conjuntos de datos. Los libros (`*.xlsx`), el `.env` y los informes no se suben a ningún repositorio (`.gitignore`).
