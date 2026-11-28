import pytest
from fastapi.testclient import TestClient
from technosearch import db
from technosearch.api import create_app, DEFAULT_DATA
from technosearch.search import Engine


@pytest.fixture()
def client():
    conn = db.connect()
    db.load_csv(conn, DEFAULT_DATA)
    return TestClient(create_app(Engine(conn), admin_key="secret"))


def test_search_endpoint(client):
    r = client.get("/search", params={"q": "robotics with MRL at least 3"})
    assert r.status_code == 200 and r.json()["count"] > 0
    assert all(c["mrl"] >= 3 for c in r.json()["results"])


def test_tc03_empty_state_message(client):
    r = client.get("/search", params={"framework": "nope"})
    assert r.json()["count"] == 0 and "No companies" in r.json()["message"]


def test_tc04_compare(client):
    r = client.get("/compare", params={"ids": "1,2"})
    comp = r.json()["companies"]
    assert len(comp) == 2 and all({"domain", "frameworks", "trl", "mrl"} <= set(c) for c in comp)


def test_tc05_admin_add_appears_in_search(client):
    body = {"name": "Example Neutrino Labs", "domain": "Quantum Technology",
            "description": "Neutrino detector electronics", "frameworks": ["Cirq"]}
    assert client.post("/admin/companies", json=body).status_code == 401
    r = client.post("/admin/companies", json=body, headers={"X-API-Key": "secret"})
    assert r.status_code == 201
    names = [c["name"] for c in client.get("/search", params={"q": "neutrino"}).json()["results"]]
    assert "Example Neutrino Labs" in names
    cid = r.json()["id"]
    assert client.delete(f"/admin/companies/{cid}", headers={"X-API-Key": "secret"}).status_code == 200
    assert client.get("/search", params={"q": "neutrino"}).json()["count"] == 0
