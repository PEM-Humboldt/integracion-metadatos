# Instalación del exportador EML en el set-up Docker «Dataverse 6.10»

*29/11/2026, preparado con una instalación local de prueba. **Sin probar**: nada de esto se instaló todavía.*

*Actualizado el 02/12/2026: módulo `dataverse_implementation/exportacion/eml/` del repositorio `integracion-metadatos`; rutas relativas a esa carpeta.*

El exportador EML usa el mismo JAR que el exportador ISO 19139 (exporter-transformer de GDCC): un solo JAR sirve para hasta 100 exportadores, cada uno en su carpeta. Los pasos completos (descarga del JAR, volumen y opción JVM en `compose.yml`, reinicio, regeneración de las exportaciones) están en `../iso19139/instalacion_en_docker.md`.

Lo único propio del EML es la carpeta del exportador (este módulo; el exportador solo usa `config.json` y `transformer.xsl`, el resto no le estorba):

```
exporters/
  exporter-transformer-1.1.0-jar-with-dependencies.jar
  iso19139/            (si también se instala el ISO)
  eml/
    config.json
    transformer.xsl
```

Después de copiarla: reiniciar `dataverse`, regenerar las exportaciones (`docker exec dataverse curl -s http://localhost:8080/api/admin/metadata/reExportAll`) y comprobar `GET /api/datasets/export?exporter=eml&persistentId=doi:…`.

`harvestable` está en `false`: el EML se descarga por dataset (página del dataset o API) y lo usa `empaquetado/crear_dwca.py` (opción `--eml-de-dataverse`). Si un día GBIF o un IPT tuviera que cosecharlo por OAI-PMH, se pone en `true`, con el mismo riesgo que el ISO: el exporter-transformer no implementa `XMLExporter`.

Sin el exportador instalado, `crear_dwca.py` aplica la misma `transformer.xsl` en local: el exportador solo hace falta para ofrecer el EML en la página del dataset.
