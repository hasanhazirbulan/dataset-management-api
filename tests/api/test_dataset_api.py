from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from ai_engineering.api.main import create_app
from ai_engineering.api.services import MAX_UPLOAD

CSV = b"id,x,y\na,1,0\nb,0,1\nc,2,0\n"
CONTRACT = {"columns": {"id": {"type": "string", "unique": True}}, "allow_extra": True}


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path)) as test_client:
        yield test_client


def upload(client, content=CSV, name="vectors.csv"):
    return client.post("/datasets", files={"file": (name, content, "text/csv")})


@pytest.fixture
def url(client):
    result = upload(client)
    assert result.status_code == 201, result.text
    return result.headers["Location"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert len(paths) == 6
    assert "201" in paths["/datasets"]["post"]["responses"]


def test_upload_metadata(client, tmp_path):
    result = upload(client, name="../../vectors.CSV")
    assert result.status_code == 201
    data = result.json()
    assert (data["filename"], data["row_count"], data["column_count"]) == ("vectors.CSV", 3, 3)
    assert data["size_bytes"] == len(CSV)
    assert (tmp_path / "csv" / (data["id"] + ".csv")).read_bytes() == CSV


def test_empty_list(client):
    assert client.get("/datasets").json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_pagination(client, url):
    second = upload(client).headers["Location"]
    page = client.get("/datasets?limit=1&offset=1").json()
    assert page["total"] == 2
    assert page["items"][0]["id"] == url.rsplit("/", 1)[1]
    assert second != url


def test_invalid_pagination(client):
    assert client.get("/datasets?limit=101").status_code == 422


def test_retrieve(client, url):
    result = client.get(url)
    assert result.status_code == 200
    assert result.json()["filename"] == "vectors.csv"


@pytest.mark.parametrize("method,suffix,body", [
    ("GET", "", None), ("GET", "/profile", None), ("POST", "/validate", CONTRACT),
    ("POST", "/search", {"query": [1, 0]}), ("DELETE", "", None),
])
def test_missing(client, method, suffix, body):
    assert client.request(method, f"/datasets/{uuid4()}{suffix}", json=body).status_code == 404


@pytest.mark.parametrize("content", [b'', b'a,a\n1,2', b'a,b\n1', b'a\n"unterminated', b'a\n\xff'])
def test_malformed_csv(client, tmp_path, content):
    assert upload(client, content).status_code == 400
    assert not list((tmp_path / "csv").iterdir())
    assert client.get("/datasets").json()["total"] == 0


def test_unsupported_file(client):
    assert upload(client, name="vectors.json").status_code == 415


def test_oversized_upload(client, tmp_path):
    assert upload(client, b"a\n" * (MAX_UPLOAD // 2 + 1)).status_code == 413
    assert not list((tmp_path / "csv").iterdir())


def test_delete(client, url, tmp_path):
    result = client.delete(url)
    assert result.status_code == 204 and result.content == b""
    assert client.get(url).status_code == 404
    assert not list((tmp_path / "csv").iterdir())


def test_profile(client, url):
    report = client.get(url + "/profile?target=x").json()
    assert report["columns"]["x"] == {"type": "integer", "missing": 0, "unique": 3, "min": 0, "max": 2}
    assert report["target"]["classes"]["1"]["fraction"] == pytest.approx(1 / 3)


def test_unknown_target(client, url):
    assert client.get(url + "/profile?target=absent").status_code == 422


def test_valid_contract(client, url):
    assert client.post(url + "/validate", json=CONTRACT).json() == {
        "valid": True, "row_count": 3, "errors": []
    }


def test_rule_violation(client, url):
    result = client.post(url + "/validate", json={
        "columns": {"x": {"type": "integer", "min": 1}}, "allow_extra": True
    })
    assert result.status_code == 200
    assert result.json() == {"valid": False, "row_count": 3,
                             "errors": [{"row": 2, "column": "x", "code": "min"}]}


def test_invalid_contract(client, url):
    result = client.post(url + "/validate", json={
        "columns": {"x": {"type": "integer", "min": 5, "max": 1}}
    })
    assert result.status_code == 422
    assert "min exceeds max" in result.json()["detail"]


def test_persistence(tmp_path):
    with TestClient(create_app(tmp_path)) as first:
        location = upload(first).headers["Location"]
    with TestClient(create_app(tmp_path)) as restarted:
        assert restarted.get(location).status_code == 200
        assert restarted.get(location + "/profile").json()["row_count"] == 3


@pytest.mark.parametrize("metric,expected,scores", [
    ("cosine", ["a", "c"], [1, 1]),
    ("euclidean", ["a", "c"], [0, 1]),
])
def test_vector_ranking(client, url, metric, expected, scores):
    result = client.post(url + "/search", json={"query": [1, 0], "k": 2, "metric": metric})
    assert result.status_code == 200, result.text
    hits = result.json()["results"]
    assert [hit["id"] for hit in hits] == expected
    assert [hit["score"] for hit in hits] == pytest.approx(scores)


@pytest.mark.parametrize("query", [[1], [0, 0], []])
def test_bad_query(client, url, query):
    assert client.post(url + "/search", json={"query": query}).status_code == 422
