"""Aplicación de los casos aceptados a los metadatos de un conjunto de datos, en el formato JSON nativo de
Dataverse (metadataBlocks → fields → {typeName, multiple, typeClass, value}).

Las funciones trabajan sobre una copia de los metadatos en memoria; no llaman a Dataverse. Cada caso dice:
- campo: `bloque/campo` (campo simple), `bloque/compuesto/subcampo` (subcampo de un compuesto) o
  `bloque/compuesto` (una entrada entera de un compuesto, para borrarla);
- entrada: posición de la entrada (1, 2…; «2.1» = primer valor de un subcampo repetible de la entrada 2); vacía si
  el campo tiene un solo valor o si se añade un valor nuevo; «+1», «+2»… = entrada nueva de un compuesto: las filas
  del mismo conjunto de datos con la misma marca llenan la misma entrada nueva (p. ej. tipo de objeto y número);
- valor_actual: el valor que tenía el campo después de la migración. Es el control: si el campo ya no tiene ese
  valor, el caso no se aplica;
- accion: Reemplazar, Añadir, Borrar, Revisar o Mantener. Solo Reemplazar y Añadir (con un valor propuesto) y Borrar
  cambian algo; Revisar y Mantener no se aplican. Sin columna accion (libros antiguos): un valor propuesto vacío es
  borrar;
- valor_propuesto: el valor nuevo (con Reemplazar o Añadir).
"""

import copy
import html
import re


class NoAplicable(Exception):
    """El caso no se puede aplicar (control fallido, campo no encontrado, campo que no se edita por esta vía)."""


def plano(valor):
    """Texto sin HTML ni espacios sobrantes, para comparar con valor_actual."""
    t = re.sub(r"<br\s*/?>", "\n", str(valor or ""), flags=re.I)
    t = re.sub(r"</?p>", "\n", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    return " ".join(html.unescape(t).split())


def a_html(texto):
    """Texto plano → HTML de un campo textbox (párrafos en <p>, otros saltos en <br>), como en la migración."""
    if re.search(r"</?(p|br)\b", texto or "", re.I):
        return texto
    parrafos = [p for p in re.split(r"\n\s*\n", texto or "") if p.strip()]
    return "".join("<p>" + "<br>".join(html.escape(x.strip(), quote=False) for x in p.splitlines()) + "</p>"
                   for p in parrafos)


def _posicion(entrada):
    if not str(entrada).strip() or str(entrada).strip().startswith("+"):
        return None, None
    partes = str(entrada).split(".")
    return int(partes[0]), (int(partes[1]) if len(partes) > 1 else None)


def _campo(bloques, bloque, nombre):
    for f in bloques.get(bloque, {}).get("fields", []):
        if f["typeName"] == nombre:
            return f
    return None


def _nuevo_campo(nombre, definiciones, valor):
    d = definiciones.get(nombre)
    if d is None:
        raise NoAplicable(f"campo {nombre} desconocido en las definiciones de los bloques")
    tipo = "compound" if d["field_type"] == "none" else ("controlledVocabulary" if d["vocabulary"] else "primitive")
    return {"typeName": nombre, "multiple": d["multiple"], "typeClass": tipo,
            "value": [valor] if d["multiple"] else valor}


def _preparar(valor, nombre, definiciones):
    d = definiciones.get(nombre) or {}
    if d.get("field_type") == "textbox":
        return a_html(valor)
    return valor


# subcampos de identificador cuyo esquema se llena al añadirlos, si falta (vocabulario de Dataverse)
ESQUEMAS = {"authorIdentifier": "authorIdentifierScheme"}
FORMAS_ESQUEMA = [("ORCID", r"^(https?://orcid\.org/)?\d{4}-\d{4}-\d{4}-\d{3}[\dX]$"),
                  ("ROR", r"^(https?://ror\.org/)?0[a-z0-9]{6}\d{2}$"),
                  ("ISNI", r"^(https?://isni\.org/isni/)?\d{15}[\dX]$")]


def _con_esquema(entrada, hijo, valor, definiciones):
    """Al añadir un identificador de autor, pone su esquema (ORCID, ROR, ISNI) si la entrada no lo tiene."""
    esquema = ESQUEMAS.get(hijo)
    if not esquema or esquema in entrada:
        return
    texto = str(valor.get("value", "")).strip()
    for nombre, forma in FORMAS_ESQUEMA:
        if re.match(forma, texto, re.I):
            entrada[esquema] = _nuevo_campo(esquema, definiciones, nombre)
            return


def _control(actual, esperado):
    if plano(actual) != plano(esperado):
        raise NoAplicable(f"el valor actual ya no es el de la fila (control): «{plano(actual)[:80]}»")


ACCIONES = {"reemplazar", "anadir", "añadir", "borrar", "revisar", "mantener"}


def _segun_accion(caso):
    """El caso con el valor propuesto que corresponde a su acción, o NoAplicable."""
    accion = str(caso.get("accion") or "").strip().lower()
    if not accion:
        return caso  # libro sin columna accion
    if accion not in ACCIONES:
        raise NoAplicable(f"acción desconocida: «{caso.get('accion')}»")
    if accion in ("revisar", "mantener"):
        raise NoAplicable(f"acción «{caso.get('accion')}»: no cambia nada")
    caso = dict(caso)
    if accion == "borrar":
        caso["valor_propuesto"] = ""
    elif not str(caso.get("valor_propuesto") or "").strip():
        raise NoAplicable(f"acción «{caso.get('accion')}» sin valor propuesto")
    return caso


def aplicar(metadatos, caso, definiciones, nuevas=None):
    """Aplica un caso a `metadatos` (metadataBlocks, se modifica en el sitio). Devuelve el nombre del campo de
    primer nivel modificado (para enviar solo ese campo a Dataverse). `nuevas`: entradas nuevas ya creadas en esta
    tanda ({(bloque, compuesto, marca): entrada}), para las filas con entrada «+1», «+2»…"""
    caso = _segun_accion(caso)
    partes = caso["campo"].split("/")
    if len(partes) < 2 or partes[0] not in metadatos:
        if len(partes) >= 2 and partes[0] in definiciones.get("_bloques", ()):
            metadatos.setdefault(partes[0], {"fields": []})
        else:
            raise NoAplicable(f"«{caso['campo']}» no es un campo de los bloques: se corrige a mano")
    bloque = partes[0]
    actual = caso.get("valor_actual", "")
    propuesto = caso.get("valor_propuesto", "")
    n, m = _posicion(caso.get("entrada", ""))
    fields = metadatos[bloque]["fields"]

    if len(partes) == 2:  # campo de primer nivel: simple, o entrada entera de un compuesto
        nombre = partes[1]
        campo = _campo(metadatos, bloque, nombre)
        d = definiciones.get(nombre) or {}
        if d.get("field_type") == "none":  # entrada entera de un compuesto: solo se borra
            if propuesto:
                raise NoAplicable("una entrada entera de un compuesto solo se puede borrar")
            if campo is None or n is None:
                raise NoAplicable("entrada no encontrada")
            lista = campo["value"] if campo["multiple"] else [campo["value"]]
            if n > len(lista):
                raise NoAplicable("entrada no encontrada")
            del lista[n - 1]
            if campo["multiple"]:
                campo["value"] = lista
            elif not lista:
                fields.remove(campo)
            return nombre
        if campo is None:
            if actual:
                raise NoAplicable("el campo ya no tiene valor (control)")
            if propuesto:
                fields.append(_nuevo_campo(nombre, definiciones, _preparar(propuesto, nombre, definiciones)))
            return nombre
        if campo["multiple"]:
            if n is None:
                if actual:
                    raise NoAplicable("falta la entrada del valor")
                campo["value"].append(_preparar(propuesto, nombre, definiciones))
                return nombre
            if n > len(campo["value"]):
                raise NoAplicable("entrada no encontrada")
            _control(campo["value"][n - 1], actual)
            if propuesto:
                campo["value"][n - 1] = _preparar(propuesto, nombre, definiciones)
            else:
                del campo["value"][n - 1]
            return nombre
        _control(campo["value"], actual)
        if propuesto:
            campo["value"] = _preparar(propuesto, nombre, definiciones)
        else:
            fields.remove(campo)
        return nombre

    padre, hijo = partes[1], partes[2]
    campo = _campo(metadatos, bloque, padre)
    valor_hijo = None
    if propuesto:
        valor_hijo = _nuevo_campo(hijo, definiciones, _preparar(propuesto, hijo, definiciones))
    marca = str(caso.get("entrada", "")).strip()
    if marca.startswith("+"):  # entrada nueva, compartida por las filas con la misma marca
        if actual or not propuesto:
            raise NoAplicable("una entrada nueva solo recibe valores nuevos")
        nuevas = {} if nuevas is None else nuevas
        clave = (bloque, padre, marca)
        if clave in nuevas:
            if hijo in nuevas[clave]:
                raise NoAplicable("la entrada nueva ya tiene ese subcampo")
            nuevas[clave][hijo] = valor_hijo
            _con_esquema(nuevas[clave], hijo, valor_hijo, definiciones)
            return padre
        nueva = {hijo: valor_hijo}
        _con_esquema(nueva, hijo, valor_hijo, definiciones)
        if campo is None:
            fields.append(_nuevo_campo(padre, definiciones, nueva))
            nueva = fields[-1]["value"][0] if fields[-1]["multiple"] else fields[-1]["value"]
        elif campo["multiple"]:
            campo["value"].append(nueva)
        else:
            raise NoAplicable("el compuesto no admite otra entrada")
        nuevas[clave] = nueva
        return padre
    if campo is None:
        if actual or not propuesto:
            raise NoAplicable("el compuesto ya no existe (control)")
        fields.append(_nuevo_campo(padre, definiciones, {hijo: valor_hijo}))
        return padre
    entradas = campo["value"] if campo["multiple"] else [campo["value"]]
    if n is None and actual and not campo["multiple"]:
        n = 1  # compuesto de una sola entrada
    if n is None:  # valor nuevo: en la única entrada si no tiene el subcampo, si no en una entrada nueva
        if actual:
            raise NoAplicable("falta la entrada del valor")
        if len(entradas) == 1 and hijo not in entradas[0]:
            entradas[0][hijo] = valor_hijo
            _con_esquema(entradas[0], hijo, valor_hijo, definiciones)
        elif campo["multiple"]:
            entradas.append({hijo: valor_hijo})
        else:
            raise NoAplicable("el compuesto no admite otra entrada y ya tiene ese subcampo")
        return padre
    if n > len(entradas):
        raise NoAplicable("entrada no encontrada")
    entrada = entradas[n - 1]
    if hijo not in entrada:
        if actual:
            raise NoAplicable("el subcampo ya no tiene valor (control)")
        if propuesto:
            entrada[hijo] = valor_hijo
            _con_esquema(entrada, hijo, valor_hijo, definiciones)
        return padre
    sub = entrada[hijo]
    if sub.get("multiple"):
        i = (m or 1) - 1
        if i >= len(sub["value"]):
            raise NoAplicable("valor no encontrado")
        _control(sub["value"][i], actual)
        if propuesto:
            sub["value"][i] = _preparar(propuesto, hijo, definiciones)
        else:
            del sub["value"][i]
            if not sub["value"]:
                del entrada[hijo]
    else:
        _control(sub["value"], actual)
        if propuesto:
            sub["value"] = _preparar(propuesto, hijo, definiciones)
        else:
            del entrada[hijo]
    if not entrada:
        entradas.remove(entrada)
        if not campo["multiple"] or not entradas:
            fields.remove(campo)
    return padre


def orden(caso):
    """Orden de aplicación dentro de un conjunto de datos: primero los cambios de valor, después los valores
    nuevos y al final los borrados, de la última entrada a la primera (así las posiciones no se mueven)."""
    n, m = _posicion(caso.get("entrada", ""))
    if caso.get("valor_propuesto"):
        return (0 if caso.get("valor_actual") else 1, 0, 0)
    return (2, -(n or 0), -(m or 0))


def aplicar_casos(metadatos, casos, definiciones):
    """Aplica una lista de casos de un mismo conjunto de datos a una copia de los metadatos.

    Devuelve (metadatos nuevos, campos modificados {bloque: {campo}}, resultados [(caso, None | motivo)]).
    Un caso que no se puede aplicar no detiene los demás.
    """
    nuevos = copy.deepcopy(metadatos)
    modificados, resultados, nuevas = {}, [], {}
    for caso in sorted(casos, key=orden):
        try:
            nombre = aplicar(nuevos, caso, definiciones, nuevas)
            modificados.setdefault(caso["campo"].split("/")[0], set()).add(nombre)
            resultados.append((caso, None))
        except NoAplicable as e:
            resultados.append((caso, str(e)))
    return nuevos, modificados, resultados
