import pytest
import faiss
import numpy as np
from pathlib import Path
from fastapi.testclient import TestClient
import app.api as api_module
import app.hybrid as hybrid_module
from app import storage


def fake_index(chunks):
    vectors = np.ones((len(chunks), 3), dtype=np.float32)
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(3)
    index.add(vectors)
    return index


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, 'STORE_DIR', tmp_path / 'test_store')
    api_module.store.clear()
    monkeypatch.setattr(api_module, 'build_index', fake_index)
    monkeypatch.setattr(api_module, 'retrieve', lambda index, chunks, question, k=3:
                        [dict(c, score=0.9) for c in chunks[:k]])
    monkeypatch.setattr(hybrid_module, 'embed_query',
                        lambda question: np.ones((1, 3), dtype=np.float32))
    monkeypatch.setattr(api_module, 'answer_from_sources',
                        lambda question, sources: 'Test answer')
    yield TestClient(api_module.app)
    api_module.store.clear()


def upload(client, filename):
    return client.post('/documents', files={
        'file': (filename, Path('data', filename).read_bytes(), 'application/pdf')
    })


def test_health(client):
    assert client.get('/health').json()['status'] == 'healthy'


def test_duplicate_pdf(client):
    assert upload(client, 'employee_handbook.pdf').status_code == 200
    assert upload(client, 'employee_handbook.pdf').status_code == 409
    assert len(client.get('/documents').json()['documents']) == 1


def test_multi_document_search(client):
    ids = [upload(client, name).json()['document_id'] for name in
           ['employee_handbook.pdf', 'benefits_policy.pdf']]
    response = client.post('/ask', json={
        'document_ids': ids, 'question': 'Compare policies'
    })
    assert response.status_code == 200
    assert {s['document_id'] for s in response.json()['sources']} == set(ids)


def test_hybrid_search(client):
    doc = upload(client, 'benefits_policy.pdf').json()
    response = client.post('/ask', json={
        'document_id': doc['document_id'],
        'question': 'Training allowance', 'retrieval_mode': 'hybrid'
    })
    assert response.status_code == 200
    assert response.json()['retrieval_mode'] == 'hybrid'
    assert all(s['score_type'] == 'hybrid_rrf' for s in response.json()['sources'])


def test_persistence(client):
    doc = upload(client, 'employee_handbook.pdf').json()
    loaded = storage.load_documents()[doc['document_id']]
    assert loaded['metadata'] == doc
    assert loaded['index'].ntotal == len(loaded['chunks'])
    assert loaded['pdf'] == Path('data/employee_handbook.pdf').read_bytes()


def test_preview_and_remove(client):
    doc = upload(client, 'employee_handbook.pdf').json()
    url = '/documents/' + doc['document_id']
    assert client.get(url + '/pdf').status_code == 200
    assert client.delete(url).status_code == 200
    assert client.get(url + '/pdf').status_code == 404
    assert doc['document_id'] not in storage.load_documents()


def test_missing_document(client):
    response = client.post('/ask', json={
        'document_id': 'missing', 'question': 'Test question'
    })
    assert response.status_code == 404


def test_invalid_file(client):
    response = client.post('/documents', files={
        'file': ('test.txt', b'not a PDF', 'text/plain')
    })
    assert response.status_code == 400


def test_conversational_followup(client, monkeypatch):
    doc = upload(client, 'employee_handbook.pdf').json()
    monkeypatch.setattr(api_module, 'rewrite_question',
        lambda question, previous: 'Who approves annual leave requests?')
    response = client.post('/ask', json={
        'document_id': doc['document_id'],
        'question': 'Who approves them?',
        'previous_question': 'How many annual leave days?',
        'retrieval_mode': 'hybrid'
    })
    assert response.status_code == 200
    assert response.json()['rewrite_status'] == 'rewritten'
    assert response.json()['resolved_question'] == 'Who approves annual leave requests?'