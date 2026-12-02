"""Lectura y actualización del libro de curación de un catálogo (curacion_<catalogo>.xlsx).

El libro tiene una hoja por tipo de error, con la clave del tipo como nombre (por ejemplo `archivo-vacio`,
`gn-capas-vacias`). En cada una, la cabecera está en la fila 5 y cada fila es
un caso, identificado por `id_fila`. Este módulo solo lee esas hojas y escribe en ellas las columnas `estado`,
`comentario`, `fecha_aplicada` e `id_dataverse`, y (orden relaciones, en filas sin propuesta) `valor_propuesto`,
`accion` y `confianza`; no cambia nada más del libro.
"""

from datetime import date

from openpyxl import load_workbook

FILA_CABECERA = 5
HOJAS_FIJAS = {"LEEME", "Resumen", "Por conjunto de datos", "Cobertura", "listas"}


def _es_hoja_de_error(hoja):
    """Una hoja de error tiene «id_fila» como primera columna de la cabecera (fila 5)."""
    return hoja.title not in HOJAS_FIJAS and hoja.cell(FILA_CABECERA, 1).value == "id_fila"


def _texto(valor):
    if valor is None:
        return ""
    if isinstance(valor, str) and valor.startswith("'") and valor[1:2] in ("=", "+", "@"):
        return valor[1:]
    return str(valor).strip() if isinstance(valor, str) else str(valor)


class Libro:
    """Libro de curación abierto para leer los casos y actualizar sus estados."""

    def __init__(self, ruta):
        self.ruta = ruta
        self.libro = load_workbook(ruta)
        self.hojas = [h.title for h in self.libro.worksheets if _es_hoja_de_error(h)]

    def _columnas(self, hoja):
        return {str(c.value).strip(): c.column for c in hoja[FILA_CABECERA] if c.value}

    def casos(self, estados=None, errores=None):
        """Casos de las hojas de error, como diccionarios (con `_hoja` y `_fila` para escribir después)."""
        for nombre in self.hojas:
            if errores and nombre not in errores:
                continue
            hoja = self.libro[nombre]
            columnas = self._columnas(hoja)
            for fila in range(FILA_CABECERA + 1, hoja.max_row + 1):
                caso = {c: _texto(hoja.cell(fila, n).value) for c, n in columnas.items()}
                if not caso.get("id_fila"):
                    continue
                if estados and caso.get("estado") not in estados:
                    continue
                caso["_hoja"], caso["_fila"] = nombre, fila
                yield caso

    def escribir(self, caso, **valores):
        """Escribe columnas de un caso (estado, comentario, fecha_aplicada, id_dataverse; valor_propuesto, accion
        y confianza en la orden relaciones)."""
        hoja = self.libro[caso["_hoja"]]
        columnas = self._columnas(hoja)
        for columna, valor in valores.items():
            if columna in columnas:
                hoja.cell(caso["_fila"], columnas[columna], valor)

    def anotar(self, caso, texto):
        """Añade una nota fechada al comentario del caso, sin borrar lo que ya escribió el equipo."""
        previo = caso.get("comentario", "")
        nota = f"[{date.today().strftime('%d/%m/%Y')}] {texto}"
        self.escribir(caso, comentario=f"{previo}\n{nota}".strip())

    def poner_identificadores(self, tabla):
        """Llena id_dataverse en todas las hojas (casos y «Por conjunto de datos») con la tabla
        identificador de origen → identificador persistente. Devuelve el número de celdas llenadas."""
        n = 0
        for nombre in self.hojas + ["Por conjunto de datos"]:
            if nombre not in self.libro.sheetnames:
                continue
            hoja = self.libro[nombre]
            fila_cab = FILA_CABECERA if nombre in self.hojas else 1
            columnas = {str(c.value).strip(): c.column for c in hoja[fila_cab] if c.value}
            if "identificador" not in columnas or "id_dataverse" not in columnas:
                continue
            for fila in range(fila_cab + 1, hoja.max_row + 1):
                origen = _texto(hoja.cell(fila, columnas["identificador"]).value)
                if origen in tabla and not _texto(hoja.cell(fila, columnas["id_dataverse"]).value):
                    hoja.cell(fila, columnas["id_dataverse"], tabla[origen])
                    n += 1
        return n

    def identificadores_conocidos(self):
        """{identificador de origen: id_dataverse} de todas las hojas que tienen las dos columnas."""
        tabla = {}
        for nombre in self.hojas + ["Por conjunto de datos"]:
            if nombre not in self.libro.sheetnames:
                continue
            hoja = self.libro[nombre]
            fila_cab = FILA_CABECERA if nombre in self.hojas else 1
            columnas = {str(c.value).strip(): c.column for c in hoja[fila_cab] if c.value}
            if "identificador" not in columnas or "id_dataverse" not in columnas:
                continue
            for fila in range(fila_cab + 1, hoja.max_row + 1):
                origen = _texto(hoja.cell(fila, columnas["identificador"]).value)
                pid = _texto(hoja.cell(fila, columnas["id_dataverse"]).value)
                if origen and pid:
                    tabla[origen] = pid
        return tabla

    def guardar(self, ruta=None):
        self.libro.save(ruta or self.ruta)
