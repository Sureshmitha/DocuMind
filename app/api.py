from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from time import perf_counter
from urllib.parse import quote
from typing import Literal

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from app.pdf_loader import load_pdf
from app.chunker import chunk_documents
from app.retriever import build_index, retrieve
from app.rag import answer_from_sources
from app.hybrid import hybrid_retrieve
from app import storage
from app.conversation import rewrite_question

app = FastAPI(title='DocuMind RAG API', version='3.0.0')
store = storage.load_documents()


class Question(BaseModel):
    document_id: str | None = None
    document_ids: list[str] = Field(default_factory=list, max_length=10)
    question: str = Field(min_length=1, max_length=1000)
    retrieval_mode: Literal['semantic', 'hybrid'] = 'semantic'
    previous_question: str | None = Field(default=None, max_length=1000)


@app.get('/health')
def health():
    return {'status': 'healthy'}


@app.get('/documents')
def list_documents():
    return {'documents': [doc['metadata'] for doc in store.values()]}


@app.post('/documents')
def upload_document(file: UploadFile = File(...)):
    filename = Path(file.filename or 'document.pdf').name
    if not filename.lower().endswith('.pdf'):
        raise HTTPException(400, 'Only PDF files are supported')

    content = file.file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(413, 'PDF must be under 10 MB')

    if any(content == doc['pdf'] for doc in store.values()):
        raise HTTPException(409, 'This PDF is already in your library')

    if any(filename.casefold() == doc['metadata']['filename'].casefold()
           for doc in store.values()):
        raise HTTPException(409, 'A PDF with this filename already exists. Rename it or remove the old version.')

    if len(store) >= 10:
        raise HTTPException(400, 'Maximum 10 documents. Remove one first.')

    try:
        with TemporaryDirectory() as folder:
            path = Path(folder) / filename
            path.write_bytes(content)
            docs = load_pdf(path)
    except Exception:
        raise HTTPException(400, 'Unable to read PDF')

    chunks = chunk_documents(docs)
    if not chunks:
        raise HTTPException(400, 'No readable text found')

    document_id = str(uuid4())
    metadata = {
        'document_id': document_id,
        'filename': filename,
        'pages': len(docs),
        'chunks': len(chunks)
    }
    new_doc = {
        'metadata': metadata,
        'chunks': chunks,
        'index': build_index(chunks),
        'pdf': content
    }
    try:
        storage.save_document(document_id, new_doc)
    except Exception:
        raise HTTPException(500, 'Unable to save document locally')
    store[document_id] = new_doc
    return metadata


@app.get('/documents/{document_id}/pdf')
def preview_pdf(document_id: str):
    doc = store.get(document_id)
    if not doc:
        raise HTTPException(404, 'Document not found')
    name = quote(doc['metadata']['filename'], safe='')
    return Response(
        content=doc['pdf'],
        media_type='application/pdf',
        headers={'Content-Disposition': "inline; filename*=UTF-8''" + name}
    )


@app.delete('/documents/{document_id}')
def remove_document(document_id: str):
    if document_id not in store:
        raise HTTPException(404, 'Document not found')
    try:
        storage.delete_document(document_id)
    except Exception:
        raise HTTPException(500, 'Unable to remove stored document')
    del store[document_id]
    return {'status': 'removed'}


@app.post('/ask')
def ask(request: Question):
    start = perf_counter()
    ids = list(dict.fromkeys(request.document_ids or (
        [request.document_id] if request.document_id else []
    )))
    if not ids:
        raise HTTPException(400, 'Select at least one document')
    if any(doc_id not in store for doc_id in ids):
        raise HTTPException(404, 'Document not found. Re-index it.')

    search_question = request.question
    rewrite_status = 'not_requested'
    if request.previous_question:
        try:
            search_question = rewrite_question(request.question, request.previous_question)
            rewrite_status = 'rewritten' if search_question != request.question else 'unchanged'
        except Exception:
            rewrite_status = 'failed'

    if request.retrieval_mode == 'hybrid':
        documents = [
            (doc_id, store[doc_id]['index'], store[doc_id]['chunks'])
            for doc_id in ids
        ]
        results = hybrid_retrieve(documents, search_question, k=3 if len(ids) == 1 else 12)
    else:
        candidates = []
        best_per_doc = []

        for doc_id in ids:
            doc = store[doc_id]
            passages = retrieve(
                doc['index'], doc['chunks'], search_question, k=3
            )
            tagged = [dict(p, document_id=doc_id) for p in passages]
            if tagged:
                best_per_doc.append(tagged[0])
                candidates.extend(tagged[1:])

        candidates.sort(key=lambda p: p['score'], reverse=True)
        limit = 3 if len(ids) == 1 else 12
        results = best_per_doc + candidates[:max(0, limit - len(best_per_doc))]
        results.sort(key=lambda p: p['score'], reverse=True)

    try:
        answer = answer_from_sources(search_question, results)
    except Exception:
        raise HTTPException(502, 'LLM request failed')

    return {
        'answer': answer,
        'sources': results,
        'elapsed_ms': round((perf_counter() - start) * 1000),
        'retrieval_mode': request.retrieval_mode,
        'resolved_question': search_question,
        'rewrite_status': rewrite_status
    }

@app.get('/evaluation')
def evaluation():
    import json
    path = Path('data/evaluation_results.json')
    if not path.exists():
        raise HTTPException(404, 'Run python -m app.evaluate first')
    return json.loads(path.read_text(encoding='utf-8'))