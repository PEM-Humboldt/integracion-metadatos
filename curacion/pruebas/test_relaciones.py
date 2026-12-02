"""Pruebas de la orden relaciones con un libro inventado (sin datos reales). Ejecutar: python -m pytest pruebas"""

from openpyxl import Workbook

from curacion_dv.__main__ import main
from curacion_dv.libro import Libro
from curacion_dv.relaciones import buscador, proponer, url_pid

A = "11111111-2222-3333-4444-555555555555"
B = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
C = "99999999-8888-7777-6666-555555555555"
URL = "https://origen.example.org/catalogo#/metadata/"
CAB = ["id_fila", "identificador", "titulo", "url_fuente", "id_dataverse", "borrador", "campo", "etiqueta_campo",
       "entrada", "valor_actual", "accion", "valor_propuesto", "confianza", "explicacion", "fuente", "estado",
       "comentario", "fecha_aplicada"]


def libro_inventado(ruta):
    lb = Workbook()
    lb.active.title = "LEEME"
    h = lb.create_sheet("relacion-fuente")
    for i, c in enumerate(CAB, 1):
        h.cell(5, i, c)
    filas = [
        ["relacion-fuente-0001", A, "Mapa A", "", "doi:10.5072/FK2/AAA", "No", "externalReferences/externalReference/"
         "externalReferenceURL", "", "1", URL + B, "Revisar", "", "Sin sugerencia", "", "", "Revisar", "", ""],
        ["relacion-fuente-0002", A, "Mapa A", "", "doi:10.5072/FK2/AAA", "No", "externalReferences/externalReference/"
         "externalReferenceURL", "", "2", f"https://origen.example.org/api/records/{C}/attachments/x.7z", "Revisar",
         "", "Sin sugerencia", "", "", "Revisar", "", ""],
        ["relacion-fuente-0003", B, "Mapa B", "", "", "No", "externalReferences/externalReference/externalReferenceURL",
         "", "1", "https://otro.example.org/sin-identificador", "Revisar", "", "Sin sugerencia", "", "", "Revisar", "", ""],
    ]
    for f, fila in enumerate(filas, 6):
        for i, v in enumerate(fila, 1):
            h.cell(f, i, v)
    p = lb.create_sheet("Por conjunto de datos")
    for i, c in enumerate(["identificador", "titulo", "id_dataverse"], 1):
        p.cell(1, i, c)
    for f, fila in enumerate([[A, "Mapa A", "doi:10.5072/FK2/AAA"], [B, "Mapa B", "doi:10.5072/FK2/BBB"],
                              [C, "Mapa C", ""]], 2):
        for i, v in enumerate(fila, 1):
            p.cell(f, i, v)
    lb.save(ruta)


def test_url_pid():
    assert url_pid("doi:10.5072/FK2/AAA") == "https://doi.org/10.5072/FK2/AAA"
    assert url_pid("hdl:1902.1/123") == "https://hdl.handle.net/1902.1/123"


def test_proponer_desde_el_libro(tmp_path):
    ruta = tmp_path / "libro.xlsx"
    libro_inventado(ruta)
    libro = Libro(ruta)
    res = proponer(list(libro.casos(errores={"relacion-fuente"})), libro.identificadores_conocidos())
    por_fila = {c["id_fila"]: (v, m) for c, v, m in res}
    v, _ = por_fila["relacion-fuente-0001"]
    assert v == {"valor_propuesto": "https://doi.org/10.5072/FK2/BBB", "accion": "Reemplazar", "confianza": "Alta",
                 "estado": "Propuesta"}
    assert por_fila["relacion-fuente-0002"][0] is None and "sin DOI" in por_fila["relacion-fuente-0002"][1]
    assert por_fila["relacion-fuente-0003"][0] is None


def test_buscar_en_dataverse():
    class DvFalso:
        def buscar(self, texto):
            return ["doi:10.5072/FK2/CCC", "doi:10.5072/FK2/OTRO"]

        def version(self, pid):
            return {"metadataBlocks": {"x": C if pid.endswith("CCC") else "nada"}}

    casos = [{"id_fila": "r1", "valor_actual": f"https://origen.example.org/api/records/{C}/attachments/x.7z",
              "estado": "Revisar", "valor_propuesto": ""}]
    (_, v, nota), = proponer(casos, {}, buscador(DvFalso()))
    assert v["valor_propuesto"] == "https://doi.org/10.5072/FK2/CCC" and v["confianza"] == "Media"
    assert "archivo" in nota


def test_orden_escribe_y_no_repite(tmp_path):
    ruta = tmp_path / "libro.xlsx"
    libro_inventado(ruta)
    main(["relaciones", str(ruta), "--env", str(tmp_path / "no.env")])
    caso = next(c for c in Libro(ruta).casos() if c["id_fila"] == "relacion-fuente-0001")
    assert caso["valor_propuesto"] == "https://doi.org/10.5072/FK2/BBB" and caso["estado"] == "Propuesta"
    assert "orden relaciones" in caso["comentario"]
    main(["relaciones", str(ruta), "--env", str(tmp_path / "no.env")])  # la fila ya tiene propuesta: no se toca
    caso = next(c for c in Libro(ruta).casos() if c["id_fila"] == "relacion-fuente-0001")
    assert caso["comentario"].count("orden relaciones") == 1
