"""Gestión de la fase de curación con los libros curacion_<catalogo>.xlsx.

Órdenes:
  identificadores LIBRO --tabla TABLA.csv
      Llena id_dataverse (DOI del nuevo Dataverse) a partir de la tabla de la carga (columnas source_id y
      persistentId, o las que se indiquen con --origen y --pid).
  relaciones LIBRO [--hoja relacion-fuente] [--buscar]
      Escribe la propuesta de las referencias que apuntan todavía a otro registro de la plataforma de origen: el DOI
      del conjunto de datos migrado desde ese registro, tomado del libro (id_dataverse, después de la orden
      identificadores) o, con --buscar, de una búsqueda en Dataverse. Solo filas sin propuesta; no cambia Dataverse.
  comprobar LIBRO [--errores sugerir-cobertura,variantes-persona] [--local CARPETA]
      Simula la aplicación de los casos «Aceptada»: lee la versión actual de cada conjunto de datos, aplica los
      casos en memoria y escribe un informe CSV (aplicable / motivo). No cambia nada en Dataverse ni en el libro.
      Con --local lee los metadatos de archivos JSON (salida del mapeo) en lugar de Dataverse.
  aplicar LIBRO [--errores …] [--limite N]
      Igual que comprobar, y además envía los cambios a Dataverse (quedan en el borrador de cada conjunto de
      datos) y marca en el libro los casos «Aplicada» con la fecha. Guarda antes una copia del libro.
  publicar LIBRO [--tipo minor|major]
      Publica los borradores de los conjuntos de datos con casos «Aplicada» (nueva versión).

Configuración en un archivo .env (ver .env.ejemplo): DV_URL, DV_API_TOKEN, METADATABLOCKS_DIR.
"""

import argparse
import csv
import json
import shutil
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

from .correccion import NoAplicable, aplicar_casos
from .definiciones import leer_bloques
from .libro import Libro

BLOQUES = ["citation", "geospatial", "geographic", "socialscience", "institutional", "externalReferences",
           "biologicalMetadata", "LocalContextsCVoc"]


def leer_env(ruta):
    valores = {}
    if ruta and Path(ruta).exists():
        for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
            if "=" in linea and not linea.strip().startswith("#"):
                k, v = linea.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    return valores


def definiciones(env):
    carpeta = env.get("METADATABLOCKS_DIR")
    if not carpeta:
        sys.exit("Falta METADATABLOCKS_DIR en el .env (carpeta con los .tsv de los bloques)")
    bloques = [b for b in BLOQUES if (Path(carpeta) / f"{b}.tsv").exists()]
    d = leer_bloques(carpeta, bloques)
    d["_bloques"] = set(bloques)
    return d


def version_local(carpeta, identificador):
    """Metadatos de un conjunto de datos desde la salida del mapeo (para comprobar sin conexión)."""
    candidatos = sorted(Path(carpeta).glob(f"{identificador.replace(':', '_').replace('/', '_')}*.json"))
    if not candidatos:
        raise NoAplicable("no hay archivo local para este conjunto de datos")
    datos = json.loads(candidatos[-1].read_text(encoding="utf-8"))
    return datos.get("datasetVersion", datos)


def procesar(args, enviar):
    env = leer_env(args.env)
    defs = definiciones(env)
    libro = Libro(args.libro)
    errores = set(args.errores.split(",")) if args.errores else None
    casos = list(libro.casos(estados={"Aceptada"}, errores=errores))
    por_conjunto = defaultdict(list)
    for c in casos:
        clave = c.get("identificador") if args.local else c.get("id_dataverse")
        por_conjunto[clave or ""].append(c)
    dv = None
    if not args.local:
        from .dataverse import Dataverse
        if not env.get("DV_URL") or not env.get("DV_API_TOKEN"):
            sys.exit("Faltan DV_URL o DV_API_TOKEN en el .env")
        dv = Dataverse(env["DV_URL"], env["DV_API_TOKEN"])
    informe = []
    hechos = 0
    for clave, lista in sorted(por_conjunto.items()):
        if args.limite and hechos >= args.limite:
            break
        if not clave:
            for c in lista:
                informe.append((c, "sin identificador del nuevo Dataverse (orden identificadores)"))
            continue
        try:
            version = version_local(args.local, clave) if args.local else dv.version(clave)
        except (NoAplicable, RuntimeError) as e:
            for c in lista:
                informe.append((c, f"no se pudo leer el conjunto de datos: {e}"))
            continue
        licencias = [c for c in lista if c.get("campo") == "licencia" and c.get("valor_propuesto")]
        otros = [c for c in lista if c not in licencias]
        nuevos, modificados, resultados = aplicar_casos(version.get("metadataBlocks", {}), otros, defs)
        resultados += [(c, None) for c in licencias]
        if enviar and any(m is None for _, m in resultados):
            try:
                enviar_cambios(dv, clave, version, nuevos, modificados, licencias)
            except RuntimeError as e:
                resultados = [(c, f"Dataverse rechazó el cambio: {e}" if m is None else m) for c, m in resultados]
            hechos += 1
        informe += resultados
    escribir_informe(args.libro, informe, enviar)
    if enviar:
        copia = Path(args.libro).with_name(Path(args.libro).stem + f"_antes_{datetime.now():%Y%m%d_%H%M}.xlsx")
        shutil.copy2(args.libro, copia)
        hoy = date.today().strftime("%d/%m/%Y")
        for caso, motivo in informe:
            if motivo is None:
                libro.escribir(caso, estado="Aplicada", fecha_aplicada=hoy)
            else:
                libro.anotar(caso, f"no aplicada: {motivo}")
        libro.guardar()
        print(f"Libro actualizado (copia previa: {copia.name})")
    bien = sum(1 for _, m in informe if m is None)
    print(f"{len(casos)} casos aceptados: {bien} {'aplicados' if enviar else 'aplicables'}, {len(informe) - bien} no")


def enviar_cambios(dv, pid, version, nuevos, modificados, licencias):
    """Envía a Dataverse los campos modificados: reemplaza los que siguen existiendo y borra los que quedaron
    vacíos. sourceLastUpdateTime impide sobrescribir un cambio hecho entretanto."""
    antes = version.get("metadataBlocks", {})
    reemplazar, borrar = [], []
    for bloque, nombres in modificados.items():
        for nombre in nombres:
            nuevo = next((f for f in nuevos.get(bloque, {}).get("fields", []) if f["typeName"] == nombre), None)
            viejo = next((f for f in antes.get(bloque, {}).get("fields", []) if f["typeName"] == nombre), None)
            if nuevo is not None:
                reemplazar.append(nuevo)
            elif viejo is not None:
                borrar.append(viejo)
    ultima = version.get("lastUpdateTime")
    if reemplazar:
        dv.editar(pid, reemplazar, ultima)
    if borrar:
        dv.borrar(pid, borrar)
    for c in licencias:
        dv.licencia(version.get("datasetId"), c["valor_propuesto"])


def escribir_informe(ruta_libro, informe, enviar):
    ruta = Path(ruta_libro).with_name(
        f"informe_{'aplicar' if enviar else 'comprobar'}_{datetime.now():%Y%m%d_%H%M}.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id_fila", "identificador", "id_dataverse", "campo", "entrada", "resultado", "motivo"])
        for c, m in informe:
            w.writerow([c.get("id_fila"), c.get("identificador"), c.get("id_dataverse"), c.get("campo"),
                        c.get("entrada"), "aplicada" if (m is None and enviar) else ("aplicable" if m is None else "no"),
                        m or ""])
    print(f"Informe: {ruta}")


def relaciones(args):
    from .relaciones import buscador, proponer
    libro = Libro(args.libro)
    if args.hoja not in libro.hojas:
        sys.exit(f"El libro no tiene la hoja {args.hoja}")
    buscar = None
    if args.buscar:
        from .dataverse import Dataverse
        env = leer_env(args.env)
        if not env.get("DV_URL") or not env.get("DV_API_TOKEN"):
            sys.exit("Faltan DV_URL o DV_API_TOKEN en el .env")
        buscar = buscador(Dataverse(env["DV_URL"], env["DV_API_TOKEN"]))
    resultados = proponer(list(libro.casos(errores={args.hoja})), libro.identificadores_conocidos(), buscar)
    copia = Path(args.libro).with_name(Path(args.libro).stem + f"_antes_{datetime.now():%Y%m%d_%H%M}.xlsx")
    shutil.copy2(args.libro, copia)
    for caso, valores, nota in resultados:
        if valores:
            libro.escribir(caso, **valores)
        if nota not in caso.get("comentario", ""):  # una sola nota por motivo, aunque se repita la orden
            libro.anotar(caso, nota)
    libro.guardar()
    hechas = sum(1 for _, v, _ in resultados if v)
    print(f"{hechas} propuestas escritas; {len(resultados) - hechas} filas sin DOI (motivo en el comentario). "
          f"Copia previa: {copia.name}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m curacion_dv", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="orden", required=True)
    for nombre in ("identificadores", "relaciones", "comprobar", "aplicar", "publicar"):
        s = sub.add_parser(nombre)
        s.add_argument("libro")
        s.add_argument("--env", default=".env")
        if nombre == "identificadores":
            s.add_argument("--tabla", required=True)
            s.add_argument("--origen", default="source_id")
            s.add_argument("--pid", default="persistentId")
        if nombre == "relaciones":
            s.add_argument("--hoja", default="relacion-fuente")
            s.add_argument("--buscar", action="store_true", help="buscar en Dataverse los DOI que no están en el libro")
        if nombre in ("comprobar", "aplicar"):
            s.add_argument("--errores")
            s.add_argument("--limite", type=int, help="máximo de conjuntos de datos (para probar con pocos)")
            s.add_argument("--local", help="carpeta con los JSON del mapeo (solo comprobar, sin conexión)")
        if nombre == "publicar":
            s.add_argument("--tipo", default="minor", choices=["minor", "major"])
    args = p.parse_args(argv)
    if args.orden == "identificadores":
        filas = list(csv.DictReader(Path(args.tabla).read_text(encoding="utf-8").splitlines()))
        tabla = {f[args.origen]: f[args.pid] for f in filas if f.get(args.origen) and f.get(args.pid)}
        libro = Libro(args.libro)
        n = libro.poner_identificadores(tabla)
        libro.guardar()
        print(f"{n} celdas id_dataverse llenadas ({len(tabla)} identificadores en la tabla)")
    elif args.orden == "relaciones":
        relaciones(args)
    elif args.orden == "comprobar":
        procesar(args, enviar=False)
    elif args.orden == "aplicar":
        if args.local:
            sys.exit("aplicar no admite --local: solo comprobar trabaja sin conexión")
        procesar(args, enviar=True)
    elif args.orden == "publicar":
        from .dataverse import Dataverse
        env = leer_env(args.env)
        dv = Dataverse(env["DV_URL"], env["DV_API_TOKEN"])
        pids = sorted({c["id_dataverse"] for c in Libro(args.libro).casos(estados={"Aplicada"}) if c.get("id_dataverse")})
        for pid in pids:
            try:
                dv.publicar(pid, args.tipo)
                print(f"publicado: {pid}")
            except RuntimeError as e:
                print(f"no publicado: {pid}: {e}")


if __name__ == "__main__":
    main()
