# Instalación del exportador ISO 19139 en el set-up Docker «Dataverse 6.10»

*29/11/2026, preparado con una instalación local de prueba. Fuentes: guía de configuración de Dataverse 6.10 (opción `dataverse.spi.exporters.directory`), guía de administración (exportación de metadatos) y README de [`gdcc/exporter-transformer`](https://github.com/gdcc/exporter-transformer) (versión 1.1.0). **Sin probar**: nada de esto se instaló todavía.*

*Actualizado el 02/12/2026: la carpeta pasa a ser el módulo `dataverse_implementation/exportacion/iso19139/` del repositorio `integracion-metadatos`; las rutas de este documento son relativas a esa carpeta. Los ejemplos llevan datos personales ficticios (`pruebas/anonimizar_ejemplos.py`).*

## Qué se instala

- `exporter-transformer-1.1.0-jar-with-dependencies.jar`: un solo JAR ya compilado que permite hasta 100 exportadores definidos por carpetas, sin compilar Java.
- Este módulo (`dataverse_implementation/exportacion/iso19139/`). El exportador solo usa `config.json` (nombre del formato, tipo MIME, cosechable) y `transformer.xsl` (la transformación); los demás archivos y carpetas (documentación, pruebas, ejemplos) no le estorban, así que se puede copiar o montar la carpeta entera, o solo esos dos archivos.

## Pasos

1. **Carpeta de exportadores** en el set-up, al lado de `compose.yml`:

   ```
   exporters/
     exporter-transformer-1.1.0-jar-with-dependencies.jar
     iso19139/
       config.json
       transformer.xsl
   ```

   Descarga del JAR (Maven Central, la dirección que da el README):

   ```bash
   wget -O exporters/exporter-transformer-1.1.0-jar-with-dependencies.jar \
     https://repo1.maven.org/maven2/io/gdcc/export/exporter-transformer/1.1.0/exporter-transformer-1.1.0-jar-with-dependencies.jar
   ```

   Comprobar antes la última versión en la página de *releases*: el `maven-metadata.xml` de Maven Central estaba desactualizado el 29/11/2026, porque todavía marcaba la 1.0.10.

2. **`compose.yml`, servicio `dataverse`:**
   - en `volumes:` añadir `- ./exporters:/dv/exporters`. No ponerlo en `:ro`: el exportador copia en cada carpeta `pre_transformer.json`, `js/…` y `config.json` si faltan, así que el usuario `payara` (uid 1000) necesita escribir allí;
   - en `JVM_ARGS:` añadir `-Ddataverse.spi.exporters.directory=/dv/exporters`. También vale la variable de entorno `DATAVERSE_SPI_EXPORTERS_DIRECTORY: /dv/exporters`, como el resto de `environment:`.

3. **Reiniciar** el contenedor `dataverse` (`docker compose up -d dataverse`). La guía dice que hay que reiniciar Payara para cargar un JAR nuevo. No hace falta `down -v`.

4. **Regenerar las exportaciones.** Las exportaciones se guardan en caché: un dataset se exporta al publicarse, y un formato nuevo no aparece en los datasets ya publicados hasta que se regeneran. Los *endpoints* `admin` solo se aceptan desde `localhost`, así que hay que llamarlos desde dentro del contenedor:

   ```bash
   docker exec dataverse curl -s http://localhost:8080/api/admin/metadata/reExportAll
   # o un solo dataset:
   docker exec dataverse curl -s "http://localhost:8080/api/admin/metadata/:persistentId/reExportDataset?persistentId=doi:…"
   ```

   Lo mismo cada vez que cambie `transformer.xsl`.

5. **Comprobar:**
   - `GET /api/datasets/export?exporter=iso19139&persistentId=doi:…` devuelve el XML. Con un token y `&version=:draft`, también el de un borrador;
   - el formato aparece en el menú «Exportar metadatos» de la página del dataset;
   - en el log de Dataverse (`docker logs dataverse`) no hay `reading XSLT failed`. Ese mensaje quiere decir que la XSLT no compila, y entonces el exportador intenta usar `transformer.json`.

## OAI-PMH (cosecha)

- Activar el servidor OAI (ajuste `:OAIServerEnabled` = `true`) y crear un conjunto (*set*) con los datasets de `geog`, por la API de conjuntos OAI o en el panel de cosecha. Solo los datasets **publicados** se pueden cosechar.
- Comprobar `GET /oai?verb=ListMetadataFormats`: tiene que aparecer `iso19139`. **Riesgo:** el exporter-transformer implementa la interfaz `Exporter` y no `XMLExporter`, que es la que declara el *namespace* y el esquema que OAI-PMH muestra en `ListMetadataFormats`. Hay que comprobar si Dataverse ofrece por OAI un formato `harvestable` que no es `XMLExporter`. Si no lo ofrece, la cosecha necesita un exportador Java pequeño que implemente `XMLExporter` y aplique la misma `transformer.xsl` (ver el plan, «Riesgos»).
- Luego `GET /oai?verb=ListRecords&metadataPrefix=iso19139&set=<set>`.

## Para volver atrás

Quitar la línea de `volumes:`, la opción de `JVM_ARGS` y reiniciar. Las exportaciones `iso19139` en caché ya no se sirven cuando el exportador no está cargado.
