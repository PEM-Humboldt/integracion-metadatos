"""Llamadas a la API nativa de Dataverse 6.10 que usa la curación (guía: guides.dataverse.org/en/6.10/api).

- GET  /api/datasets/:persistentId/versions/:latest?persistentId=…   versión más reciente (borrador si existe)
- PUT  /api/datasets/:persistentId/editMetadata?persistentId=…&replace=true&sourceLastUpdateTime=…
       reemplaza los campos enviados (un campo compuesto se reemplaza entero, con todas sus entradas); con
       sourceLastUpdateTime, Dataverse rechaza el cambio si la versión cambió desde que se leyó
- PUT  /api/datasets/:persistentId/deleteMetadata?persistentId=…   borra campos (hay que enviar el valor exacto)
- PUT  /api/datasets/{id}/license                                  licencia ({"name": …}) o condiciones propias
- POST /api/datasets/:persistentId/actions/:publish?persistentId=…&type=minor|major
- GET  /api/search?q=…&type=dataset                                  búsqueda (orden relaciones)

Toda edición crea o actualiza el borrador del conjunto de datos; publicarlo es un paso aparte.
"""

import json

import requests


class Dataverse:
    def __init__(self, url, token, tiempo=60):
        self.url = url.rstrip("/")
        self.sesion = requests.Session()
        self.sesion.headers["X-Dataverse-key"] = token
        self.tiempo = tiempo

    def _respuesta(self, r):
        try:
            datos = r.json()
        except ValueError:
            datos = {"message": r.text[:300]}
        if r.status_code >= 300 or datos.get("status") == "ERROR":
            raise RuntimeError(f"HTTP {r.status_code}: {datos.get('message', '')}"[:500])
        return datos.get("data", datos)

    def version(self, pid):
        r = self.sesion.get(f"{self.url}/api/datasets/:persistentId/versions/:latest",
                            params={"persistentId": pid, "excludeFiles": "true"}, timeout=self.tiempo)
        return self._respuesta(r)

    def editar(self, pid, campos, ultima_actualizacion=None):
        """Reemplaza los campos dados (lista de objetos de campo del JSON nativo)."""
        params = {"persistentId": pid, "replace": "true"}
        if ultima_actualizacion:
            params["sourceLastUpdateTime"] = ultima_actualizacion
        r = self.sesion.put(f"{self.url}/api/datasets/:persistentId/editMetadata", params=params,
                            data=json.dumps({"fields": campos}).encode("utf-8"),
                            headers={"Content-Type": "application/json"}, timeout=self.tiempo)
        return self._respuesta(r)

    def borrar(self, pid, campos):
        """Borra campos enteros (cada objeto con su valor exacto actual)."""
        r = self.sesion.put(f"{self.url}/api/datasets/:persistentId/deleteMetadata", params={"persistentId": pid},
                            data=json.dumps({"fields": campos}).encode("utf-8"),
                            headers={"Content-Type": "application/json"}, timeout=self.tiempo)
        return self._respuesta(r)

    def licencia(self, id_numerico, nombre):
        r = self.sesion.put(f"{self.url}/api/datasets/{id_numerico}/license",
                            data=json.dumps({"name": nombre}).encode("utf-8"),
                            headers={"Content-Type": "application/json"}, timeout=self.tiempo)
        return self._respuesta(r)

    def buscar(self, texto, maximo=10):
        """Identificadores persistentes de los conjuntos de datos que la búsqueda encuentra con el texto."""
        r = self.sesion.get(f"{self.url}/api/search", params={"q": texto, "type": "dataset", "per_page": maximo},
                            timeout=self.tiempo)
        return [x.get("global_id") for x in self._respuesta(r).get("items", []) if x.get("global_id")]

    def publicar(self, pid, tipo="minor"):
        r = self.sesion.post(f"{self.url}/api/datasets/:persistentId/actions/:publish",
                             params={"persistentId": pid, "type": tipo}, timeout=self.tiempo)
        return self._respuesta(r)
