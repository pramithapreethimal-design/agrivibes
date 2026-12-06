from tests.conftest import upload
from pathlib import Path

from agrivibe.db.vectorstore import search_chunks


SAMPLES = Path(__file__).parent.parent / "samples"
OLD_DOCUMENTS = Path(__file__).parent.parent / "corpus_extra"


def upload_document(client, path, category, status, effective_from):
    with open(path, "rb") as f:
        return client.post(
            "/documents",
            files={"file": (path.name, f, "application/pdf")},
            data={
                "category": category,
                "status": status,
                "effective_from": effective_from,
            },
        )

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_index_pdf(client, vector_store):
    response = upload(client, "paddy_cultivation_guide.pdf", "cultivation_guide")

    assert response.status_code == 201
    body = response.json()
    assert body["pages"] == 2
    assert body["chunks"] == len(vector_store.store)


def test_reindexing_the_same_pdf_does_not_duplicate(client, vector_store):
    upload(client, "paddy_cultivation_guide.pdf", "cultivation_guide")
    first = len(vector_store.store)
    upload(client, "paddy_cultivation_guide.pdf", "cultivation_guide")

    assert len(vector_store.store) == first

def test_rejects_non_pdf(client):
    response = client.post(
        "/documents",
        files={"file": ("notes.txt", b"hello", "text/plain")},
        data={
            "category": "policy",
            "status": "current",
            "effective_from": "2026-10-01",
        },
    )
    assert response.status_code == 415
    
def test_search_filters_by_category(client):
    upload(client, "paddy_cultivation_guide.pdf", "cultivation_guide")
    upload(client, "fertiliser_subsidy_circular_2026.pdf", "policy")

    response = client.post("/search", json={"query": "subsidy deadline", "category": "policy", "k": 10})

    hits = response.json()["hits"]
    assert hits
    assert {hit["category"] for hit in hits} == {"policy"}

def test_upload_stores_status_and_effective_date(client, vector_store):
    response = upload(
        client,
        "fertiliser_subsidy_circular_2026.pdf",
        "policy",
        status="current",
        effective_from="2026-10-01",
    )

    assert response.status_code == 201

    body = response.json()
    assert body["status"] == "current"
    assert body["effective_from"] == "2026-10-01"

    chunks = list(vector_store.store.values())
    assert chunks

    for chunk in chunks:
        assert chunk["metadata"]["status"] == "current"
        assert chunk["metadata"]["effective_from"] == "2026-10-01"
        assert chunk["metadata"]["doc_id"] == body["doc_id"]
        
def test_current_scope_returns_only_current_documents(client, vector_store):
    current = upload_document(
        client,
        SAMPLES / "fertiliser_subsidy_circular_2026.pdf",
        "policy",
        "current",
        "2026-10-01",
    )
    old = upload_document(
        client,
        OLD_DOCUMENTS / "fertiliser_subsidy_circular_2025_OLD.pdf",
        "policy",
        "old",
        "2025-10-01",
    )

    assert current.status_code == 201
    assert old.status_code == 201

    results = search_chunks(
        vector_store, "fertiliser subsidy eligibility", 10,
        document_scope="current",
    )

    assert results
    assert all(doc.metadata["status"] == "current" for doc, _ in results)


def test_historical_scope_returns_only_old_documents(client, vector_store):
    upload_document(
        client,
        SAMPLES / "fertiliser_subsidy_circular_2026.pdf",
        "policy",
        "current",
        "2026-10-01",
    )
    upload_document(
        client,
        OLD_DOCUMENTS / "fertiliser_subsidy_circular_2025_OLD.pdf",
        "policy",
        "old",
        "2025-10-01",
    )

    results = search_chunks(
        vector_store, "fertiliser subsidy eligibility", 10,
        document_scope="historical",
    )

    assert results
    assert all(doc.metadata["status"] == "old" for doc, _ in results)


def test_all_scope_returns_both_document_versions(client, vector_store):
    upload_document(
        client,
        SAMPLES / "fertiliser_subsidy_circular_2026.pdf",
        "policy",
        "current",
        "2026-10-01",
    )
    upload_document(
        client,
        OLD_DOCUMENTS / "fertiliser_subsidy_circular_2025_OLD.pdf",
        "policy",
        "old",
        "2025-10-01",
    )

    results = search_chunks(
        vector_store, "fertiliser subsidy eligibility", 10,
        document_scope="all",
    )

    statuses = {doc.metadata["status"] for doc, _ in results}

    assert statuses == {"current", "old"}