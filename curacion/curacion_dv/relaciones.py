"""Propuestas para las relaciones entre conjuntos de datos migrados (hoja `relacion-fuente`).

Una referencia «Related dataset» apunta todavía a otro registro de la plataforma de origen (URL de GeoNetwork con
el UUID del registro). Ese registro también se migró: la referencia debe llevar el DOI del conjunto de datos nuevo.
Los DOI solo se conocen después de la carga real, así que el libro no trae propuesta. Este módulo la escribe:

1. busca el identificador de origen (el UUID) en la URL de `valor_actual`;
2. busca su DOI en el propio libro (columna `id_dataverse`, que llena la orden `identificadores`);
3. si no está y se pide, lo busca en Dataverse (búsqueda del UUID y comprobación en los metadatos);
4. escribe la propuesta: `valor_propuesto` = URL del DOI, `accion` = Reemplazar, `confianza`, `estado` = Propuesta,
   y una nota en `comentario`. El equipo la revisa y la acepta como cualquier otra fila.

Solo llena filas sin propuesta y no aplicadas: no cambia nada que el equipo haya escrito.
"""

import re

UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


def url_pid(pid):
    """«doi:10.x/y» → «https://doi.org/10.x/y»; «hdl:…» → handle.net; una URL se deja igual."""
    pid = pid.strip()
    if pid.lower().startswith("doi:"):
        return "https://doi.org/" + pid[4:]
    if pid.lower().startswith("hdl:"):
        return "https://hdl.handle.net/" + pid[4:]
    return pid


def proponer(casos, conocidos, buscar=None, patron=UUID):
    """Calcula las propuestas. casos: filas de la hoja (diccionarios del libro); conocidos: {identificador de
    origen: id_dataverse}; buscar: función opcional identificador → id_dataverse o None (Dataverse).
    Devuelve [(caso, valores a escribir o None, motivo)]."""
    expresion = re.compile(patron)
    salida = []
    for c in casos:
        if c.get("estado") == "Aplicada" or c.get("valor_propuesto"):
            continue
        m = expresion.search(c.get("valor_actual", ""))
        if not m:
            salida.append((c, None, "la URL no tiene un identificador de origen reconocible"))
            continue
        origen = m.group(0)
        pid, de_donde = conocidos.get(origen) or conocidos.get(origen.lower()), "libro (id_dataverse)"
        if not pid and buscar:
            pid, de_donde = buscar(origen), "búsqueda en Dataverse"
        if not pid:
            salida.append((c, None, f"sin DOI para {origen} (correr antes la orden identificadores, o --buscar)"))
            continue
        archivo = "/attachments/" in c.get("valor_actual", "")
        nota = f"Propuesta de la orden relaciones: DOI del conjunto de datos migrado desde {origen} ({de_donde})."
        if archivo:
            nota += " La URL apuntaba a un archivo de ese registro: comprobar que el archivo está en el conjunto de datos."
        salida.append((c, {"valor_propuesto": url_pid(pid), "accion": "Reemplazar",
                           "confianza": "Media" if archivo else "Alta", "estado": "Propuesta"}, nota))
    return salida


def buscador(dv):
    """Función de búsqueda en Dataverse: el conjunto de datos cuyo metadato contiene el identificador de origen
    (la búsqueda da candidatos; se comprueba leyendo la versión). Ninguno o varios: None."""
    def buscar(origen):
        encontrados = []
        for pid in dv.buscar(f'"{origen}"'):
            try:
                if origen.lower() in str(dv.version(pid).get("metadataBlocks", {})).lower():
                    encontrados.append(pid)
            except RuntimeError:
                continue
        return encontrados[0] if len(encontrados) == 1 else None
    return buscar
