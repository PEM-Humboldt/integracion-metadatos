#!/usr/bin/env python3
"""Reemplaza los datos personales de los ejemplos por valores ficticios (02/12/2026).

Los ejemplos (``../ejemplos/<n>_<tipo>/``) vienen de recursos públicos del IPT Ceiba, pero el repositorio es
público: los nombres, correos e identificadores ORCID de las personas no se publican aquí. El script trabaja sobre
las **entradas** de cada ejemplo:

- ``original/eml-<v>.xml`` y ``original/dwca-<v>.zip`` (su ``eml.xml`` y sus archivos de datos; el ``.zip`` se
  rehace con los mismos miembros, en el mismo orden, con la misma fecha y compresión);
- ``dataverse/dataverse_json_simulado.json`` (también se recalculan ``originalFileSize`` y ``md5`` de los archivos
  que cambian);
- ``dataverse/archivos/*.tsv``.

Las salidas (``salida/``) se regeneran después con ``regenerar_ejemplos.sh``, nunca se editan a mano.

- **Personas**: se toman de ``individualName`` (``givenName`` + ``surName``) del EML, de los campos de nombre de
  personas del JSON (``authorName``, ``datasetContactName``, ``producerName``, ``contributorName``,
  ``distributorName``, ``contractorName``) y de las columnas ``recordedBy`` / ``identifiedBy`` (y afines) de los
  archivos de datos, separando las listas («A | B», «A; B»). Las variantes de una misma persona («Nombre Apellido»,
  «Apellido, Nombre», «Apellido Inicial», apellidos con guion, errores de tipeo con dos palabras en común) se
  agrupan y reciben **el mismo nombre ficticio** en todos los archivos, en la misma forma que la variante
  («Pérez, Pepito», «Pepito Pérez», «Pérez P»). En el EML, ``givenName`` y ``surName`` se reemplazan por separado.
  Se excluyen las organizaciones y los cargos.
- **Correos**: cada dirección distinta pasa a ``exampleN@providor.example`` (``.example`` es un dominio reservado
  que no puede existir), salvo las de ``CONSERVAR`` (buzón institucional genérico, que no es de una persona).
- **ORCID**: cualquier ORCID pasa a ``0000-0002-1825-0097``, el iD ficticio que documenta ORCID.
- **Se conservan**: organizaciones, direcciones y teléfonos de las organizaciones, cargos, nombres de taxones y sus
  autores (``scientificNameAuthorship``), autores de las publicaciones citadas en la bibliografía, títulos y demás
  contenido.

Lo que el script no puede reconocer (una persona citada solo en un texto libre) se busca después con
``--lista-real``: la lista de los valores reales, que se guarda **fuera del repositorio** y sirve para comprobar
que no queda ninguno. El script no vuelve a tocar un valor ficticio: se puede ejecutar dos veces sin cambiar nada.

Uso: python3 anonimizar_ejemplos.py carpeta_ejemplos [--lista-real /fuera/del/repo/valores_reales.txt]
"""
import argparse
import csv
import glob
import hashlib
import io
import json
import os
import re
import unicodedata
import zipfile

CAMPOS_PERSONA = {"authorName", "datasetContactName", "producerName", "contributorName", "distributorName", "contractorName"}
COLUMNAS_PERSONA = {"recordedBy", "identifiedBy", "georeferencedBy", "measurementDeterminedBy", "verbatimRecordedBy"}
NO_PERSONA = re.compile(r"(?i)\b(instituto|institute|universidad|fundaci|ministerio|corporaci|municipio|alcald|gobernaci|"
                        r"departamento|grupo|programa|laborator|centro|sistema|servicio|administrador|coordinador|oficina|"
                        r"direcci|unidad|comit|proyecto|red|asociaci|parques|humboldt|colombia|infraestructura|comunidad|"
                        r"consejo|equipo|organizaci|museo|colecci|herbario|sociedad|empresa|ltda|s\.a\.s)")
CONSERVAR = {"i2d@humboldt.org.co"}  # buzón institucional genérico (regla de contacto de la migración)
NOMBRES = ["Pepito", "Fulanita", "Mengano", "Zutanita", "Perencejo", "Juanita", "Sutano", "Mariquita", "Panchito",
           "Rosita", "Pedrito", "Lolita"]
APELLIDOS = ["Pérez", "Gómez", "Fernández", "Martínez", "López", "Sánchez", "Ortiz", "Herrera", "Vargas", "Castro",
             "Mendoza", "Suárez"]
DOMINIO = "providor.example"
ORCID_FICTICIO = "0000-0002-1825-0097"
RE_CORREO = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
RE_ORCID = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
RE_INDIVIDUAL = re.compile(r"(<individualName>)(.*?)(</individualName>)", re.S)
AVISO = "<!-- Datos personales reemplazados por valores ficticios (pruebas/anonimizar_ejemplos.py) -->"


def sin_tildes(t):
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def fichas(texto):
    """Palabras de un nombre, sin tildes ni mayúsculas ni puntos; «Apellido, Nombre» se lee como «Nombre Apellido»."""
    if "," in texto:
        ap, _, no = texto.partition(",")
        texto = f"{no} {ap}"
    return frozenset(w for w in re.split(r"[\s\-.]+", sin_tildes(texto)) if w)


FICHAS_FICTICIAS = {sin_tildes(x) for x in NOMBRES + APELLIDOS}


def es_ficticio(texto):
    """Un nombre hecho solo de nombres y apellidos ficticios (o sus iniciales)."""
    f = fichas(texto)
    return bool(f) and f <= FICHAS_FICTICIAS | {sin_tildes(n[0]) for n in NOMBRES}


def es_inicial(palabra):
    return bool(re.fullmatch(r"(?:[A-ZÁÉÍÓÚÑ]\.?){1,3}", palabra))


def personas_de(valor):
    for parte in re.split(r"\s*\|\s*|;", valor):
        parte = " ".join(parte.split())
        if parte and not NO_PERSONA.search(parte) and not es_ficticio(parte) and not RE_CORREO.search(parte):
            yield parte


def ejemplos(carpeta):
    return sorted(d.rstrip("/") for d in glob.glob(os.path.join(carpeta, "*", "")))


def leer_texto(ruta):
    return open(ruta, encoding="utf-8").read()


# --- 1. Recoger personas, correos e identificadores -------------------------------------------------------------------

def recoger(carpeta):
    observados = []   # (variante, (nombre, apellido) o None)
    textos = []
    for d in ejemplos(carpeta):
        for x in glob.glob(f"{d}/original/eml-*.xml"):
            t = leer_texto(x)
            textos.append(t)
            for m in RE_INDIVIDUAL.finditer(t):
                g = re.search(r"<givenName>(.*?)</givenName>", m.group(2), re.S)
                s = re.search(r"<surName>(.*?)</surName>", m.group(2), re.S)
                g = " ".join(g.group(1).split()) if g else ""
                s = " ".join(s.group(1).split()) if s else ""
                if s and not NO_PERSONA.search(s) and not es_ficticio(f"{g} {s}"):
                    observados.append((f"{g} {s}".strip(), (g, s)))
        j = f"{d}/dataverse/dataverse_json_simulado.json"
        if os.path.exists(j):
            textos.append(leer_texto(j))

            def walk(o):
                if isinstance(o, dict):
                    if o.get("typeName") in CAMPOS_PERSONA and isinstance(o.get("value"), str):
                        for v in personas_de(o["value"]):
                            ap, coma, no = v.partition(",")
                            observados.append((v, (no.strip(), ap.strip()) if coma and not es_inicial(no.strip().replace(" ", "")) else None))
                    for v in o.values():
                        walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(json.load(open(j, encoding="utf-8")))
        for t in glob.glob(f"{d}/dataverse/archivos/*"):
            texto = leer_texto(t)
            textos.append(texto)
            delim = "\t" if t.endswith((".tsv", ".txt", ".tab")) else ","
            for fila in csv.DictReader(io.StringIO(texto), delimiter=delim):
                for c in COLUMNAS_PERSONA & set(fila):
                    for v in personas_de(fila[c] or ""):
                        observados.append((v, None))
        for z in glob.glob(f"{d}/original/dwca-*.zip"):
            with zipfile.ZipFile(z) as zz:
                textos += [zz.read(n).decode("utf-8") for n in zz.namelist()]
    correos = list(dict.fromkeys(c for t in textos for c in RE_CORREO.findall(t)
                                 if c.lower() not in CONSERVAR and not c.lower().endswith("@" + DOMINIO)))
    orcids = list(dict.fromkeys(o for t in textos for o in RE_ORCID.findall(t) if o != ORCID_FICTICIO))
    return observados, correos, orcids


def agrupar(observados):
    """Personas: variantes con una incluida en la otra o con dos palabras en común."""
    grupos = []
    for v, gs in dict.fromkeys(observados):
        f = fichas(v)
        for g in grupos:
            if any(f <= h or h <= f or len(f & h) >= 2 for h in g["fichas"]):
                break
        else:
            g = {"variantes": [], "fichas": [], "pares": []}
            grupos.append(g)
        if v not in g["variantes"]:
            g["variantes"].append(v); g["fichas"].append(f)
        if gs and gs not in g["pares"]:
            g["pares"].append(gs)
    return grupos


# --- 2. Tabla de reemplazos ------------------------------------------------------------------------------------------

def ficticio(i):
    return NOMBRES[i % len(NOMBRES)], APELLIDOS[(i + i // len(NOMBRES)) % len(APELLIDOS)]


def forma(variante, fg, fs):
    """La forma ficticia de una variante, en la misma forma (orden, coma, iniciales)."""
    if "," in variante:
        _, _, no = variante.partition(",")
        no = no.strip()
        return f"{fs}, {fg[0]}." if es_inicial(no.replace(" ", "")) and "." in no else (f"{fs}, {fg[0]}" if es_inicial(no.replace(" ", "")) else f"{fs}, {fg}")
    partes = variante.split()
    if len(partes) >= 2 and es_inicial(partes[-1]):      # «Apellido Inicial»
        return f"{fs} {fg[0]}"
    if len(partes) >= 2 and es_inicial(partes[0]):       # «I. Apellido»
        return f"{fg[0]}. {fs}"
    return f"{fg} {fs}"


def variantes_de_par(g, s):
    """Formas habituales de un nombre conocido por nombre y apellido."""
    iniciales = "".join(w[0] for w in g.split() if w)
    con_puntos = " ".join(f"{w[0]}." for w in g.split() if w)
    s_guion = "-".join(s.split())
    out = {f"{g} {s}", f"{s}, {g}", f"{g} {s_guion}", f"{s_guion}, {g}", f"{s} {iniciales}", f"{s}, {iniciales}",
           f"{s}, {con_puntos}", f"{con_puntos} {s}", f"{s_guion} {iniciales}"}
    if len(g.split()) > 1:
        g1 = g.split()[0]
        out |= {f"{g1} {s}", f"{g1} {s_guion}", f"{s}, {g1}"}
    return {v for v in out if v.strip() and not v.startswith(",")}


def tabla(grupos, correos, orcids):
    reemplazos, pares = {}, {}
    for i, grupo in enumerate(grupos):
        fg, fs = ficticio(i)
        grupo["ficticio"] = (fg, fs)
        todas = set(grupo["variantes"])
        for g, s in grupo["pares"]:
            todas |= variantes_de_par(g, s)
            pares[(g, s)] = (fg, fs)
        for v in todas:
            reemplazos[v] = forma(v, fg, fs)
            reemplazos[v.upper()] = forma(v, fg, fs).upper()
    for i, c in enumerate(correos, 1):
        reemplazos[c] = f"example{i}@{DOMINIO}"
    for o in orcids:
        reemplazos[o] = ORCID_FICTICIO
    return reemplazos, pares


def compilar(reemplazos):
    orden = sorted(reemplazos, key=len, reverse=True)
    return re.compile(r"(?<![\w@.])(?:" + "|".join(re.escape(k) for k in orden) + r")(?![\w@])") if orden else None


def anonimizar(texto, patron, reemplazos, pares, xml):
    if xml:
        def individual(m):
            cuerpo = m.group(2)
            g = re.search(r"<givenName>(.*?)</givenName>", cuerpo, re.S)
            s = re.search(r"<surName>(.*?)</surName>", cuerpo, re.S)
            par = (" ".join(g.group(1).split()) if g else "", " ".join(s.group(1).split()) if s else "")
            if par in pares:
                fg, fs = pares[par]
                if g:
                    cuerpo = cuerpo[:g.start(1)] + fg + cuerpo[g.end(1):]
                    s = re.search(r"<surName>(.*?)</surName>", cuerpo, re.S)
                cuerpo = cuerpo[:s.start(1)] + fs + cuerpo[s.end(1):]
            return m.group(1) + cuerpo + m.group(3)
        texto = RE_INDIVIDUAL.sub(individual, texto)
    if patron:
        texto = patron.sub(lambda m: reemplazos[m.group(0)], texto)
    if xml and AVISO not in texto:
        texto = re.sub(r"^(<\?xml[^>]*\?>\s*)?", lambda m: (m.group(0) or "") + AVISO + "\n", texto, count=1)
    return texto


# --- 3. Aplicar ------------------------------------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("carpeta_ejemplos")
    p.add_argument("--lista-real", help="archivo (fuera del repositorio) donde escribir los valores reales reemplazados")
    a = p.parse_args()

    observados, correos, orcids = recoger(a.carpeta_ejemplos)
    grupos = agrupar(observados)
    reemplazos, pares = tabla(grupos, correos, orcids)
    patron = compilar(reemplazos)
    cambiados = 0

    def escribir(ruta, nuevo, viejo):
        nonlocal cambiados
        if nuevo != viejo:
            open(ruta, "w", encoding="utf-8").write(nuevo)
            cambiados += 1

    for d in ejemplos(a.carpeta_ejemplos):
        for x in glob.glob(f"{d}/original/eml-*.xml"):
            t = leer_texto(x)
            escribir(x, anonimizar(t, patron, reemplazos, pares, True), t)
        nuevos = {}
        for t in sorted(glob.glob(f"{d}/dataverse/archivos/*")):
            viejo = leer_texto(t)
            nuevo = anonimizar(viejo, patron, reemplazos, pares, False)
            escribir(t, nuevo, viejo)
            nuevos[os.path.basename(t)] = nuevo.encode("utf-8")
        j = f"{d}/dataverse/dataverse_json_simulado.json"
        if os.path.exists(j):
            viejo = leer_texto(j)
            ds = json.loads(anonimizar(viejo, patron, reemplazos, pares, False))
            for f in ds.get("datasetVersion", {}).get("files", []):
                df = f.get("dataFile", {})
                datos = nuevos.get(df.get("originalFileName"))
                if datos is not None:
                    df["originalFileSize"], df["md5"] = len(datos), hashlib.md5(datos).hexdigest()
            escribir(j, json.dumps(ds, ensure_ascii=False, indent=1), viejo)
        for z in glob.glob(f"{d}/original/dwca-*.zip"):
            with zipfile.ZipFile(z) as zz:
                miembros = [(i, zz.read(i.filename)) for i in zz.infolist()]
            salida, cambio = io.BytesIO(), False
            with zipfile.ZipFile(salida, "w") as zn:
                for info, datos in miembros:
                    viejo = datos.decode("utf-8")
                    nuevo = anonimizar(viejo, patron, reemplazos, pares, info.filename.endswith(".xml") and info.filename != "meta.xml")
                    cambio |= nuevo != viejo
                    zn.writestr(info, nuevo.encode("utf-8"), compress_type=info.compress_type)
            if cambio:
                open(z, "wb").write(salida.getvalue())
                cambiados += 1

    if a.lista_real:
        reales = {v for g in grupos for v in g["variantes"]} | {f"{g} {s}" for gr in grupos for g, s in gr["pares"]}
        reales |= set(correos) | set(orcids)
        for g in grupos:   # palabras sueltas de los nombres, para buscar menciones parciales
            for f in g["fichas"]:
                reales |= {w for w in f if len(w) >= 4}
        with open(a.lista_real, "w", encoding="utf-8") as fo:
            fo.write("\n".join(sorted(reales)) + "\n")
    print(f"{len(grupos)} personas ({sum(len(g['variantes']) for g in grupos)} variantes), {len(correos)} correos, "
          f"{len(orcids)} ORCID; {cambiados} archivos modificados")


if __name__ == "__main__":
    main()
