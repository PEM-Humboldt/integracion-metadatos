"""Genera ejemplos/<n>_<tipo>/dataverse_json_simulado.json y copia el XML original de GeoNetwork (29/11/2026).

A partir de testGeonetwork/data/dataverse_fields/<uuid>.json (campos de Dataverse de la migración de GeoNetwork,
proyecto de trabajo que no está en este repositorio) y de las propiedades de los campos en los TSV de los bloques
de este repositorio (dataverse_implementation/metadatablocks/): se rehace la forma nativa de dataverse_json
(typeName, multiple, typeClass, value) con un DOI de prueba 10.5072/FK2/EJEMPLOn.

Los archivos generados contienen los datos personales reales de los registros: hay que pasar después
anonimizar_ejemplos.py y regenerar_ejemplos.sh, antes de cualquier commit.

Uso: python3 -I generar_ejemplos.py carpeta_ejemplos ruta/a/testGeonetwork
"""
import json, csv, os, shutil, sys
E=sys.argv[1]; TG=sys.argv[2]
TSV=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','metadatablocks')
props={}
for b in ['citation','geospatial','geographic','externalReferences','institutional']:
    sec=None
    for line in open(f'{TSV}/{b}.tsv',encoding='utf-8'):
        c=line.rstrip('\n').split('\t')
        if c[0].startswith('#'): sec=c[0]; hdr=c; continue
        if sec=='#datasetField' and len(c)>1 and c[1]:
            d=dict(zip(hdr,c)); props[d['name']]=d
def tc(n):
    p=props[n]
    if p['fieldType']=='none': return 'compound'
    return 'controlledVocabulary' if p['allowControlledVocabulary'].upper()=='TRUE' else 'primitive'
def mult(n): return props[n]['allowmultiples'].upper()=='TRUE'
def native(n,v):
    if tc(n)=='compound':
        conv=lambda d:{k:native(k,x) for k,x in d.items()}
        val=[conv(x) for x in v] if isinstance(v,list) else conv(v)
    else: val=v
    return {'typeName':n,'multiple':mult(n),'typeClass':tc(n),'value':val}
ex={'19a4813a-b091-4f2f-9362-0331ffdfdfdc':'vectorial','0d09d4c5-b685-4a65-8e6d-847655cb41f9':'raster_con_periodo','0be58ffb-092f-4d5d-8842-d7066a1c1411':'proyecto_y_periodo','008150a7-4ee9-488a-9ac0-354d678b4b8e':'servicio_migrado_como_dataset'}
for i,(u,kind) in enumerate(ex.items(),1):
    pay=json.load(open(f'{TG}/data/dataverse_fields/{u}.json',encoding='utf-8'))
    ident=f'FK2/EJEMPLO{i}'
    ds={'id':1000+i,'identifier':ident,'persistentUrl':f'https://doi.org/10.5072/{ident}','protocol':'doi','authority':'10.5072','separator':'/',
        'publisher':'Catálogo de Datos de la I2D','publicationDate':'2027-01-15','storageIdentifier':f'file://10.5072/{ident}','metadataLanguage':'es',
        'datasetVersion':{'id':2000+i,'datasetId':1000+i,'datasetPersistentId':f'doi:10.5072/{ident}','versionNumber':1,'versionMinorNumber':0,
          'versionState':'RELEASED','lastUpdateTime':'2027-01-15T10:00:00Z','releaseTime':'2027-01-15T10:00:00Z','createTime':'2027-01-10T09:00:00Z',
          'license':{'name':'CC BY NC 4.0 - Libre a nivel interno y externo','uri':'https://creativecommons.org/licenses/by-nc/4.0/'},
          'metadataBlocks':{b:{'displayName':b,'name':b,'fields':[native(k,v) for k,v in flds.items()]} for b,flds in pay.items()},
          'files':[]}}
    d=f'{E}/{i}_{kind}'; os.makedirs(d,exist_ok=True)
    json.dump(ds,open(f'{d}/dataverse_json_simulado.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    shutil.copy(f'{TG}/data/xml/{u}.xml', f'{d}/original_geonetwork_{u}.xml')
    print(d)
