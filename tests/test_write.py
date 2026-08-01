"""Tests offline de bimdata-write : chaque méthode d'écriture construit la bonne
URL + le bon payload, et l'auth error est homogène. Aucun appel réseau (session
remplacée par un double qui enregistre les requêtes).
"""

from __future__ import annotations

import pytest
import requests

from bimdata_write import BIMDataAuthError, BIMDataWriteClient


class _FakeResp:
    def __init__(self, status_code=200, payload=None, content=b"{}"):
        self.status_code = status_code
        self._payload = {"id": 42} if payload is None else payload
        self.content = content

    def raise_for_status(self):
        if self.status_code >= 400 and self.status_code not in (401, 403):
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self._payload


class _FakeSession:
    def __init__(self, resp):
        self._resp = resp
        self.headers = {}
        self.calls = []

    def post(self, url, json=None, timeout=None):
        self.calls.append({"url": url, "json": json, "timeout": timeout})
        return self._resp

    def delete(self, url, timeout=None):
        self.calls.append({"method": "DELETE", "url": url, "timeout": timeout})
        return self._resp


def _client(resp=None):
    c = BIMDataWriteClient(
        base_url="https://api.bimdata.io", api_key="k", cloud_id=1, project_id=2, model_id=3
    )
    c.session = _FakeSession(resp or _FakeResp())
    return c


def test_is_read_client_subclass_with_read_and_write():
    import bimdata_read

    assert issubclass(BIMDataWriteClient, bimdata_read.BIMDataReadClient)
    for name in ("get_project", "get_raw_elements"):  # lecture héritée
        assert hasattr(BIMDataWriteClient, name)
    for name in (  # écritures nommées, définies ici
        "create_classification",
        "assign_classification_elements",
        "write_element_propertyset",
        "create_bcf_full_topic",
        "delete_bcf_topic",
        "delete_smart_view",
        "_post",
        "_delete",
    ):
        assert name in vars(BIMDataWriteClient)


def test_delete_bcf_topic_url():
    c = _client(_FakeResp(status_code=204, content=b""))
    assert c.delete_bcf_topic("abc-guid") is None
    assert c.session.calls[-1] == {
        "method": "DELETE",
        "url": "https://api.bimdata.io/bcf/2.1/projects/2/topics/abc-guid",
        "timeout": 60,
    }


def test_delete_smart_view_uses_same_topic_endpoint():
    c = _client(_FakeResp(status_code=204, content=b""))
    c.delete_smart_view("sv-guid")
    assert c.session.calls[-1]["url"].endswith("/bcf/2.1/projects/2/topics/sv-guid")


def test_delete_auth_error_homogeneous():
    c = _client(_FakeResp(status_code=403))
    with pytest.raises(BIMDataAuthError):
        c.delete_bcf_topic("x")


def test_create_classification_url_and_payload():
    c = _client(_FakeResp(payload={"id": 7}))
    out = c.create_classification(name="Pset", notation="B2010", title="Murs")
    call = c.session.calls[0]
    assert call["url"] == "https://api.bimdata.io/cloud/1/project/2/classification"
    assert call["json"] == {"name": "Pset", "notation": "B2010", "title": "Murs"}
    assert out == {"id": 7}


def test_assign_classification_elements_url_and_body():
    c = _client()
    # Forme historique des relations côté audit-bim (classifier/applier.py) :
    # {"element_uuid": <guid>, "classification_id": <id>} — passée telle quelle.
    relations = [
        {"element_uuid": "u1", "classification_id": 7},
        {"element_uuid": "u2", "classification_id": 7},
    ]
    c.assign_classification_elements(relations)
    call = c.session.calls[0]
    assert call["url"] == (
        "https://api.bimdata.io/cloud/1/project/2/model/3/classification-element"
    )
    assert call["json"] == relations


def test_write_element_propertyset_url_and_payload():
    c = _client()
    payload = {"name": "Pset_DOE", "properties": [{"name": "Marque", "value": "X"}]}
    c.write_element_propertyset("u42", payload)
    call = c.session.calls[0]
    assert call["url"] == (
        "https://api.bimdata.io/cloud/1/project/2/model/3/element/u42/propertyset"
    )
    assert call["json"] == payload


def test_create_bcf_full_topic_url_timeout():
    c = _client()
    c.create_bcf_full_topic({"title": "Vue d'ensemble", "format": "bimdata-smartview"})
    call = c.session.calls[0]
    assert call["url"] == "https://api.bimdata.io/bcf/2.1/projects/2/full-topic"
    assert call["json"]["format"] == "bimdata-smartview"
    assert call["timeout"] == 240  # timeout généreux


def test_auth_error_homogeneous():
    c = _client(_FakeResp(status_code=403))
    with pytest.raises(BIMDataAuthError):
        c.create_classification(name="P", notation="N", title=None)


def test_no_content_returns_none():
    c = _client(_FakeResp(status_code=204, content=b""))
    assert c.assign_classification_elements([{"element_uuid": "u", "classification_id": 1}]) is None
