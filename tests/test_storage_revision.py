"""Regresión: revision.py debe llamar a ``_get_namespace()`` sin argumentos.

Antes se llamaba ``_get_namespace(client)`` y el ``TypeError`` resultante hacía
que todas las operaciones cayeran silenciosamente al modo local
(``./oci_simulado``), incluso con credenciales OCI válidas.
"""

import json

from app.storage import oci_client, revision


class _Respuesta:
    def __init__(self, data):
        self.data = data


class _DataListado:
    def __init__(self):
        self.objects = []
        self.next_start_with = None


class ClienteFalso:
    def __init__(self):
        self.puts: list[dict] = []
        self.gets: list[dict] = []
        self.lists: list[dict] = []

    def put_object(self, **kwargs):
        self.puts.append(kwargs)

    def get_object(self, **kwargs):
        self.gets.append(kwargs)
        cuerpo = type("Cuerpo", (), {"content": b'{"ok": true}'})()
        return _Respuesta(cuerpo)

    def list_objects(self, **kwargs):
        self.lists.append(kwargs)
        return _Respuesta(_DataListado())


def _no_guardar_local(ruta, contenido):
    raise AssertionError(f"cayó al modo local: {ruta}")


def _preparar(monkeypatch, cliente, tmp_path):
    monkeypatch.setattr(oci_client, "_OCI_DISPONIBLE", True)
    monkeypatch.setattr(oci_client, "_get_client", lambda: cliente)
    monkeypatch.setattr(oci_client, "_get_namespace", lambda: "ns-prueba")
    monkeypatch.setattr(revision, "LOCAL_DIR", tmp_path / "oci_simulado")
    monkeypatch.setattr(revision, "_guardar_local", _no_guardar_local)


def test_guardar_original_usa_oci(monkeypatch, tmp_path):
    cliente = ClienteFalso()
    _preparar(monkeypatch, cliente, tmp_path)

    ruta = revision.guardar_original("DOC-1", "application/pdf", b"%PDF")

    assert ruta == "recibidos/DOC-1_original.pdf"
    assert cliente.puts[0]["namespace_name"] == "ns-prueba"
    assert cliente.puts[0]["bucket_name"] == oci_client.BUCKET_NAME


def test_leer_objeto_usa_oci(monkeypatch, tmp_path):
    cliente = ClienteFalso()
    _preparar(monkeypatch, cliente, tmp_path)

    assert revision.leer_objeto("recibidos/DOC-1_original.pdf") == b'{"ok": true}'
    assert cliente.gets[0]["namespace_name"] == "ns-prueba"


def test_listar_pendientes_usa_oci(monkeypatch, tmp_path):
    cliente = ClienteFalso()
    _preparar(monkeypatch, cliente, tmp_path)

    assert revision.listar_pendientes() == []
    assert len(cliente.lists) == 2
    assert all(llamada["namespace_name"] == "ns-prueba" for llamada in cliente.lists)


def test_registrar_revision_usa_oci(monkeypatch, tmp_path):
    cliente = ClienteFalso()
    _preparar(monkeypatch, cliente, tmp_path)

    resultado = revision.registrar_revision("DOC-1", "aprobado", "todo correcto")

    assert resultado["status"] == "exito"
    assert cliente.puts[0]["namespace_name"] == "ns-prueba"
    registro = json.loads(cliente.puts[0]["put_object_body"])
    assert registro["documento_id"] == "DOC-1"
    assert registro["decision"] == "aprobado"
