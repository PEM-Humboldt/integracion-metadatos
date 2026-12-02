<?xml version="1.0" encoding="UTF-8"?>
<!--
  Exportación ISO 19139 (gmd/gco, como los registros de GeoNetwork 3.2.2) de un dataset de Dataverse 6.10.1.

  Entrada: el documento <root> que el exporter-transformer de GDCC construye a partir de dataverse_json
  (bloques en forma simple: root/datasetVersion/metadataBlocks/<bloque>/<campo>; una lista = el elemento
  repetido; sin atributos). Mismo documento que produce respaldo/exportar_iso19139.py.
  XSLT 1.0 sin extensiones: el exporter-transformer usa el procesador XSLT del JDK.

  Correspondencia: mapa/mapa_exportacion_iso19139.csv (columna xpath_iso19139). Roles: tabla
  «Roles en la exportación ISO 19139» de testGeonetwork/04_mapping.qmd (códigos 2014 conservados,
  propuesta del 18/11/2026). Textos HTML (campos textbox) → texto: <p> → párrafo, <br> → salto de línea.

  29/11/2026, preparado con una instalación local de prueba. Probado sin conexión con lxml sobre ejemplos/
  (salida bien formada); NO validado contra el XSD de ISO 19139 ni probado dentro de Dataverse.
  Las secciones marcadas «PENDIENTE» están en la lista de pendientes de plan_exportacion_iso19139.md.
  Rutas relativas a la carpeta del módulo (dataverse_implementation/exportacion/iso19139/).
-->
<xsl:stylesheet version="1.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:gmd="http://www.isotc211.org/2005/gmd"
    xmlns:gco="http://www.isotc211.org/2005/gco"
    xmlns:gml="http://www.opengis.net/gml"
    xmlns:xlink="http://www.w3.org/1999/xlink"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">

  <xsl:output method="xml" encoding="UTF-8" indent="yes"/>

  <!-- El exporter-transformer pasa el idioma de la variable LANG (por defecto "en"); no se usa todavía. -->
  <xsl:param name="language-code" select="'es'"/>

  <xsl:variable name="codelists" select="'http://standards.iso.org/ittf/PubliclyAvailableStandards/ISO_19139_Schemas/resources/codelist/ML_gmxCodelists.xml'"/>
  <xsl:variable name="ds" select="/root"/>
  <xsl:variable name="dv" select="/root/datasetVersion"/>
  <xsl:variable name="cit" select="/root/datasetVersion/metadataBlocks/citation"/>
  <xsl:variable name="geo" select="/root/datasetVersion/metadataBlocks/geospatial"/>
  <xsl:variable name="gg" select="/root/datasetVersion/metadataBlocks/geographic"/>
  <xsl:variable name="ext" select="/root/datasetVersion/metadataBlocks/externalReferences"/>
  <xsl:variable name="inst" select="/root/datasetVersion/metadataBlocks/institutional"/>
  <xsl:variable name="nl" select="'&#10;'"/>
  <xsl:variable name="doi">
    <xsl:if test="$ds/protocol = 'doi'">
      <xsl:value-of select="concat($ds/authority, '/', $ds/identifier)"/>
    </xsl:if>
  </xsl:variable>
  <xsl:variable name="landing">
    <xsl:choose>
      <xsl:when test="string($ds/persistentUrl)"><xsl:value-of select="$ds/persistentUrl"/></xsl:when>
      <xsl:when test="string($doi)"><xsl:value-of select="concat('https://doi.org/', $doi)"/></xsl:when>
    </xsl:choose>
  </xsl:variable>
  <!-- Texto de notesText sin HTML, para separar sus líneas «campo: valor» -->
  <xsl:variable name="notes">
    <xsl:call-template name="html2text"><xsl:with-param name="s" select="$cit/notesText"/></xsl:call-template>
  </xsl:variable>

  <!-- Agrupación de las palabras clave por vocabulario (método de Muench) -->
  <xsl:key name="kw-by-vocab" match="/root/datasetVersion/metadataBlocks/citation/keyword" use="string(keywordVocabulary)"/>

  <!-- ===================================================================================== -->
  <xsl:template match="/">
    <gmd:MD_Metadata xsi:schemaLocation="http://www.isotc211.org/2005/gmd http://schemas.opengis.net/iso/19139/20060504/gmd/gmd.xsd">
      <gmd:fileIdentifier>
        <gco:CharacterString>
          <xsl:choose>
            <xsl:when test="string($doi)"><xsl:value-of select="concat('doi:', $doi)"/></xsl:when>
            <xsl:otherwise><xsl:value-of select="$ds/persistentUrl"/></xsl:otherwise>
          </xsl:choose>
        </gco:CharacterString>
      </gmd:fileIdentifier>
      <gmd:language>
        <xsl:call-template name="language-code">
          <xsl:with-param name="lang" select="$ds/metadataLanguage"/>
        </xsl:call-template>
      </gmd:language>
      <gmd:characterSet>
        <xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_CharacterSetCode'"/><xsl:with-param name="value" select="'utf8'"/></xsl:call-template>
      </gmd:characterSet>
      <gmd:hierarchyLevel>
        <xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_ScopeCode'"/><xsl:with-param name="value" select="'dataset'"/></xsl:call-template>
      </gmd:hierarchyLevel>

      <!-- Contacto de los metadatos: el primer datasetContact -->
      <xsl:for-each select="$cit/datasetContact[1]">
        <gmd:contact><xsl:call-template name="contact-party"><xsl:with-param name="role" select="'pointOfContact'"/></xsl:call-template></gmd:contact>
      </xsl:for-each>

      <gmd:dateStamp>
        <xsl:choose>
          <xsl:when test="string($dv/lastUpdateTime)"><gco:DateTime><xsl:value-of select="substring($dv/lastUpdateTime, 1, 19)"/></gco:DateTime></xsl:when>
          <xsl:otherwise><gco:Date><xsl:value-of select="$ds/publicationDate"/></gco:Date></xsl:otherwise>
        </xsl:choose>
      </gmd:dateStamp>
      <gmd:metadataStandardName><gco:CharacterString>ISO 19115:2003/19139</gco:CharacterString></gmd:metadataStandardName>
      <gmd:metadataStandardVersion><gco:CharacterString>1.0</gco:CharacterString></gmd:metadataStandardVersion>

      <!-- Dirección del dataset en Dataverse (en GeoNetwork: gmd:dataSetURI) -->
      <xsl:if test="string($landing)">
        <gmd:dataSetURI><gco:CharacterString><xsl:value-of select="$landing"/></gco:CharacterString></gmd:dataSetURI>
      </xsl:if>

      <!-- Representación espacial -->
      <xsl:if test="$gg/topologyLevel or $gg/geometricObjects">
        <gmd:spatialRepresentationInfo>
          <gmd:MD_VectorSpatialRepresentation>
            <xsl:for-each select="$gg/topologyLevel">
              <gmd:topologyLevel><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_TopologyLevelCode'"/><xsl:with-param name="value" select="."/></xsl:call-template></gmd:topologyLevel>
            </xsl:for-each>
            <xsl:for-each select="$gg/geometricObjects">
              <gmd:geometricObjects>
                <gmd:MD_GeometricObjects>
                  <gmd:geometricObjectType><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_GeometricObjectTypeCode'"/><xsl:with-param name="value" select="geometricObjectType"/></xsl:call-template></gmd:geometricObjectType>
                  <xsl:if test="string(geometricObjectCount)"><gmd:geometricObjectCount><gco:Integer><xsl:value-of select="geometricObjectCount"/></gco:Integer></gmd:geometricObjectCount></xsl:if>
                </gmd:MD_GeometricObjects>
              </gmd:geometricObjects>
            </xsl:for-each>
          </gmd:MD_VectorSpatialRepresentation>
        </gmd:spatialRepresentationInfo>
      </xsl:if>
      <xsl:for-each select="$gg/gridSpatialRepresentation">
        <gmd:spatialRepresentationInfo>
          <gmd:MD_GridSpatialRepresentation>
            <gmd:numberOfDimensions><gco:Integer><xsl:value-of select="numberOfDimensions"/></gco:Integer></gmd:numberOfDimensions>
            <gmd:cellGeometry><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_CellGeometryCode'"/><xsl:with-param name="value" select="cellGeometry"/></xsl:call-template></gmd:cellGeometry>
            <gmd:transformationParameterAvailability>
              <gco:Boolean><xsl:value-of select="translate(transformationParameterAvailability, 'TRUEFALS', 'truefals')"/></gco:Boolean>
            </gmd:transformationParameterAvailability>
          </gmd:MD_GridSpatialRepresentation>
        </gmd:spatialRepresentationInfo>
      </xsl:for-each>

      <!-- Sistemas de referencia (EPSG) -->
      <xsl:for-each select="$gg/referenceSystemIdentifier">
        <gmd:referenceSystemInfo>
          <gmd:MD_ReferenceSystem>
            <gmd:referenceSystemIdentifier>
              <gmd:RS_Identifier>
                <gmd:code><gco:CharacterString><xsl:value-of select="."/></gco:CharacterString></gmd:code>
                <gmd:codeSpace><gco:CharacterString>EPSG</gco:CharacterString></gmd:codeSpace>
              </gmd:RS_Identifier>
            </gmd:referenceSystemIdentifier>
          </gmd:MD_ReferenceSystem>
        </gmd:referenceSystemInfo>
      </xsl:for-each>

      <gmd:identificationInfo>
        <gmd:MD_DataIdentification>
          <xsl:call-template name="citation"/>
          <gmd:abstract>
            <gco:CharacterString>
              <xsl:for-each select="$cit/dsDescription">
                <xsl:if test="position() &gt; 1"><xsl:value-of select="concat($nl, $nl)"/></xsl:if>
                <xsl:call-template name="html2text"><xsl:with-param name="s" select="dsDescriptionValue"/></xsl:call-template>
              </xsl:for-each>
            </gco:CharacterString>
          </gmd:abstract>
          <xsl:if test="string($gg/geogPurpose)">
            <gmd:purpose><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="$gg/geogPurpose"/></xsl:call-template></gco:CharacterString></gmd:purpose>
          </xsl:if>
          <xsl:call-template name="note-element"><xsl:with-param name="key" select="'credit'"/><xsl:with-param name="element" select="'gmd:credit'"/></xsl:call-template>
          <xsl:for-each select="$gg/geogDatasetStatus">
            <gmd:status><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_ProgressCode'"/><xsl:with-param name="value" select="."/></xsl:call-template></gmd:status>
          </xsl:for-each>
          <xsl:for-each select="$cit/datasetContact">
            <gmd:pointOfContact><xsl:call-template name="contact-party"><xsl:with-param name="role" select="'pointOfContact'"/></xsl:call-template></gmd:pointOfContact>
          </xsl:for-each>
          <xsl:for-each select="$gg/maintenanceAndUpdateFrequency">
            <gmd:resourceMaintenance>
              <gmd:MD_MaintenanceInformation>
                <gmd:maintenanceAndUpdateFrequency><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_MaintenanceFrequencyCode'"/><xsl:with-param name="value" select="."/></xsl:call-template></gmd:maintenanceAndUpdateFrequency>
              </gmd:MD_MaintenanceInformation>
            </gmd:resourceMaintenance>
          </xsl:for-each>
          <xsl:for-each select="$gg/illustration[string(illustrationFile)]">
            <gmd:graphicOverview>
              <gmd:MD_BrowseGraphic>
                <gmd:fileName><gco:CharacterString><xsl:value-of select="illustrationFile"/></gco:CharacterString></gmd:fileName>
                <xsl:if test="string(illustrationDescription)"><gmd:fileDescription><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="illustrationDescription"/></xsl:call-template></gco:CharacterString></gmd:fileDescription></xsl:if>
                <xsl:if test="string(illustrationFormat)"><gmd:fileType><gco:CharacterString><xsl:value-of select="illustrationFormat"/></gco:CharacterString></gmd:fileType></xsl:if>
              </gmd:MD_BrowseGraphic>
            </gmd:graphicOverview>
          </xsl:for-each>
          <xsl:call-template name="keywords"/>
          <xsl:call-template name="constraints"/>
          <xsl:for-each select="$gg/spatialRepresentationType">
            <gmd:spatialRepresentationType><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_SpatialRepresentationTypeCode'"/><xsl:with-param name="value" select="."/></xsl:call-template></gmd:spatialRepresentationType>
          </xsl:for-each>
          <xsl:for-each select="$gg/equivalentScale">
            <gmd:spatialResolution><gmd:MD_Resolution><gmd:equivalentScale><gmd:MD_RepresentativeFraction><gmd:denominator><gco:Integer><xsl:value-of select="."/></gco:Integer></gmd:denominator></gmd:MD_RepresentativeFraction></gmd:equivalentScale></gmd:MD_Resolution></gmd:spatialResolution>
          </xsl:for-each>
          <xsl:for-each select="$gg/resolutionDistance[string(resolutionDistanceValue)]">
            <gmd:spatialResolution><gmd:MD_Resolution><gmd:distance><gco:Distance uom="{resolutionDistanceUnit}"><xsl:value-of select="resolutionDistanceValue"/></gco:Distance></gmd:distance></gmd:MD_Resolution></gmd:spatialResolution>
          </xsl:for-each>
          <xsl:for-each select="$cit/language">
            <gmd:language><xsl:call-template name="language-code"><xsl:with-param name="lang" select="."/></xsl:call-template></gmd:language>
          </xsl:for-each>
          <xsl:if test="not($cit/language)">
            <gmd:language><xsl:call-template name="language-code"><xsl:with-param name="lang" select="$ds/metadataLanguage"/></xsl:call-template></gmd:language>
          </xsl:if>
          <gmd:characterSet><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_CharacterSetCode'"/><xsl:with-param name="value" select="'utf8'"/></xsl:call-template></gmd:characterSet>
          <xsl:for-each select="$gg/topicCategory">
            <gmd:topicCategory><gmd:MD_TopicCategoryCode><xsl:value-of select="."/></gmd:MD_TopicCategoryCode></gmd:topicCategory>
          </xsl:for-each>
          <xsl:if test="$gg/geogSoftware">
            <gmd:environmentDescription>
              <gco:CharacterString>
                <xsl:for-each select="$gg/geogSoftware">
                  <xsl:if test="position() &gt; 1">; </xsl:if>
                  <xsl:value-of select="normalize-space(concat(geogSoftwareName, ' ', geogSoftwareVersion))"/>
                </xsl:for-each>
              </gco:CharacterString>
            </gmd:environmentDescription>
          </xsl:if>
          <xsl:call-template name="extent"/>
          <xsl:call-template name="note-element"><xsl:with-param name="key" select="'supplementalInformation'"/><xsl:with-param name="element" select="'gmd:supplementalInformation'"/></xsl:call-template>
        </gmd:MD_DataIdentification>
      </gmd:identificationInfo>

      <!-- Contenido de los ráster -->
      <xsl:for-each select="$gg/coverageDescription[string(coverageContentType) or string(attributeDescription)]">
        <gmd:contentInfo>
          <gmd:MD_CoverageDescription>
            <gmd:attributeDescription>
              <gco:RecordType><xsl:call-template name="html2text"><xsl:with-param name="s" select="attributeDescription"/></xsl:call-template></gco:RecordType>
            </gmd:attributeDescription>
            <gmd:contentType><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_CoverageContentTypeCode'"/><xsl:with-param name="value" select="coverageContentType"/></xsl:call-template></gmd:contentType>
          </gmd:MD_CoverageDescription>
        </gmd:contentInfo>
      </xsl:for-each>

      <xsl:call-template name="distribution"/>
      <xsl:call-template name="quality"/>
    </gmd:MD_Metadata>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Citación del recurso -->
  <xsl:template name="citation">
    <gmd:citation>
      <gmd:CI_Citation>
        <gmd:title><gco:CharacterString><xsl:value-of select="$cit/title"/></gco:CharacterString></gmd:title>
        <xsl:for-each select="$cit/alternativeTitle">
          <gmd:alternateTitle><gco:CharacterString><xsl:value-of select="."/></gco:CharacterString></gmd:alternateTitle>
        </xsl:for-each>
        <!-- productionDate = fecha «creation» de la ficha, distributionDate = «publication»; publicationDate del dataset en Dataverse = «revision» -->
        <xsl:call-template name="ci-date"><xsl:with-param name="date" select="$cit/productionDate"/><xsl:with-param name="type" select="'creation'"/></xsl:call-template>
        <xsl:call-template name="ci-date"><xsl:with-param name="date" select="$cit/distributionDate"/><xsl:with-param name="type" select="'publication'"/></xsl:call-template>
        <xsl:call-template name="ci-date"><xsl:with-param name="date" select="$ds/publicationDate"/><xsl:with-param name="type" select="'revision'"/></xsl:call-template>
        <xsl:if test="not($cit/productionDate or $cit/distributionDate or $ds/publicationDate)">
          <gmd:date gco:nilReason="unknown"/>
        </xsl:if>
        <xsl:if test="string($doi)">
          <gmd:identifier>
            <gmd:MD_Identifier><gmd:code><gco:CharacterString><xsl:value-of select="concat('https://doi.org/', $doi)"/></gco:CharacterString></gmd:code></gmd:MD_Identifier>
          </gmd:identifier>
        </xsl:if>
        <!-- Responsables citados -->
        <xsl:for-each select="$cit/author">
          <gmd:citedResponsibleParty>
            <xsl:call-template name="party">
              <xsl:with-param name="name" select="authorName"/>
              <xsl:with-param name="org" select="authorAffiliation"/>
              <xsl:with-param name="is-org" select="authorIdentifierScheme = 'ROR'"/>
              <xsl:with-param name="role" select="'author'"/>
            </xsl:call-template>
          </gmd:citedResponsibleParty>
        </xsl:for-each>
        <xsl:for-each select="$cit/producer">
          <gmd:citedResponsibleParty>
            <xsl:call-template name="party">
              <xsl:with-param name="name" select="producerName"/>
              <xsl:with-param name="org" select="producerAffiliation"/>
              <xsl:with-param name="is-org" select="not(string(producerAffiliation))"/>
              <xsl:with-param name="url" select="producerURL"/>
              <xsl:with-param name="role" select="'resourceProvider'"/>
            </xsl:call-template>
          </gmd:citedResponsibleParty>
        </xsl:for-each>
        <xsl:for-each select="$cit/contributor[string(contributorName)]">
          <gmd:citedResponsibleParty>
            <xsl:call-template name="party">
              <xsl:with-param name="name" select="contributorName"/>
              <xsl:with-param name="role"><xsl:call-template name="contributor-role"><xsl:with-param name="type" select="contributorType"/></xsl:call-template></xsl:with-param>
            </xsl:call-template>
          </gmd:citedResponsibleParty>
        </xsl:for-each>
        <xsl:for-each select="$gg/presentationForm">
          <gmd:presentationForm><xsl:call-template name="codelist"><xsl:with-param name="list" select="'CI_PresentationFormCode'"/><xsl:with-param name="value" select="."/></xsl:call-template></gmd:presentationForm>
        </xsl:for-each>
        <xsl:call-template name="note-element"><xsl:with-param name="key" select="'otherCitationDetails'"/><xsl:with-param name="element" select="'gmd:otherCitationDetails'"/></xsl:call-template>
      </gmd:CI_Citation>
    </gmd:citation>
  </xsl:template>

  <xsl:template name="ci-date">
    <xsl:param name="date"/>
    <xsl:param name="type"/>
    <xsl:if test="string($date)">
      <gmd:date>
        <gmd:CI_Date>
          <gmd:date><gco:Date><xsl:value-of select="substring($date, 1, 10)"/></gco:Date></gmd:date>
          <gmd:dateType><xsl:call-template name="codelist"><xsl:with-param name="list" select="'CI_DateTypeCode'"/><xsl:with-param name="value" select="$type"/></xsl:call-template></gmd:dateType>
        </gmd:CI_Date>
      </gmd:date>
    </xsl:if>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Palabras clave agrupadas por vocabulario (keywordVocabulary); lugares también desde geospatial -->
  <xsl:template name="keywords">
    <xsl:for-each select="$cit/keyword[generate-id() = generate-id(key('kw-by-vocab', string(keywordVocabulary))[1])]">
      <xsl:variable name="vocab" select="string(keywordVocabulary)"/>
      <gmd:descriptiveKeywords>
        <gmd:MD_Keywords>
          <xsl:for-each select="key('kw-by-vocab', $vocab)">
            <gmd:keyword><gco:CharacterString><xsl:value-of select="keywordValue"/></gco:CharacterString></gmd:keyword>
          </xsl:for-each>
          <xsl:variable name="type">
            <xsl:choose>
              <xsl:when test="$vocab = 'Tema'">theme</xsl:when>
              <xsl:when test="$vocab = 'Lugar'">place</xsl:when>
              <xsl:when test="$vocab = 'Temporal'">temporal</xsl:when>
              <xsl:when test="$vocab = 'Disciplina'">discipline</xsl:when>
              <xsl:when test="$vocab = 'Estrato'">stratum</xsl:when>
            </xsl:choose>
          </xsl:variable>
          <xsl:if test="string($type)">
            <gmd:type><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_KeywordTypeCode'"/><xsl:with-param name="value" select="$type"/></xsl:call-template></gmd:type>
          </xsl:if>
          <!-- Un vocabulario que no es un tipo («Instrumento», «Proyecto» o el título de un tesauro) va como tesauro -->
          <xsl:if test="string($vocab) and not(string($type))">
            <gmd:thesaurusName>
              <gmd:CI_Citation>
                <gmd:title><gco:CharacterString><xsl:value-of select="$vocab"/></gco:CharacterString></gmd:title>
                <gmd:date gco:nilReason="unknown"/>
                <xsl:if test="string(keywordVocabularyURI)">
                  <gmd:identifier><gmd:MD_Identifier><gmd:code><gco:CharacterString><xsl:value-of select="keywordVocabularyURI"/></gco:CharacterString></gmd:code></gmd:MD_Identifier></gmd:identifier>
                </xsl:if>
              </gmd:CI_Citation>
            </gmd:thesaurusName>
          </xsl:if>
        </gmd:MD_Keywords>
      </gmd:descriptiveKeywords>
    </xsl:for-each>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Licencia y condiciones de acceso -->
  <xsl:template name="constraints">
    <xsl:if test="$dv/license or string($dv/termsOfUse) or $inst/access/accessType">
      <gmd:resourceConstraints>
        <gmd:MD_LegalConstraints>
          <xsl:if test="$dv/license">
            <gmd:useLimitation><gco:CharacterString><xsl:value-of select="normalize-space(concat($dv/license/name, ' ', $dv/license/uri))"/></gco:CharacterString></gmd:useLimitation>
          </xsl:if>
          <xsl:if test="string($dv/termsOfUse)">
            <gmd:useLimitation><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="$dv/termsOfUse"/></xsl:call-template></gco:CharacterString></gmd:useLimitation>
          </xsl:if>
          <gmd:useConstraints><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_RestrictionCode'"/><xsl:with-param name="value" select="'license'"/></xsl:call-template></gmd:useConstraints>
          <!-- PENDIENTE: decidir si accessType va aquí (otherConstraints) o se omite -->
          <xsl:if test="$inst/access/accessType">
            <gmd:otherConstraints><gco:CharacterString><xsl:value-of select="$inst/access/accessType"/></gco:CharacterString></gmd:otherConstraints>
          </xsl:if>
        </gmd:MD_LegalConstraints>
      </gmd:resourceConstraints>
    </xsl:if>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Extensión geográfica y temporal -->
  <xsl:template name="extent">
    <xsl:if test="$geo/geographicBoundingBox or $gg/geogDateRange or string($geo/geographicCoverageDescription)">
      <gmd:extent>
        <gmd:EX_Extent>
          <xsl:if test="string($geo/geographicCoverageDescription)">
            <gmd:description><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="$geo/geographicCoverageDescription"/></xsl:call-template></gco:CharacterString></gmd:description>
          </xsl:if>
          <xsl:for-each select="$geo/geographicBoundingBox">
            <gmd:geographicElement>
              <gmd:EX_GeographicBoundingBox>
                <gmd:westBoundLongitude><gco:Decimal><xsl:value-of select="westLongitude"/></gco:Decimal></gmd:westBoundLongitude>
                <gmd:eastBoundLongitude><gco:Decimal><xsl:value-of select="eastLongitude"/></gco:Decimal></gmd:eastBoundLongitude>
                <gmd:southBoundLatitude><gco:Decimal><xsl:value-of select="southLatitude"/></gco:Decimal></gmd:southBoundLatitude>
                <gmd:northBoundLatitude><gco:Decimal><xsl:value-of select="northLatitude"/></gco:Decimal></gmd:northBoundLatitude>
              </gmd:EX_GeographicBoundingBox>
            </gmd:geographicElement>
          </xsl:for-each>
          <!-- PENDIENTE: geographicCoverage (país, departamento, municipio) → EX_GeographicDescription o palabras clave de lugar -->
          <xsl:for-each select="$gg/geogDateRange[string(geogStartDate) or string(geogEndDate)]">
            <gmd:temporalElement>
              <gmd:EX_TemporalExtent>
                <gmd:extent>
                  <gml:TimePeriod gml:id="{concat('periodo', position())}">
                    <gml:beginPosition><xsl:value-of select="geogStartDate"/></gml:beginPosition>
                    <gml:endPosition><xsl:value-of select="geogEndDate"/></gml:endPosition>
                  </gml:TimePeriod>
                </gmd:extent>
              </gmd:EX_TemporalExtent>
            </gmd:temporalElement>
          </xsl:for-each>
        </gmd:EX_Extent>
      </gmd:extent>
    </xsl:if>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Distribución: formatos, distribuidores, enlaces -->
  <xsl:template name="distribution">
    <gmd:distributionInfo>
      <gmd:MD_Distribution>
        <xsl:for-each select="$gg/distributionFormat">
          <gmd:distributionFormat>
            <gmd:MD_Format>
              <gmd:name><gco:CharacterString><xsl:value-of select="."/></gco:CharacterString></gmd:name>
              <gmd:version gco:nilReason="unknown"/>
            </gmd:MD_Format>
          </gmd:distributionFormat>
        </xsl:for-each>
        <xsl:for-each select="$cit/distributor[string(distributorName)]">
          <gmd:distributor>
            <gmd:MD_Distributor>
              <gmd:distributorContact>
                <xsl:call-template name="party">
                  <xsl:with-param name="name" select="distributorName"/>
                  <xsl:with-param name="org" select="distributorAffiliation"/>
                  <xsl:with-param name="is-org" select="not(string(distributorAffiliation))"/>
                  <xsl:with-param name="url" select="distributorURL"/>
                  <xsl:with-param name="role" select="'distributor'"/>
                </xsl:call-template>
              </gmd:distributorContact>
            </gmd:MD_Distributor>
          </gmd:distributor>
        </xsl:for-each>
        <gmd:transferOptions>
          <gmd:MD_DigitalTransferOptions>
            <!-- La página del dataset en Dataverse -->
            <xsl:if test="string($landing)">
              <xsl:call-template name="online">
                <xsl:with-param name="url" select="$landing"/>
                <xsl:with-param name="protocol" select="'WWW:LINK'"/>
                <xsl:with-param name="name" select="'Dataverse'"/>
                <xsl:with-param name="function" select="'information'"/>
              </xsl:call-template>
            </xsl:if>
            <!-- Las referencias externas (copias, servicios web; protocolo en externalFileFormat) -->
            <xsl:for-each select="$ext/externalReference[string(externalReferenceURL)]">
              <xsl:call-template name="online">
                <xsl:with-param name="url" select="externalReferenceURL"/>
                <xsl:with-param name="protocol" select="externalFileFormat"/>
                <xsl:with-param name="name"><xsl:call-template name="html2text"><xsl:with-param name="s" select="citationText"/></xsl:call-template></xsl:with-param>
                <xsl:with-param name="description"><xsl:call-template name="html2text"><xsl:with-param name="s" select="externalReferenceNote"/></xsl:call-template></xsl:with-param>
              </xsl:call-template>
            </xsl:for-each>
            <!-- PENDIENTE: archivos del dataset (datasetVersion/files) como enlaces de descarga -->
          </gmd:MD_DigitalTransferOptions>
        </gmd:transferOptions>
      </gmd:MD_Distribution>
    </gmd:distributionInfo>
  </xsl:template>

  <xsl:template name="online">
    <xsl:param name="url"/>
    <xsl:param name="protocol"/>
    <xsl:param name="name"/>
    <xsl:param name="description"/>
    <xsl:param name="function"/>
    <gmd:onLine>
      <gmd:CI_OnlineResource>
        <gmd:linkage><gmd:URL><xsl:value-of select="$url"/></gmd:URL></gmd:linkage>
        <xsl:if test="string($protocol)"><gmd:protocol><gco:CharacterString><xsl:value-of select="$protocol"/></gco:CharacterString></gmd:protocol></xsl:if>
        <xsl:if test="string($name)"><gmd:name><gco:CharacterString><xsl:value-of select="$name"/></gco:CharacterString></gmd:name></xsl:if>
        <xsl:if test="string($description)"><gmd:description><gco:CharacterString><xsl:value-of select="$description"/></gco:CharacterString></gmd:description></xsl:if>
        <xsl:if test="string($function)"><gmd:function><xsl:call-template name="codelist"><xsl:with-param name="list" select="'CI_OnLineFunctionCode'"/><xsl:with-param name="value" select="$function"/></xsl:call-template></gmd:function></xsl:if>
      </gmd:CI_OnlineResource>
    </gmd:onLine>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Calidad y linaje -->
  <xsl:template name="quality">
    <xsl:if test="string($gg/lineage) or string($gg/geographicQualityControl)">
      <gmd:dataQualityInfo>
        <gmd:DQ_DataQuality>
          <gmd:scope>
            <gmd:DQ_Scope>
              <gmd:level><xsl:call-template name="codelist"><xsl:with-param name="list" select="'MD_ScopeCode'"/><xsl:with-param name="value" select="'dataset'"/></xsl:call-template></gmd:level>
              <xsl:if test="string($gg/geographicQualityControl)">
                <gmd:levelDescription>
                  <gmd:MD_ScopeDescription><gmd:other><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="$gg/geographicQualityControl"/></xsl:call-template></gco:CharacterString></gmd:other></gmd:MD_ScopeDescription>
                </gmd:levelDescription>
              </xsl:if>
            </gmd:DQ_Scope>
          </gmd:scope>
          <xsl:if test="string($gg/lineage)">
            <gmd:lineage>
              <gmd:LI_Lineage>
                <gmd:statement><gco:CharacterString><xsl:call-template name="html2text"><xsl:with-param name="s" select="$gg/lineage"/></xsl:call-template></gco:CharacterString></gmd:statement>
              </gmd:LI_Lineage>
            </gmd:lineage>
          </xsl:if>
        </gmd:DQ_DataQuality>
      </gmd:dataQualityInfo>
    </xsl:if>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Responsables -->

  <!-- datasetContact (nodo actual): nombre; la afiliación es la organización; correo -->
  <xsl:template name="contact-party">
    <xsl:param name="role"/>
    <xsl:call-template name="party">
      <xsl:with-param name="name" select="datasetContactName"/>
      <xsl:with-param name="org" select="datasetContactAffiliation"/>
      <xsl:with-param name="is-org" select="not(string(datasetContactAffiliation))"/>
      <xsl:with-param name="email" select="datasetContactEmail"/>
      <xsl:with-param name="role" select="$role"/>
    </xsl:call-template>
  </xsl:template>

  <!-- Regla de la migración: si hay persona, el nombre es la persona y la organización va en la afiliación;
       si no, el nombre es la organización (sin afiliación). -->
  <xsl:template name="party">
    <xsl:param name="name"/>
    <xsl:param name="org"/>
    <xsl:param name="is-org" select="false()"/>
    <xsl:param name="email"/>
    <xsl:param name="url"/>
    <xsl:param name="role"/>
    <gmd:CI_ResponsibleParty>
      <xsl:choose>
        <xsl:when test="$is-org">
          <gmd:organisationName><gco:CharacterString><xsl:value-of select="$name"/></gco:CharacterString></gmd:organisationName>
        </xsl:when>
        <xsl:otherwise>
          <gmd:individualName><gco:CharacterString><xsl:value-of select="$name"/></gco:CharacterString></gmd:individualName>
          <xsl:if test="string($org)"><gmd:organisationName><gco:CharacterString><xsl:value-of select="$org"/></gco:CharacterString></gmd:organisationName></xsl:if>
        </xsl:otherwise>
      </xsl:choose>
      <xsl:if test="string($email) or string($url)">
        <gmd:contactInfo>
          <gmd:CI_Contact>
            <xsl:if test="string($email)">
              <gmd:address><gmd:CI_Address><gmd:electronicMailAddress><gco:CharacterString><xsl:value-of select="$email"/></gco:CharacterString></gmd:electronicMailAddress></gmd:CI_Address></gmd:address>
            </xsl:if>
            <xsl:if test="string($url)">
              <gmd:onlineResource><gmd:CI_OnlineResource><gmd:linkage><gmd:URL><xsl:value-of select="$url"/></gmd:URL></gmd:linkage></gmd:CI_OnlineResource></gmd:onlineResource>
            </xsl:if>
          </gmd:CI_Contact>
        </gmd:contactInfo>
      </xsl:if>
      <gmd:role><xsl:call-template name="codelist"><xsl:with-param name="list" select="'CI_RoleCode'"/><xsl:with-param name="value" select="$role"/></xsl:call-template></gmd:role>
    </gmd:CI_ResponsibleParty>
  </xsl:template>

  <!-- contributorType → CI_RoleCode (tabla del equipo, 22/10/2026; códigos 2014 conservados el 18/11/2026) -->
  <xsl:template name="contributor-role">
    <xsl:param name="type"/>
    <xsl:choose>
      <xsl:when test="$type = 'Data Collector' or $type = 'Researcher' or $type = 'Research Group'">resourceProvider</xsl:when>
      <xsl:when test="$type = 'Data Curator'">processor</xsl:when>
      <xsl:when test="$type = 'Data Manager'">custodian</xsl:when>
      <xsl:when test="$type = 'Editor'">editor</xsl:when>
      <xsl:when test="$type = 'Funder'">funder</xsl:when>
      <xsl:when test="$type = 'Hosting Institution'">publisher</xsl:when>
      <xsl:when test="$type = 'Project Leader' or $type = 'Project Manager' or $type = 'Work Package Leader'">principalInvestigator</xsl:when>
      <xsl:when test="$type = 'Project Member'">contributor</xsl:when>
      <xsl:when test="$type = 'Related Person'">collaborator</xsl:when>
      <xsl:when test="$type = 'Rights Holder'">rightsHolder</xsl:when>
      <xsl:when test="$type = 'Sponsor'">sponsor</xsl:when>
      <xsl:when test="$type = 'Supervisor'">originator</xsl:when>
      <!-- PENDIENTE: «Other» sin rol definido en la tabla del equipo -->
      <xsl:otherwise>collaborator</xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Utilidades -->

  <xsl:template name="codelist">
    <xsl:param name="list"/>
    <xsl:param name="value"/>
    <xsl:element name="gmd:{$list}">
      <xsl:attribute name="codeList"><xsl:value-of select="concat($codelists, '#', $list)"/></xsl:attribute>
      <xsl:attribute name="codeListValue"><xsl:value-of select="$value"/></xsl:attribute>
      <xsl:value-of select="$value"/>
    </xsl:element>
  </xsl:template>

  <!-- Idioma de Dataverse (vocabulario language de citation, o código del idioma de los metadatos) → ISO 639-2 -->
  <xsl:template name="language-code">
    <xsl:param name="lang"/>
    <xsl:variable name="code">
      <xsl:choose>
        <xsl:when test="$lang = 'Spanish, Castilian' or $lang = 'es' or not(string($lang))">spa</xsl:when>
        <xsl:when test="$lang = 'English' or $lang = 'en'">eng</xsl:when>
        <xsl:when test="$lang = 'Portuguese' or $lang = 'pt'">por</xsl:when>
        <xsl:when test="$lang = 'French' or $lang = 'fr'">fre</xsl:when>
        <!-- PENDIENTE: otros idiomas (código en la columna identifier del vocabulario language de citation.tsv) -->
        <xsl:otherwise><xsl:value-of select="$lang"/></xsl:otherwise>
      </xsl:choose>
    </xsl:variable>
    <gmd:LanguageCode codeList="http://www.loc.gov/standards/iso639-2/" codeListValue="{$code}" codeSpace="ISO639-2"><xsl:value-of select="$code"/></gmd:LanguageCode>
  </xsl:template>

  <!-- Línea «clave: valor» de notesText → elemento ISO (credit, supplementalInformation, otherCitationDetails) -->
  <xsl:template name="note-element">
    <xsl:param name="key"/>
    <xsl:param name="element"/>
    <xsl:variable name="marker" select="concat($nl, $key, ': ')"/>
    <xsl:variable name="text" select="concat($nl, $notes, $nl)"/>
    <xsl:if test="contains($text, $marker)">
      <xsl:element name="{$element}">
        <gco:CharacterString><xsl:value-of select="substring-before(substring-after($text, $marker), $nl)"/></gco:CharacterString>
      </xsl:element>
    </xsl:if>
  </xsl:template>

  <!-- HTML de los campos textbox → texto: </p><p> = línea en blanco, <br> = salto de línea, sin etiquetas, entidades resueltas -->
  <xsl:template name="html2text">
    <xsl:param name="s"/>
    <xsl:variable name="a"><xsl:call-template name="replace"><xsl:with-param name="s" select="$s"/><xsl:with-param name="from" select="'&lt;/p&gt;&lt;p&gt;'"/><xsl:with-param name="to" select="concat($nl, $nl)"/></xsl:call-template></xsl:variable>
    <xsl:variable name="b"><xsl:call-template name="replace"><xsl:with-param name="s" select="$a"/><xsl:with-param name="from" select="'&lt;br&gt;'"/><xsl:with-param name="to" select="$nl"/></xsl:call-template></xsl:variable>
    <xsl:variable name="c"><xsl:call-template name="strip-tags"><xsl:with-param name="s" select="$b"/></xsl:call-template></xsl:variable>
    <xsl:variable name="d"><xsl:call-template name="replace"><xsl:with-param name="s" select="$c"/><xsl:with-param name="from" select="'&amp;lt;'"/><xsl:with-param name="to" select="'&lt;'"/></xsl:call-template></xsl:variable>
    <xsl:variable name="e"><xsl:call-template name="replace"><xsl:with-param name="s" select="$d"/><xsl:with-param name="from" select="'&amp;gt;'"/><xsl:with-param name="to" select="'&gt;'"/></xsl:call-template></xsl:variable>
    <xsl:variable name="f"><xsl:call-template name="replace"><xsl:with-param name="s" select="$e"/><xsl:with-param name="from" select="'&amp;quot;'"/><xsl:with-param name="to" select="'&quot;'"/></xsl:call-template></xsl:variable>
    <xsl:call-template name="replace"><xsl:with-param name="s" select="$f"/><xsl:with-param name="from" select="'&amp;amp;'"/><xsl:with-param name="to" select="'&amp;'"/></xsl:call-template>
  </xsl:template>

  <xsl:template name="strip-tags">
    <xsl:param name="s"/>
    <xsl:choose>
      <xsl:when test="contains($s, '&lt;') and contains(substring-after($s, '&lt;'), '&gt;')">
        <xsl:value-of select="substring-before($s, '&lt;')"/>
        <xsl:call-template name="strip-tags"><xsl:with-param name="s" select="substring-after(substring-after($s, '&lt;'), '&gt;')"/></xsl:call-template>
      </xsl:when>
      <xsl:otherwise><xsl:value-of select="$s"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <xsl:template name="replace">
    <xsl:param name="s"/>
    <xsl:param name="from"/>
    <xsl:param name="to"/>
    <xsl:choose>
      <xsl:when test="string($from) and contains($s, $from)">
        <xsl:value-of select="substring-before($s, $from)"/><xsl:value-of select="$to"/>
        <xsl:call-template name="replace"><xsl:with-param name="s" select="substring-after($s, $from)"/><xsl:with-param name="from" select="$from"/><xsl:with-param name="to" select="$to"/></xsl:call-template>
      </xsl:when>
      <xsl:otherwise><xsl:value-of select="$s"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

</xsl:stylesheet>
