"""Pruebas de curacion_dv.correccion con un registro inventado (sin datos reales). Ejecutar: python -m pytest pruebas"""

from curacion_dv.correccion import aplicar_casos


def defs():
    def d(nombre, tipo="text", multiple=False, vocab=None):
        return {"name": nombre, "field_type": tipo, "multiple": multiple, "vocabulary": vocab, "required": False}
    x = {n: d(n) for n in ("title", "authorName", "authorAffiliation", "keywordValue", "keywordVocabulary", "state",
                           "country", "otherGeographicCoverage")}
    x.update(author=d("author", "none", True), keyword=d("keyword", "none", True),
             geographicCoverage=d("geographicCoverage", "none", True), dsDescriptionValue=d("dsDescriptionValue", "textbox"),
             subject=d("subject", "text", True, {"Other"}))
    x["_bloques"] = {"citation", "geospatial"}
    return x


def registro():
    p = lambda n, v, m=False: {"typeName": n, "multiple": m, "typeClass": "primitive", "value": v}
    return {"citation": {"fields": [
        p("title", "Mapa de prueba"),
        {"typeName": "author", "multiple": True, "typeClass": "compound", "value": [
            {"authorName": p("authorName", "Apellido, Nombre"), "authorAffiliation": p("authorAffiliation", "Instituto X")},
            {"authorName": p("authorName", "Nombre Apellido")}]},
        {"typeName": "keyword", "multiple": True, "typeClass": "compound", "value": [
            {"keywordValue": p("keywordValue", "Map Files")}, {"keywordValue": p("keywordValue", "Páramo")}]}]},
        "geospatial": {"fields": [{"typeName": "geographicCoverage", "multiple": True, "typeClass": "compound",
                                   "value": [{"country": {"typeName": "country", "multiple": False,
                                                          "typeClass": "controlledVocabulary", "value": "Colombia"}}]}]}}


def test_cambio_borrado_y_alta():
    casos = [
        {"campo": "citation/author/authorName", "entrada": "2", "valor_actual": "Nombre Apellido", "valor_propuesto": "Apellido, Nombre"},
        {"campo": "citation/keyword/keywordValue", "entrada": "1", "valor_actual": "Map Files", "valor_propuesto": ""},
        {"campo": "geospatial/geographicCoverage/state", "entrada": "", "valor_actual": "", "valor_propuesto": "Meta"},
        {"campo": "citation/title", "entrada": "", "valor_actual": "Otro título", "valor_propuesto": "X"},
    ]
    nuevos, modificados, resultados = aplicar_casos(registro(), casos, defs())
    motivos = [m for _, m in resultados]
    autores = nuevos["citation"]["fields"][1]["value"]
    assert autores[1]["authorName"]["value"] == "Apellido, Nombre"
    assert [e["keywordValue"]["value"] for e in nuevos["citation"]["fields"][2]["value"]] == ["Páramo"]
    assert nuevos["geospatial"]["fields"][0]["value"][0]["state"]["value"] == "Meta"
    assert nuevos["citation"]["fields"][0]["value"] == "Mapa de prueba"  # el control falló: no se cambia
    assert sum(m is not None for m in motivos) == 1
    assert modificados == {"citation": {"author", "keyword"}, "geospatial": {"geographicCoverage"}}


def test_identificador_con_esquema():
    d = defs()
    d["authorIdentifier"] = {"name": "authorIdentifier", "field_type": "text", "multiple": False, "vocabulary": None,
                             "required": False}
    d["authorIdentifierScheme"] = {"name": "authorIdentifierScheme", "field_type": "text", "multiple": False,
                                   "vocabulary": {"ORCID", "ROR"}, "required": False}
    casos = [{"campo": "citation/author/authorIdentifier", "entrada": "1", "valor_actual": "",
              "valor_propuesto": "https://orcid.org/0000-0000-0000-0000"}]
    nuevos, _, resultados = aplicar_casos(registro(), casos, d)
    autor = nuevos["citation"]["fields"][1]["value"][0]
    assert resultados[0][1] is None
    assert autor["authorIdentifierScheme"]["value"] == "ORCID"
    assert autor["authorIdentifierScheme"]["typeClass"] == "controlledVocabulary"


def test_accion():
    import pytest
    from curacion_dv.correccion import aplicar, NoAplicable
    d = defs()
    borrar = {"campo": "citation/keyword/keywordValue", "entrada": "1", "valor_actual": "Map Files",
              "valor_propuesto": "", "accion": "Borrar"}
    revisar = dict(borrar, accion="Revisar")
    reemplazar_vacio = dict(borrar, accion="Reemplazar")
    reg = registro()
    aplicar(reg["citation"]["fields"] and reg, borrar, d)  # borra la palabra clave
    assert [e["keywordValue"]["value"] for e in reg["citation"]["fields"][2]["value"]] == ["Páramo"]
    for caso in (revisar, reemplazar_vacio):
        with pytest.raises(NoAplicable):
            aplicar(registro(), caso, d)


def test_entrada_nueva():
    from curacion_dv.correccion import aplicar_casos
    filas = [{"campo": "citation/keyword/keywordValue", "entrada": "+1", "valor_actual": "", "valor_propuesto": "Bosque",
              "accion": "Añadir"},
             {"campo": "citation/keyword/keywordVocabulary", "entrada": "+1", "valor_actual": "",
              "valor_propuesto": "Tema", "accion": "Añadir"},
             {"campo": "citation/keyword/keywordValue", "entrada": "+2", "valor_actual": "", "valor_propuesto": "Río",
              "accion": "Añadir"}]
    nuevos, _, resultados = aplicar_casos(registro(), filas, defs())
    assert all(m is None for _, m in resultados)
    entradas = nuevos["citation"]["fields"][2]["value"]
    assert len(entradas) == 4
    assert entradas[2]["keywordValue"]["value"] == "Bosque" and entradas[2]["keywordVocabulary"]["value"] == "Tema"
    assert entradas[3]["keywordValue"]["value"] == "Río" and "keywordVocabulary" not in entradas[3]
