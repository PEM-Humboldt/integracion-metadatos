# Formato de los libros de curación

*02/12/2026. Describe los libros `curacion_<catalogo>.xlsx` que lee este código. Los libros no están en este repositorio: contienen datos personales (nombres y correos de las personas de los conjuntos de datos) y están en la carpeta de Google Drive del equipo de curación, con la guía de curación. Los ejemplos de este documento son inventados.*

## Los libros

Hay un libro por catálogo migrado, todos con el mismo modelo:

| Libro | Catálogo de origen |
|---|---|
| `curacion_geonetwork.xlsx` | GeoNetwork I2D |
| `curacion_ceiba.xlsx` | IPT Ceiba |
| `curacion_biocultural.xlsx` | plataforma Biocultural (Dataverse) |

Cada libro es una foto de los metadatos migrados en una fecha (la que indica su hoja `LEEME`). Un caso es un valor de un campo de un conjunto de datos que puede estar mal o ser incoherente, con una propuesta de corrección cuando la hay. El equipo revisa los casos y decide cuáles se corrigen. El código aplica en Dataverse los casos que el equipo pone en «Aceptada».

## Hojas

| Hoja | Contenido | La lee el código |
|---|---|---|
| `LEEME` | fecha y origen del libro, cómo trabajar con él | no |
| `Resumen` | un tipo de error por fila | no |
| `Por conjunto de datos` | un conjunto de datos por fila, con una columna Sí/No por tipo de error | solo `identificador` e `id_dataverse` |
| una hoja por tipo de error | un caso por fila (ver abajo) | **sí** |
| `Cobertura` | cada campo de los bloques de metadatos, con los tipos de error que lo verifican | no |
| `listas` | valores de las listas desplegables | no |

El nombre de una hoja de error es la **clave** del tipo de error: un texto legible, como `archivo-vacio` o `valor-relleno`. Un tipo común tiene la misma clave en los tres libros. Las claves de los tipos propios de un catálogo empiezan por `gn-` (GeoNetwork), `ceiba-` (Ceiba) o `bc-` (Biocultural). Un libro solo tiene las hojas de los tipos de error que encontraron casos.

El código reconoce una hoja de error así: no es una de las hojas fijas de la tabla y su celda `A5` contiene `id_fila`.

## Hojas de error

### Disposición

| Filas | Contenido |
|---|---|
| 1 | clave y nombre del tipo de error |
| 2 | gravedad, categoría y número de casos |
| 3 | cómo corregir |
| 4 | vacía |
| **5** | **cabecera** (nombres de las columnas) |
| 6 en adelante | un caso por fila (paneles fijados en `A6`) |

El código lee las columnas **por su nombre** en la fila 5, no por su posición.

### Columnas comunes

Todas las hojas de error tienen estas 18 columnas, en este orden:

| Columna | Contenido | La edita el equipo | Uso en el código |
|---|---|---|---|
| `id_fila` | identificador del caso: clave del tipo y número (`valor-relleno-0012`) | no | identifica el caso en el informe |
| `identificador` | identificador del conjunto de datos en la plataforma de origen (UUID de GeoNetwork, recurso de Ceiba, DOI de Biocultural) | no | une el caso con la tabla de la carga (`identificadores`) y con los JSON de `comprobar --local` |
| `titulo` | título del conjunto de datos | no | — |
| `url_fuente` | enlace al registro en la plataforma de origen | no | — |
| `id_dataverse` | identificador persistente en el nuevo Dataverse (`doi:10.xxxx/XXXX`) | no (lo llena el código) | **conjunto de datos que se corrige**; lo escribe la orden `identificadores` |
| `borrador` | Sí si el conjunto de datos quedó como borrador sin publicar después de la carga | no | — |
| `campo` | campo que se corrige (sintaxis abajo) | no | **campo que se corrige** |
| `etiqueta_campo` | nombre del campo como se ve en Dataverse | no | — |
| `entrada` | entrada del campo (sintaxis abajo) | no | **entrada que se corrige** |
| `valor_actual` | valor del campo después de la migración | no | **control**: el caso solo se aplica si el campo tiene todavía este valor |
| `accion` | lista: Reemplazar, Añadir, Borrar, Revisar, Mantener | sí | **qué se hace** |
| `valor_propuesto` | valor nuevo | sí | **valor que se escribe** (con Reemplazar o Añadir) |
| `confianza` | lista: Alta, Media, Baja, Sin sugerencia | no | lo escribe la orden `relaciones` |
| `explicacion` | por qué la fila es un caso y de dónde sale la propuesta | no | — |
| `fuente` | fuente de la propuesta (otra plataforma, registro público, tabla revisada…) | no | — |
| `estado` | lista: Propuesta, Revisar, Aceptada, Rechazada, Aplicada | sí | **solo se aplican las filas Aceptada**; escribe Aplicada |
| `comentario` | notas del equipo | sí | añade notas fechadas (`[DD/MM/AAAA] no aplicada: …`) sin borrar lo que hay |
| `fecha_aplicada` | fecha de la corrección (DD/MM/AAAA) | sí, si se corrige a mano | la escribe al aplicar |

Las columnas que edita el equipo tienen fondo amarillo. Las columnas `accion`, `confianza` y `estado` tienen listas desplegables (validación de datos que apunta a la hoja `listas`).

### Columnas adicionales

Después de `fecha_aplicada`, algunas hojas tienen columnas propias de su tipo de error, para ayudar a decidir. El código no las lee. Las más frecuentes:

| Columna | Contenido |
|---|---|
| `otros_tipos` | otros tipos de error que señalan el mismo valor, con su propuesta: hay que aceptar una sola |
| `grupo` | en las variantes de escritura de un nombre, las filas que se proponen unir en una misma forma |
| `filas_mismo_cambio` | filas de otros conjuntos de datos con el mismo cambio, que se deciden juntas |
| `formas_posibles`, `otros_candidatos`, `codigos_posibles` | otras propuestas posibles |
| `evidencia`, `motivo`, `regla`, `consulta` | de dónde sale el caso |
| `nombre_en_orcid`, `afiliaciones_en_orcid`, `nombre_en_ror`, `buscar_en_orcid` | resultados de la búsqueda en ORCID y ROR, para comprobar una propuesta de identificador |

### Sintaxis de `campo`

El nombre de los campos es el de los bloques de metadatos de Dataverse (`typeName` en los `.tsv`):

| Forma | Ejemplo | Qué designa |
|---|---|---|
| `bloque/campo` | `citation/title` | un campo simple |
| `bloque/compuesto/subcampo` | `citation/author/authorAffiliation` | un subcampo de un campo compuesto |
| `bloque/compuesto` | `citation/keyword` | una entrada entera de un compuesto (solo para borrarla con Borrar) |

Algunos casos no son de un campo de los bloques: la licencia o las condiciones de uso, el estado de publicación, la fecha de la cita, los archivos. Solo se aplica por la API la licencia (`campo` = `licencia` y un nombre de licencia de la instalación en `valor_propuesto`). Los demás se corrigen a mano y el informe los marca así.

### Sintaxis de `entrada`

| Valor | Significado |
|---|---|
| vacío | campo de un solo valor, o valor nuevo |
| `2` | segunda entrada de un campo repetible o de un compuesto |
| `2.1` | primer valor de un subcampo repetible dentro de la entrada 2 |
| `+1`, `+2`… | entrada nueva de un compuesto. Las filas del mismo conjunto de datos con la misma marca llenan la misma entrada nueva (por ejemplo, la altitud mínima y la máxima). Se aceptan o se rechazan juntas |

Un valor nuevo en un subcampo, sin marca `+`, va a la única entrada del compuesto si esa entrada no tiene el subcampo; si no, a una entrada nueva.

### `accion` y `valor_propuesto`

| `accion` | `valor_actual` | `valor_propuesto` | Efecto de una fila Aceptada |
|---|---|---|---|
| Reemplazar | el valor que se cambia | el valor nuevo | cambia el valor |
| Añadir | vacío | el valor nuevo | añade el valor |
| Borrar | el valor que se quita | vacío | quita el valor (o la entrada entera, con `bloque/compuesto`) |
| Revisar | — | — | nada: falta decidir. Al escribir un valor, cambiar la acción a Reemplazar o Añadir |
| Mantener | — | — | nada: el valor actual está bien |

Los campos de texto largo (`textbox` en los `.tsv`) se escriben en HTML. Un `valor_propuesto` en texto plano se convierte: párrafos separados por una línea en blanco → `<p>`, otros saltos de línea → `<br>`. Al comparar con `valor_actual`, se ignoran el HTML y los espacios sobrantes.

### Ejemplo (inventado)

| id_fila | identificador | id_dataverse | campo | entrada | valor_actual | accion | valor_propuesto | confianza | estado |
|---|---|---|---|---|---|---|---|---|---|
| `nombre-persona-forma-0003` | `0a1b2c3d-…` | `doi:10.5072/FK2/ABCDEF` | `citation/author/authorName` | `2` | `Nombre Apellido` | Reemplazar | `Apellido, Nombre` | Alta | Aceptada |
| `valor-relleno-0010` | `0a1b2c3d-…` | `doi:10.5072/FK2/ABCDEF` | `citation/keyword/keywordValue` | `4` | `N/A` | Borrar | | Alta | Aceptada |

## Otras hojas

**`Resumen`** (cabecera en la fila 1): `id` (clave), `categoria`, `gravedad`, `prioridad`, `modo_correccion`, `nombre`, `recursos` (conjuntos de datos), `casos`, `sugerencia_alta`, `sugerencia_media`, `sugerencia_baja`, `otros_tipos`, `hoja` (enlace), `descripcion`, `por_que_importa`, `como_corregir`, `fuente_sugerencia`, `origen`, `decision_equipo`. El equipo llena `prioridad` (viene una propuesta inicial), `modo_correccion` (Manual, API o Mixto) y `decision_equipo`.

**`Por conjunto de datos`** (cabecera en la fila 1): `identificador`, `titulo`, `url_fuente`, `id_dataverse`, `borrador`, `tipos_de_error`, `casos`, y después una columna Sí/No por cada clave de tipo de error.

**`Cobertura`** (cabecera en la fila 1): `campo`, `etiqueta`, `visible`, `estado_correspondencia`, `registros_con_valor`, `cobertura`, `verificaciones_propias`, `verificaciones_generales`, `casos`, `nota_cobertura`.

**`listas`**: una columna por lista desplegable.

| Lista | Valores |
|---|---|
| `categoria` | Obligatorio vacío, Vocabulario, Formato, Texto, Repetido, Coherencia, Variantes, Fuente externa, Caso de la migración, Enriquecimiento, Archivos |
| `gravedad` | Crítico, Error, Inconsistencia, Mejora |
| `prioridad` | Alta, Media, Baja |
| `modo_correccion` | Manual, API, Mixto |
| `confianza` | Alta, Media, Baja, Sin sugerencia |
| `accion` | Reemplazar, Añadir, Borrar, Revisar, Mantener |
| `estado` | Propuesta, Revisar, Aceptada, Rechazada, Aplicada |
| `si_no` | Sí, No |

## Lo que el código escribe

El código cambia solo estas columnas de las hojas de error, y no toca nada más del libro:

| Orden | Columnas que escribe |
|---|---|
| `identificadores` | `id_dataverse` vacíos, en las hojas de error y en `Por conjunto de datos` |
| `relaciones` | `valor_propuesto`, `accion` y `confianza` en filas sin propuesta, y una nota en `comentario` |
| `comprobar` | nada (escribe solo el informe CSV) |
| `aplicar` | `estado` = Aplicada y `fecha_aplicada`; para los casos no aplicados, una nota en `comentario` |
| `publicar` | nada |

Antes de escribir en el libro, `aplicar` y `relaciones` guardan una copia junto a él: `<libro>_antes_AAAAMMDD_HHMM.xlsx`.

**Informe CSV** (`informe_comprobar_…csv`, `informe_aplicar_…csv`, junto al libro): `id_fila`, `identificador`, `id_dataverse`, `campo`, `entrada`, `resultado` (`aplicable`, `aplicada` o `no`), `motivo`.

**Tabla de la carga** para `identificadores`: un CSV con el identificador de origen y el identificador persistente de cada conjunto de datos cargado. Las columnas se llaman por defecto `source_id` y `persistentId`; otros nombres se indican con `--origen` y `--pid`.

## Reglas al editar un libro

- No cambiar el nombre de las columnas ni de las hojas, ni borrar filas. Se puede ordenar y filtrar.
- No cambiar `campo`, `entrada` ni `valor_actual`: son la dirección y el control del caso.
- Guardar el libro en formato `.xlsx`.
