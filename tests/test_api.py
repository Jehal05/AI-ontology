"""Every endpoint against the contract, plus the error format and the guard."""

import csv
import hashlib
import io
import json
import re

import pytest

from app import config
from app import models as m
from app.samples import data as s

UNKNOWN = "00000000-0000-4000-8000-000000000000"
PDF = {"file": ("report.pdf", b"%PDF-1.4", "application/pdf")}
FAILED_JOB = s.JOB_OF[s.CORRUPT]
OPEN_ITEM = s.REVIEW_ITEMS[0].id

# method, path in the contract, real path, request, status, response model
CALLS = [
    ("POST", "/documents", "/documents", {"files": PDF}, 202, m.DocumentAccepted),
    ("GET", "/documents", "/documents", {}, 200, m.ItemList[m.Document]),
    ("POST", "/imports", "/imports", {"json": {"folder_path": "C:\\Reports"}}, 202, m.ImportProgress),
    ("GET", "/imports/{import_id}", f"/imports/{s.IMPORT}", {}, 200, m.ImportProgress),
    ("GET", "/jobs/{job_id}", f"/jobs/{FAILED_JOB}", {}, 200, m.Job),
    ("POST", "/jobs/{job_id}/retry", f"/jobs/{FAILED_JOB}/retry", {}, 202, m.Job),
    ("GET", "/documents/{document_id}/file", f"/documents/{s.PUMP}/file", {}, 200, b"%PDF"),
    ("GET", "/documents/{document_id}/pages/{page_number}", f"/documents/{s.PUMP}/pages/1", {}, 200,
     m.Page),
    ("GET", "/documents/{document_id}/pages/{page_number}/image",
     f"/documents/{s.PUMP}/pages/1/image", {}, 200, b"\x89PNG"),
    ("GET", "/entities", "/entities", {}, 200, m.ItemList[m.Entity]),
    ("GET", "/entities/{entity_id}", f"/entities/{s.E101_UNIT_5}", {}, 200, m.EntityWithLinks),
    ("POST", "/backups", "/backups", {"json": {"destination_folder": "D:\\Backup"}}, 201,
     m.BackupResult),
    ("POST", "/restores", "/restores", {"json": {"backup_path": "D:\\b.zip"}}, 200, m.BackupResult),
    ("GET", "/documents/{document_id}/metadata", f"/documents/{s.NOTE}/metadata", {}, 200,
     m.DocumentMetadata),
    ("PATCH", "/documents/{document_id}/metadata", f"/documents/{s.NOTE}/metadata",
     {"json": {"fields": {"year": 2023}}}, 200, m.DocumentMetadata),
    ("GET", "/search", "/search?q=E-101", {}, 200, m.SearchResponse),
    ("GET", "/search/export", "/search/export?q=E-101", {}, 200, "\ufefffile_name".encode()),
    ("GET", "/review-items", "/review-items", {}, 200, m.ItemList[m.ReviewItem]),
    ("POST", "/review-items/{item_id}/resolve", f"/review-items/{OPEN_ITEM}/resolve",
     {"json": {"action": "save_correction", "fields": {"year": 2023}}}, 200, m.ReviewItem),
    ("GET", "/activity", "/activity", {}, 200, m.ItemList[m.ActivityEntry]),
    ("GET", "/ontology", "/ontology", {}, 200, m.Ontology),
]


def error_code(response) -> str:
    m.ErrorResponse.model_validate(response.json())
    return response.json()["error"]["code"]


# -------------------------------------------------------------------- contract


@pytest.mark.parametrize(
    "method, _, path, request_args, status, expected", CALLS, ids=[f"{c[0]} {c[1]}" for c in CALLS]
)
def test_endpoint_returns_a_valid_sample(client, method, _, path, request_args, status, expected):
    response = client.request(method, "/v1" + path, **request_args)
    assert response.status_code == status, response.text
    assert response.headers["X-Sample-Data"] == "true"
    if isinstance(expected, bytes):
        assert response.content.startswith(expected)
    else:
        expected.model_validate(response.json())


def test_the_calls_above_cover_the_whole_contract(app):
    contract = {
        (method.upper(), path.removeprefix("/v1"))
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }
    assert contract == {(c[0], c[1]) for c in CALLS}


def test_openapi_file_is_up_to_date(app):
    saved = json.loads((config.PROJECT_ROOT / "docs" / "openapi.json").read_text(encoding="utf-8"))
    assert saved == app.openapi(), "Run: python -m scripts.export_openapi"


def test_every_endpoint_declares_the_token_header(app):
    schema = app.openapi()
    scheme = schema["components"]["securitySchemes"]["APIKeyHeader"]
    assert (scheme["in"], scheme["name"]) == ("header", "X-Session-Token")
    for methods in schema["paths"].values():
        assert all(operation["security"] == [{"APIKeyHeader": []}] for operation in methods.values())


# --------------------------------------------------------------------- samples


def test_samples_cover_the_agreed_cases(client):
    documents = client.get("/v1/documents").json()["items"]
    assert {d["status"] for d in documents} == set(m.DocumentStatus)

    duplicate = next(d for d in documents if d["status"] == "duplicate")
    original = next(d for d in documents if d["id"] == duplicate["duplicate_of"])
    assert duplicate["sha256"] == original["sha256"]

    equipment = client.get("/v1/entities?type=equipment").json()["items"]
    assert [e["properties"]["unit"] for e in equipment] == ["5", "7"]
    assert {e["properties"]["normalized_tag"] for e in equipment} == {"E101"}
    assert equipment[0]["properties"]["spellings"] == ["E-101", "E101", "E 101"]

    assert client.get(f"/v1/documents/{s.NOTE}/pages/1").json()["low_confidence"] is True


@pytest.mark.parametrize("document_id", [s.PUMP, s.EXCHANGER, s.NOTE])
def test_word_boxes_stay_on_the_page_and_match_the_text(client, document_id):
    page_count = client.get(f"/v1/documents/{document_id}/pages/1").json()["page_count"]
    for number in range(1, page_count + 1):
        page = client.get(f"/v1/documents/{document_id}/pages/{number}").json()
        assert [w["text"] for w in page["words"]] == page["text"].split()
        for word in page["words"]:
            assert 0 <= word["x"] < word["x"] + word["width"] <= 1
            assert 0 <= word["y"] < word["y"] + word["height"] <= 1


def test_every_result_and_entity_opens_its_source_page(client):
    sources = [(r["document_id"], r["page_number"], r["boxes"])
               for r in client.get("/v1/search?q=E-101").json()["items"]]
    for item in client.get("/v1/entities").json()["items"]:
        entity = client.get(f"/v1/entities/{item['id']}").json()
        for owner in [entity, *entity["links"]]:
            sources += [(e["document_id"], e["page_number"], e["boxes"]) for e in owner["evidence"]]
    for document_id, number, boxes in sources:
        words = client.get(f"/v1/documents/{document_id}/pages/{number}").json()["words"]
        assert boxes and all(box in words for box in boxes)


def test_links_can_be_followed_both_ways(client):
    for entity in s.ENTITIES.values():
        for link in entity.links:
            back = client.get(f"/v1/entities/{link.entity_id}").json()["links"]
            assert any(b["entity_id"] == str(entity.id) and b["type"] == link.type
                       and b["direction"] != link.direction for b in back)


def test_file_matches_its_recorded_hash(client):
    for document in client.get("/v1/documents").json()["items"]:
        response = client.get(f"/v1/documents/{document['id']}/file")
        if response.status_code == 200:
            assert hashlib.sha256(response.content).hexdigest() == document["sha256"]


def test_lists_can_be_sliced(client):
    body = client.get("/v1/documents?limit=2&offset=1").json()
    assert (len(body["items"]), body["total"], body["offset"]) == (2, len(s.DOCUMENTS), 1)


def test_csv_has_one_row_per_result(client):
    text = client.get("/v1/search/export?q=E-101").content.decode("utf-8-sig")
    assert len(list(csv.DictReader(io.StringIO(text)))) == len(s.SEARCH_RESULTS)


def test_csv_text_cannot_become_a_formula():
    from app.api.irai import csv_cell

    assert csv_cell("=1+1") == "'=1+1"
    assert csv_cell("E-101") == "E-101"


# ---------------------------------------------------------------------- errors


@pytest.mark.parametrize(
    "method, path, request_args, status, code",
    [
        ("GET", f"/documents/{UNKNOWN}/file", {}, 404, "DOCUMENT_NOT_FOUND"),
        ("GET", f"/documents/{UNKNOWN}/metadata", {}, 404, "DOCUMENT_NOT_FOUND"),
        ("GET", f"/documents/{s.PUMP}/pages/99", {}, 404, "PAGE_NOT_FOUND"),
        ("GET", f"/documents/{s.QUEUED}/pages/1/image", {}, 404, "PAGE_NOT_FOUND"),
        ("GET", f"/documents/{s.DUPLICATE}/pages/1", {}, 404, "DOCUMENT_IS_DUPLICATE"),
        ("GET", f"/imports/{UNKNOWN}", {}, 404, "IMPORT_NOT_FOUND"),
        ("GET", f"/jobs/{UNKNOWN}", {}, 404, "JOB_NOT_FOUND"),
        ("POST", f"/jobs/{s.JOB_OF[s.PUMP]}/retry", {}, 409, "JOB_NOT_FAILED"),
        ("GET", f"/entities/{UNKNOWN}", {}, 404, "ENTITY_NOT_FOUND"),
        ("POST", f"/review-items/{s.REVIEW_ITEMS[3].id}/resolve", {"json": {"action": "retry_job"}},
         409, "ALREADY_RESOLVED"),
        ("POST", f"/review-items/{OPEN_ITEM}/resolve", {"json": {"action": "save_correction"}},
         422, "INVALID_REQUEST"),
        ("PATCH", f"/documents/{s.NOTE}/metadata", {"json": {"fields": {"colour": "red"}}},
         422, "UNKNOWN_FIELD"),
        ("POST", "/documents", {"files": {"file": ("a.txt", b"x")}}, 422, "UNSUPPORTED_FILE_TYPE"),
        ("GET", "/search", {}, 422, "INVALID_REQUEST"),
        ("GET", "/documents/not-an-id/file", {}, 422, "INVALID_REQUEST"),
        ("GET", "/no-such-endpoint", {}, 404, "NOT_FOUND"),
        ("DELETE", "/documents", {}, 405, "METHOD_NOT_ALLOWED"),
    ],
)
def test_errors_use_one_format(client, method, path, request_args, status, code):
    response = client.request(method, "/v1" + path, **request_args)
    assert (response.status_code, error_code(response)) == (status, code)


def test_a_rejected_value_is_not_repeated_in_the_error(client):
    response = client.post("/v1/imports", json={"folder_path": "", "secret": "do-not-echo"})
    assert response.status_code == 422
    assert "do-not-echo" not in response.text


def test_an_unexpected_failure_hides_its_cause(client, monkeypatch):
    monkeypatch.setattr(s, "ACTIVITY", None)
    response = client.get("/v1/activity")
    assert (response.status_code, error_code(response)) == (500, "INTERNAL_ERROR")
    assert "NoneType" not in response.text


# ----------------------------------------------------------- guard and offline


def test_token_is_checked_once_the_app_sets_one(app, client):
    assert client.get("/v1/documents").status_code == 200  # Not enforced today.

    app.state.session_token = "test-only-value"
    for headers in ({}, {"X-Session-Token": "wrong"}):
        response = client.get("/v1/documents", headers=headers)
        assert (response.status_code, error_code(response)) == (401, "SESSION_TOKEN_REQUIRED")
    assert client.get("/v1/documents?X-Session-Token=test-only-value").status_code == 401
    good = client.get("/v1/documents", headers={"X-Session-Token": "test-only-value"})
    assert good.status_code == 200


def test_another_host_name_is_refused(client):
    response = client.get("/v1/documents", headers={"Host": "example.com"})
    assert (response.status_code, error_code(response)) == (403, "HOST_NOT_ALLOWED")


def test_server_listens_on_this_pc_only():
    assert config.HOST == "127.0.0.1"


def test_docs_page_loads_nothing_from_the_internet(client):
    page = client.get("/docs").text
    assert not re.search(r"https?://", page)
    for link in re.findall(r'(?:src|href)="([^"]+)"', page):
        assert client.get(link).status_code == 200
