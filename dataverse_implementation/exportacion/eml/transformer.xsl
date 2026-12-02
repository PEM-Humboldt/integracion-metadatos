<?xml version="1.0" encoding="UTF-8"?>
<!--
  Exportación EML (perfil de metadatos GBIF 1.3, EML 2.2.0, el que escribe el IPT actual) de un dataset de
  Dataverse 6.10.1 de la colección biologico.

  Entrada: el documento <root> que el exporter-transformer de GDCC construye a partir de dataverse_json (bloques en
  forma simple: root/datasetVersion/metadataBlocks/<bloque>/<campo>; una lista = el elemento repetido; sin atributos).
  Es la misma entrada que la del exportador ISO 19139; empaquetado/crear_dwca.py la reproduce fuera de Dataverse.
  XSLT 1.0 sin extensiones (procesador XSLT del JDK).

  Reglas: columna export_note de testCeiba/mapping/crosswalk.csv (resumida en mapa/mapa_exportacion_eml.csv) y
  correspondencia de roles del 05/11/2026 (preparingMigration/ceiba/personas_roles_dataverse.csv), invertida.
  Textos HTML de los campos textbox → <para>: <p> → <para>, <em>/<i> → <emphasis>, <a href> → <ulink>.
  Los elementos que el IPT regenera al publicar (packageId, alternateIdentifier del IPT, pubDate, dateStamp,
  licencia según la elegida en el IPT, physical, replaces) se escriben con lo que da Dataverse o se omiten.

  29/11/2026, preparado con una instalación local de prueba. Probado sin conexión con lxml sobre ejemplos/; salida
  válida contra el XSD del perfil GBIF 1.3 (02/12/2026, pruebas/validar_esquemas.py, tras corregir el orden de
  collection). NO probado dentro de Dataverse ni importado en un IPT.
  Rutas relativas a la carpeta del módulo (dataverse_implementation/exportacion/eml/).
  Las partes marcadas «PENDIENTE» están en la lista de decisiones de plan_exportacion_dwca_ipt.md.
-->
<xsl:stylesheet version="1.0"
    xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
    xmlns:eml="https://eml.ecoinformatics.org/eml-2.2.0"
    xmlns:dc="http://purl.org/dc/terms/"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    exclude-result-prefixes="">

  <xsl:output method="xml" encoding="UTF-8" indent="yes"/>
  <xsl:param name="language-code" select="'es'"/>

  <xsl:variable name="ds" select="/root"/>
  <xsl:variable name="dv" select="/root/datasetVersion"/>
  <xsl:variable name="cit" select="/root/datasetVersion/metadataBlocks/citation"/>
  <xsl:variable name="geo" select="/root/datasetVersion/metadataBlocks/geospatial"/>
  <xsl:variable name="bio" select="/root/datasetVersion/metadataBlocks/biologicalMetadata"/>
  <xsl:variable name="ext" select="/root/datasetVersion/metadataBlocks/externalReferences"/>
  <xsl:variable name="inst" select="/root/datasetVersion/metadataBlocks/institutional"/>
  <xsl:variable name="nl" select="'&#10;'"/>
  <xsl:variable name="doi">
    <xsl:if test="$ds/protocol = 'doi'"><xsl:value-of select="concat($ds/authority, '/', $ds/identifier)"/></xsl:if>
  </xsl:variable>
  <xsl:variable name="doi-url">
    <xsl:choose>
      <xsl:when test="string($doi)"><xsl:value-of select="concat('https://doi.org/', $doi)"/></xsl:when>
      <xsl:otherwise><xsl:value-of select="$ds/persistentUrl"/></xsl:otherwise>
    </xsl:choose>
  </xsl:variable>
  <xsl:variable name="lang">
    <xsl:call-template name="language-code"><xsl:with-param name="lang" select="($cit/language | $ds/metadataLanguage)[1]"/></xsl:call-template>
  </xsl:variable>
  <!-- Proyecto del EML: la primera entrada de institutional/project con título (la del inventario I2D solo tiene nombre corto y código) -->
  <xsl:variable name="project" select="$inst/project[string(projectName)][1]"/>

  <xsl:key name="kw-by-vocab" match="/root/datasetVersion/metadataBlocks/citation/keyword" use="string(keywordVocabulary)"/>
  <xsl:key name="contrib-by-name" match="/root/datasetVersion/metadataBlocks/citation/contributor" use="string(contributorName)"/>

  <!-- ===================================================================================== -->
  <xsl:template match="/">
    <eml:eml packageId="{$doi-url}" system="http://gbif.org" scope="system" xml:lang="{$lang}"
             xsi:schemaLocation="https://eml.ecoinformatics.org/eml-2.2.0 https://rs.gbif.org/schema/eml-gbif-profile/1.3/eml.xsd">
      <dataset>
        <xsl:if test="string($doi-url)"><alternateIdentifier><xsl:value-of select="$doi-url"/></alternateIdentifier></xsl:if>
        <xsl:for-each select="$cit/alternativeTitle[1]"><shortName><xsl:value-of select="."/></shortName></xsl:for-each>
        <title xml:lang="{$lang}"><xsl:value-of select="$cit/title"/></title>

        <!-- producer → creator; distributor → metadataProvider (correspondencia del 05/11/2026, invertida) -->
        <xsl:for-each select="$cit/producer[string(producerName)]">
          <creator><xsl:call-template name="party"><xsl:with-param name="name" select="producerName"/><xsl:with-param name="org" select="producerAffiliation"/><xsl:with-param name="url" select="producerURL"/></xsl:call-template></creator>
        </xsl:for-each>
        <xsl:if test="not($cit/producer[string(producerName)])">
          <xsl:for-each select="$cit/author[string(authorName)]">
            <creator><xsl:call-template name="party"><xsl:with-param name="name" select="authorName"/><xsl:with-param name="org" select="authorAffiliation"/></xsl:call-template></creator>
          </xsl:for-each>
        </xsl:if>
        <xsl:for-each select="$cit/distributor[string(distributorName)]">
          <metadataProvider><xsl:call-template name="party"><xsl:with-param name="name" select="distributorName"/><xsl:with-param name="org" select="distributorAffiliation"/><xsl:with-param name="url" select="distributorURL"/></xsl:call-template></metadataProvider>
        </xsl:for-each>

        <!-- contributor → associatedParty con su rol, salvo «Project Member» (va a project/personnel) y los tipos
             de las mismas personas que también son Project Member (su rol va al personnel) -->
        <xsl:for-each select="$cit/contributor[string(contributorName) and contributorType != 'Project Member']">
          <xsl:variable name="name" select="string(contributorName)"/>
          <xsl:if test="not(key('contrib-by-name', $name)[contributorType = 'Project Member'])">
            <associatedParty>
              <xsl:call-template name="party"><xsl:with-param name="name" select="contributorName"/></xsl:call-template>
              <role><xsl:call-template name="contributor-role"><xsl:with-param name="type" select="contributorType"/></xsl:call-template></role>
            </associatedParty>
          </xsl:if>
        </xsl:for-each>

        <xsl:if test="string($ds/publicationDate)"><pubDate><xsl:value-of select="$ds/publicationDate"/></pubDate></xsl:if>
        <language><xsl:value-of select="$lang"/></language>
        <abstract>
          <xsl:for-each select="$cit/dsDescription">
            <xsl:call-template name="paras"><xsl:with-param name="s" select="dsDescriptionValue"/></xsl:call-template>
          </xsl:for-each>
        </abstract>
        <xsl:call-template name="keywords"/>
        <xsl:if test="string($cit/notesText)">
          <additionalInfo><xsl:call-template name="paras"><xsl:with-param name="s" select="$cit/notesText"/></xsl:call-template></additionalInfo>
        </xsl:if>
        <xsl:call-template name="rights"/>
        <xsl:call-template name="coverage"/>
        <xsl:if test="string($bio/purpose)"><purpose><xsl:call-template name="paras"><xsl:with-param name="s" select="$bio/purpose"/></xsl:call-template></purpose></xsl:if>
        <xsl:if test="string($bio/introduction)"><introduction><xsl:call-template name="paras"><xsl:with-param name="s" select="$bio/introduction"/></xsl:call-template></introduction></xsl:if>
        <xsl:if test="string($bio/gettingStarted)"><gettingStarted><xsl:call-template name="paras"><xsl:with-param name="s" select="$bio/gettingStarted"/></xsl:call-template></gettingStarted></xsl:if>
        <xsl:if test="string($inst/acknowledgement)"><acknowledgements><xsl:call-template name="paras"><xsl:with-param name="s" select="$inst/acknowledgement"/></xsl:call-template></acknowledgements></xsl:if>
        <!-- PENDIENTE: maintenance no se migró (casi siempre el valor por defecto del IPT); el IPT lo pide al publicar -->

        <xsl:for-each select="$cit/datasetContact">
          <contact><xsl:call-template name="party"><xsl:with-param name="name" select="datasetContactName"/><xsl:with-param name="org" select="datasetContactAffiliation"/><xsl:with-param name="email" select="datasetContactEmail"/></xsl:call-template></contact>
        </xsl:for-each>
        <xsl:call-template name="methods"/>
        <xsl:call-template name="project"/>
      </dataset>
      <xsl:call-template name="gbif"/>
    </eml:eml>
  </xsl:template>

  <!-- ===================================================================================== -->
  <xsl:template name="keywords">
    <xsl:for-each select="$cit/keyword[generate-id() = generate-id(key('kw-by-vocab', string(keywordVocabulary))[1])]">
      <xsl:variable name="vocab" select="string(keywordVocabulary)"/>
      <keywordSet>
        <xsl:for-each select="key('kw-by-vocab', $vocab)"><keyword><xsl:value-of select="keywordValue"/></keyword></xsl:for-each>
        <keywordThesaurus>
          <xsl:choose>
            <xsl:when test="string($vocab) and string(keywordVocabularyURI)"><xsl:value-of select="concat($vocab, ': ', keywordVocabularyURI)"/></xsl:when>
            <xsl:when test="string($vocab)"><xsl:value-of select="$vocab"/></xsl:when>
            <xsl:otherwise>N/A</xsl:otherwise>
          </xsl:choose>
        </keywordThesaurus>
      </keywordSet>
    </xsl:for-each>
  </xsl:template>

  <!-- Licencia de Dataverse → intellectualRights + licensed; sin licencia (acceso interno o restringido): condiciones de uso
       y categoría de acceso. El IPT reescribe la licencia según la que se elija al publicar. -->
  <xsl:template name="rights">
    <xsl:choose>
      <xsl:when test="$dv/license">
        <intellectualRights>
          <para>
            <xsl:text>Esta obra está bajo una licencia </xsl:text>
            <ulink url="{$dv/license/uri}"><citetitle><xsl:value-of select="$dv/license/name"/></citetitle></ulink>
            <xsl:text>.</xsl:text>
          </para>
        </intellectualRights>
        <licensed>
          <licenseName><xsl:value-of select="$dv/license/name"/></licenseName>
          <url><xsl:value-of select="$dv/license/uri"/></url>
          <xsl:if test="string($dv/license/rightsIdentifier)"><identifier><xsl:value-of select="$dv/license/rightsIdentifier"/></identifier></xsl:if>
        </licensed>
      </xsl:when>
      <xsl:when test="string($dv/termsOfUse) or $inst/access/accessType">
        <intellectualRights>
          <xsl:if test="string($dv/termsOfUse)"><xsl:call-template name="paras"><xsl:with-param name="s" select="$dv/termsOfUse"/></xsl:call-template></xsl:if>
          <!-- PENDIENTE: texto de la categoría de acceso para el acceso interno o restringido -->
          <xsl:for-each select="$inst/access[string(accessType)]">
            <para>
              <xsl:value-of select="concat('Acceso: ', accessType)"/>
              <xsl:if test="string(restrictedUntil)"><xsl:value-of select="concat(' (hasta ', restrictedUntil, ')')"/></xsl:if>
              <xsl:if test="string(restrictionJustification)"><xsl:value-of select="concat('. ', restrictionJustification)"/></xsl:if>
            </para>
          </xsl:for-each>
        </intellectualRights>
      </xsl:when>
    </xsl:choose>
  </xsl:template>

  <!-- ===================================================================================== -->
  <xsl:template name="coverage">
    <xsl:if test="$geo/geographicBoundingBox or $bio/temporalCoverage or $bio/taxonomicClassification or $bio/taxonomicCoverageDescription">
      <coverage>
        <xsl:for-each select="$geo/geographicBoundingBox">
          <geographicCoverage>
            <geographicDescription>
              <xsl:choose>
                <xsl:when test="position() = 1 and string($geo/geographicCoverageDescription)"><xsl:call-template name="html2text"><xsl:with-param name="s" select="$geo/geographicCoverageDescription"/></xsl:call-template></xsl:when>
                <xsl:otherwise>N/A</xsl:otherwise>
              </xsl:choose>
            </geographicDescription>
            <boundingCoordinates>
              <westBoundingCoordinate><xsl:value-of select="westLongitude"/></westBoundingCoordinate>
              <eastBoundingCoordinate><xsl:value-of select="eastLongitude"/></eastBoundingCoordinate>
              <northBoundingCoordinate><xsl:value-of select="northLatitude"/></northBoundingCoordinate>
              <southBoundingCoordinate><xsl:value-of select="southLatitude"/></southBoundingCoordinate>
            </boundingCoordinates>
          </geographicCoverage>
        </xsl:for-each>
        <xsl:for-each select="$bio/temporalCoverage[temporalCoverageType != 'Formation period']">
          <temporalCoverage>
            <xsl:choose>
              <xsl:when test="temporalCoverageType = 'Date Range' or string(initialCalendarDate)">
                <rangeOfDates>
                  <beginDate><calendarDate><xsl:value-of select="initialCalendarDate"/></calendarDate></beginDate>
                  <endDate><calendarDate><xsl:value-of select="finalCalendarDate"/></calendarDate></endDate>
                </rangeOfDates>
              </xsl:when>
              <xsl:otherwise>
                <singleDateTime><calendarDate><xsl:value-of select="simpleCalendarDate"/></calendarDate></singleDateTime>
              </xsl:otherwise>
            </xsl:choose>
          </temporalCoverage>
        </xsl:for-each>
        <!-- Varias coberturas taxonómicas en el origen: Dataverse no guarda qué taxones van con qué descripción; se escribe una sola -->
        <xsl:if test="$bio/taxonomicClassification or $bio/taxonomicCoverageDescription">
          <taxonomicCoverage>
            <xsl:if test="$bio/taxonomicCoverageDescription">
              <generalTaxonomicCoverage>
                <xsl:for-each select="$bio/taxonomicCoverageDescription">
                  <xsl:if test="position() &gt; 1"><xsl:value-of select="$nl"/></xsl:if>
                  <xsl:call-template name="html2text"><xsl:with-param name="s" select="."/></xsl:call-template>
                </xsl:for-each>
              </generalTaxonomicCoverage>
            </xsl:if>
            <xsl:for-each select="$bio/taxonomicClassification">
              <taxonomicClassification>
                <xsl:if test="string(taxonRankName)"><taxonRankName><xsl:value-of select="taxonRankName"/></taxonRankName></xsl:if>
                <taxonRankValue><xsl:value-of select="taxonRankValue"/></taxonRankValue>
                <xsl:if test="string(commonName)"><commonName><xsl:value-of select="commonName"/></commonName></xsl:if>
              </taxonomicClassification>
            </xsl:for-each>
          </taxonomicCoverage>
        </xsl:if>
      </coverage>
    </xsl:if>
  </xsl:template>

  <!-- ===================================================================================== -->
  <xsl:template name="methods">
    <xsl:if test="$bio/emlMethodStep or $bio/emlMethod">
      <methods>
        <xsl:for-each select="$bio/emlMethodStep">
          <xsl:sort select="emlMethodStepNumber" data-type="number"/>
          <methodStep><description><xsl:call-template name="paras"><xsl:with-param name="s" select="emlMethodStepDescription"/></xsl:call-template></description></methodStep>
        </xsl:for-each>
        <xsl:for-each select="$bio/emlMethod[string(emlMethodStudyArea) or string(emlMethodSampling)][1]">
          <sampling>
            <studyExtent><description><xsl:call-template name="paras"><xsl:with-param name="s" select="emlMethodStudyArea"/></xsl:call-template></description></studyExtent>
            <samplingDescription><xsl:call-template name="paras"><xsl:with-param name="s" select="emlMethodSampling"/></xsl:call-template></samplingDescription>
          </sampling>
        </xsl:for-each>
        <xsl:for-each select="$bio/emlMethod[string(emlMethodQualityControl)][1]">
          <qualityControl><description><xsl:call-template name="paras"><xsl:with-param name="s" select="emlMethodQualityControl"/></xsl:call-template></description></qualityControl>
        </xsl:for-each>
      </methods>
    </xsl:if>
  </xsl:template>

  <!-- Proyecto: título, personal (contributor «Project Member», con el rol de su otra entrada), resumen, financiación,
       área de estudio, diseño -->
  <xsl:template name="project">
    <xsl:for-each select="$project">
      <project>
        <xsl:if test="string(projectID)"><xsl:attribute name="id"><xsl:value-of select="projectID"/></xsl:attribute></xsl:if>
        <title><xsl:value-of select="projectName"/></title>
        <xsl:for-each select="$cit/contributor[contributorType = 'Project Member' and string(contributorName)]">
          <xsl:variable name="name" select="string(contributorName)"/>
          <xsl:variable name="other" select="key('contrib-by-name', $name)[contributorType != 'Project Member'][1]"/>
          <personnel>
            <xsl:call-template name="person-name"><xsl:with-param name="name" select="$name"/></xsl:call-template>
            <role>
              <xsl:choose>
                <xsl:when test="$other"><xsl:call-template name="contributor-role"><xsl:with-param name="type" select="$other/contributorType"/></xsl:call-template></xsl:when>
                <xsl:when test="$cit/producer[producerName = $name]">author</xsl:when>
                <xsl:when test="$cit/distributor[distributorName = $name]">metadataProvider</xsl:when>
                <xsl:otherwise>pointOfContact</xsl:otherwise>
              </xsl:choose>
            </role>
          </personnel>
        </xsl:for-each>
        <xsl:if test="not($cit/contributor[contributorType = 'Project Member'])">
          <!-- EML exige al menos un personnel: el primer contacto -->
          <personnel>
            <xsl:call-template name="person-name"><xsl:with-param name="name" select="string($cit/datasetContact[1]/datasetContactName)"/></xsl:call-template>
            <role>pointOfContact</role>
          </personnel>
        </xsl:if>
        <xsl:if test="string(projectDescription)"><abstract><xsl:call-template name="paras"><xsl:with-param name="s" select="projectDescription"/></xsl:call-template></abstract></xsl:if>
        <!-- PENDIENTE: el award de EML 2.2.0 se puede rehacer leyendo las etiquetas fijas («Financiador: …; Número: …») -->
        <xsl:if test="string(projectFunding)"><funding><xsl:call-template name="paras"><xsl:with-param name="s" select="projectFunding"/></xsl:call-template></funding></xsl:if>
        <xsl:if test="string(projectStudyArea)">
          <studyAreaDescription>
            <descriptor name="generic" citableClassificationSystem="false">
              <descriptorValue><xsl:call-template name="html2text"><xsl:with-param name="s" select="projectStudyArea"/></xsl:call-template></descriptorValue>
            </descriptor>
          </studyAreaDescription>
        </xsl:if>
        <xsl:if test="string(projectDesignDescription)">
          <designDescription><description><xsl:call-template name="paras"><xsl:with-param name="s" select="projectDesignDescription"/></xsl:call-template></description></designDescription>
        </xsl:if>
      </project>
    </xsl:for-each>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- additionalMetadata/metadata/gbif -->
  <xsl:template name="gbif">
    <additionalMetadata>
      <metadata>
        <gbif>
          <dateStamp><xsl:value-of select="($dv/lastUpdateTime | $dv/releaseTime)[1]"/></dateStamp>
          <hierarchyLevel>dataset</hierarchyLevel>
          <!-- Cita: la que construye Dataverse (autores, año, título, editor, DOI) -->
          <citation identifier="{$doi-url}">
            <xsl:for-each select="$cit/author"><xsl:if test="position() &gt; 1">; </xsl:if><xsl:value-of select="authorName"/></xsl:for-each>
            <xsl:value-of select="concat(' (', substring($ds/publicationDate, 1, 4), '). ', $cit/title, '. ', $ds/publisher, '. ', $doi-url)"/>
          </citation>
          <xsl:if test="$ext/externalReference[externalReferenceType = 'This dataset references']">
            <bibliography>
              <xsl:for-each select="$ext/externalReference[externalReferenceType = 'This dataset references']">
                <citation>
                  <xsl:choose>
                    <xsl:when test="string(externalReferenceDOI)"><xsl:attribute name="identifier"><xsl:value-of select="concat('https://doi.org/', externalReferenceDOI)"/></xsl:attribute></xsl:when>
                    <xsl:when test="string(externalReferenceURL)"><xsl:attribute name="identifier"><xsl:value-of select="externalReferenceURL"/></xsl:attribute></xsl:when>
                    <xsl:when test="string(externalReferenceOtherId)"><xsl:attribute name="identifier"><xsl:value-of select="externalReferenceOtherId"/></xsl:attribute></xsl:when>
                  </xsl:choose>
                  <xsl:call-template name="html2text"><xsl:with-param name="s" select="citationText"/></xsl:call-template>
                </citation>
              </xsl:for-each>
            </bibliography>
          </xsl:if>
          <xsl:for-each select="$bio/collectionData">
            <collection>
              <xsl:if test="string(parentCollectionIdentifier)"><parentCollectionIdentifier><xsl:value-of select="parentCollectionIdentifier"/></parentCollectionIdentifier></xsl:if>
              <!-- Orden del perfil GBIF 1.3: parentCollectionIdentifier, collectionIdentifier, collectionName
                   (corregido el 02/12/2026 tras validar contra el XSD); collectionIdentifier no puede ir vacío. -->
              <xsl:choose>
                <xsl:when test="string(collectionIdentifier[1])"><collectionIdentifier><xsl:value-of select="collectionIdentifier[1]"/></collectionIdentifier></xsl:when>
                <xsl:when test="string(collectionCode[1])"><collectionIdentifier><xsl:value-of select="collectionCode[1]"/></collectionIdentifier></xsl:when>
              </xsl:choose>
              <collectionName><xsl:value-of select="collectionName"/></collectionName>
            </collection>
          </xsl:for-each>
          <xsl:for-each select="$bio/temporalCoverage[temporalCoverageType = 'Formation period' and string(formationPeriod)]">
            <formationPeriod><xsl:value-of select="formationPeriod"/></formationPeriod>
          </xsl:for-each>
          <xsl:for-each select="$bio/specimenPreservationMethod">
            <specimenPreservationMethod><xsl:call-template name="preservation-code"><xsl:with-param name="v" select="."/></xsl:call-template></specimenPreservationMethod>
          </xsl:for-each>
        </gbif>
      </metadata>
    </additionalMetadata>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Responsables -->

  <!-- «Apellidos, Nombres» (forma de la migración) → individualName; sin coma → organización -->
  <xsl:template name="party">
    <xsl:param name="name"/>
    <xsl:param name="org"/>
    <xsl:param name="email"/>
    <xsl:param name="url"/>
    <xsl:choose>
      <xsl:when test="contains($name, ',')">
        <xsl:call-template name="person-name"><xsl:with-param name="name" select="$name"/></xsl:call-template>
        <xsl:if test="string($org)"><organizationName><xsl:value-of select="$org"/></organizationName></xsl:if>
      </xsl:when>
      <xsl:otherwise><organizationName><xsl:value-of select="$name"/></organizationName></xsl:otherwise>
    </xsl:choose>
    <xsl:if test="string($email)"><electronicMailAddress><xsl:value-of select="$email"/></electronicMailAddress></xsl:if>
    <xsl:if test="string($url)"><onlineUrl><xsl:value-of select="$url"/></onlineUrl></xsl:if>
  </xsl:template>

  <xsl:template name="person-name">
    <xsl:param name="name"/>
    <individualName>
      <xsl:if test="contains($name, ',')"><givenName><xsl:value-of select="normalize-space(substring-after($name, ','))"/></givenName></xsl:if>
      <surName>
        <xsl:choose>
          <xsl:when test="contains($name, ',')"><xsl:value-of select="normalize-space(substring-before($name, ','))"/></xsl:when>
          <xsl:otherwise><xsl:value-of select="normalize-space($name)"/></xsl:otherwise>
        </xsl:choose>
      </surName>
    </individualName>
  </xsl:template>

  <!-- contributorType → rol de EML (inversa de personas_roles_dataverse.csv, 05/11/2026). Tipos compartidos: Data Curator
       (curator o processor) → curator; Related Person (user, publisher, programmer, distributor, sin rol) → user. -->
  <xsl:template name="contributor-role">
    <xsl:param name="type"/>
    <xsl:choose>
      <xsl:when test="$type = 'Data Collector'">contentProvider</xsl:when>
      <xsl:when test="$type = 'Data Manager'">custodianSteward</xsl:when>
      <xsl:when test="$type = 'Project Leader'">principalInvestigator</xsl:when>
      <xsl:when test="$type = 'Editor'">editor</xsl:when>
      <xsl:when test="$type = 'Related Person'">user</xsl:when>
      <xsl:when test="$type = 'Data Curator'">curator</xsl:when>
      <xsl:when test="$type = 'Researcher'">originator</xsl:when>
      <xsl:when test="$type = 'Supervisor'">reviewer</xsl:when>
      <xsl:when test="$type = 'Rights Holder'">owner</xsl:when>
      <!-- PENDIENTE: tipos que la migración de Ceiba no usa (datasets creados después en Dataverse) -->
      <xsl:when test="$type = 'Project Manager' or $type = 'Work Package Leader'">principalInvestigator</xsl:when>
      <xsl:when test="$type = 'Hosting Institution'">publisher</xsl:when>
      <xsl:otherwise>user</xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- Vocabularios -->

  <xsl:template name="language-code">
    <xsl:param name="lang"/>
    <xsl:choose>
      <xsl:when test="$lang = 'Spanish, Castilian' or $lang = 'es' or not(string($lang))">spa</xsl:when>
      <xsl:when test="$lang = 'English' or $lang = 'en'">eng</xsl:when>
      <xsl:when test="$lang = 'Portuguese' or $lang = 'pt'">por</xsl:when>
      <xsl:when test="$lang = 'French' or $lang = 'fr'">fra</xsl:when>
      <!-- PENDIENTE: otros idiomas (columna identifier del vocabulario language de citation.tsv) -->
      <xsl:otherwise><xsl:value-of select="$lang"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- specimenPreservationMethod: valor del vocabulario → código GBIF (columna identifier de biologicalMetadata.tsv) -->
  <xsl:template name="preservation-code">
    <xsl:param name="v"/>
    <xsl:choose>
      <xsl:when test="$v = 'No treatment'">noTreatment</xsl:when>
      <xsl:when test="$v = 'Alcohol'">alcohol</xsl:when>
      <xsl:when test="$v = 'Deep frozen'">deepFrozen</xsl:when>
      <xsl:when test="$v = 'Dried'">dried</xsl:when>
      <xsl:when test="$v = 'Dried and pressed'">driedAndPressed</xsl:when>
      <xsl:when test="$v = 'Formalin'">formalin</xsl:when>
      <xsl:when test="$v = 'Refrigerated'">refrigerated</xsl:when>
      <xsl:when test="$v = 'Freeze-dried'">freezeDried</xsl:when>
      <xsl:when test="$v = 'Glycerin'">glycerin</xsl:when>
      <xsl:when test="$v = 'Gum arabic'">gumArabic</xsl:when>
      <xsl:when test="$v = 'Microscopic preparation'">microscopicPreparation</xsl:when>
      <xsl:when test="$v = 'Mounted'">mounted</xsl:when>
      <xsl:when test="$v = 'Pinned'">pinned</xsl:when>
      <xsl:when test="$v = 'Other'">other</xsl:when>
      <xsl:otherwise><xsl:value-of select="$v"/></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- ===================================================================================== -->
  <!-- HTML de los campos textbox → elementos de texto de EML -->

  <!-- Un <para> por párrafo <p>…</p>; un texto sin <p> da un solo <para> -->
  <xsl:template name="paras">
    <xsl:param name="s"/>
    <xsl:choose>
      <xsl:when test="contains($s, '&lt;p&gt;')">
        <xsl:variable name="body" select="substring-before(substring-after($s, '&lt;p&gt;'), '&lt;/p&gt;')"/>
        <para><xsl:call-template name="inline"><xsl:with-param name="s" select="$body"/></xsl:call-template></para>
        <xsl:call-template name="paras"><xsl:with-param name="s" select="substring-after(substring-after($s, '&lt;p&gt;'), '&lt;/p&gt;')"/></xsl:call-template>
      </xsl:when>
      <xsl:when test="normalize-space($s)">
        <para><xsl:call-template name="inline"><xsl:with-param name="s" select="$s"/></xsl:call-template></para>
      </xsl:when>
    </xsl:choose>
  </xsl:template>

  <!-- Dentro de un párrafo: <em>/<i> → <emphasis>, <a href="…">t</a> → <ulink url="…"><citetitle>t</citetitle></ulink>,
       <br> → espacio, otras etiquetas se quitan; entidades resueltas -->
  <xsl:template name="inline">
    <xsl:param name="s"/>
    <xsl:choose>
      <xsl:when test="contains($s, '&lt;') and contains(substring-after($s, '&lt;'), '&gt;')">
        <xsl:call-template name="unescape"><xsl:with-param name="s" select="substring-before($s, '&lt;')"/></xsl:call-template>
        <xsl:variable name="rest" select="substring-after($s, '&lt;')"/>
        <xsl:variable name="tag" select="substring-before($rest, '&gt;')"/>
        <xsl:variable name="after" select="substring-after($rest, '&gt;')"/>
        <xsl:choose>
          <xsl:when test="($tag = 'em' or $tag = 'i') and contains($after, concat('&lt;/', $tag, '&gt;'))">
            <emphasis><xsl:call-template name="unescape"><xsl:with-param name="s" select="substring-before($after, concat('&lt;/', $tag, '&gt;'))"/></xsl:call-template></emphasis>
            <xsl:call-template name="inline"><xsl:with-param name="s" select="substring-after($after, concat('&lt;/', $tag, '&gt;'))"/></xsl:call-template>
          </xsl:when>
          <xsl:when test="starts-with($tag, 'a ') and contains($tag, 'href=&quot;') and contains($after, '&lt;/a&gt;')">
            <ulink>
              <xsl:attribute name="url"><xsl:call-template name="unescape"><xsl:with-param name="s" select="substring-before(substring-after($tag, 'href=&quot;'), '&quot;')"/></xsl:call-template></xsl:attribute>
              <citetitle><xsl:call-template name="strip"><xsl:with-param name="s" select="substring-before($after, '&lt;/a&gt;')"/></xsl:call-template></citetitle>
            </ulink>
            <xsl:call-template name="inline"><xsl:with-param name="s" select="substring-after($after, '&lt;/a&gt;')"/></xsl:call-template>
          </xsl:when>
          <xsl:otherwise>
            <xsl:if test="starts-with($tag, 'br')"><xsl:text> </xsl:text></xsl:if>
            <xsl:call-template name="inline"><xsl:with-param name="s" select="$after"/></xsl:call-template>
          </xsl:otherwise>
        </xsl:choose>
      </xsl:when>
      <xsl:otherwise><xsl:call-template name="unescape"><xsl:with-param name="s" select="$s"/></xsl:call-template></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <!-- Texto plano (sin etiquetas): para los elementos de EML que no admiten <para> -->
  <xsl:template name="html2text">
    <xsl:param name="s"/>
    <xsl:variable name="a"><xsl:call-template name="replace"><xsl:with-param name="s" select="$s"/><xsl:with-param name="from" select="'&lt;/p&gt;&lt;p&gt;'"/><xsl:with-param name="to" select="$nl"/></xsl:call-template></xsl:variable>
    <xsl:variable name="b"><xsl:call-template name="replace"><xsl:with-param name="s" select="$a"/><xsl:with-param name="from" select="'&lt;br&gt;'"/><xsl:with-param name="to" select="$nl"/></xsl:call-template></xsl:variable>
    <xsl:call-template name="strip"><xsl:with-param name="s" select="$b"/></xsl:call-template>
  </xsl:template>

  <xsl:template name="strip">
    <xsl:param name="s"/>
    <xsl:choose>
      <xsl:when test="contains($s, '&lt;') and contains(substring-after($s, '&lt;'), '&gt;')">
        <xsl:call-template name="unescape"><xsl:with-param name="s" select="substring-before($s, '&lt;')"/></xsl:call-template>
        <xsl:call-template name="strip"><xsl:with-param name="s" select="substring-after(substring-after($s, '&lt;'), '&gt;')"/></xsl:call-template>
      </xsl:when>
      <xsl:otherwise><xsl:call-template name="unescape"><xsl:with-param name="s" select="$s"/></xsl:call-template></xsl:otherwise>
    </xsl:choose>
  </xsl:template>

  <xsl:template name="unescape">
    <xsl:param name="s"/>
    <xsl:variable name="a"><xsl:call-template name="replace"><xsl:with-param name="s" select="$s"/><xsl:with-param name="from" select="'&amp;lt;'"/><xsl:with-param name="to" select="'&lt;'"/></xsl:call-template></xsl:variable>
    <xsl:variable name="b"><xsl:call-template name="replace"><xsl:with-param name="s" select="$a"/><xsl:with-param name="from" select="'&amp;gt;'"/><xsl:with-param name="to" select="'&gt;'"/></xsl:call-template></xsl:variable>
    <xsl:variable name="c"><xsl:call-template name="replace"><xsl:with-param name="s" select="$b"/><xsl:with-param name="from" select="'&amp;quot;'"/><xsl:with-param name="to" select="'&quot;'"/></xsl:call-template></xsl:variable>
    <xsl:call-template name="replace"><xsl:with-param name="s" select="$c"/><xsl:with-param name="from" select="'&amp;amp;'"/><xsl:with-param name="to" select="'&amp;'"/></xsl:call-template>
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
