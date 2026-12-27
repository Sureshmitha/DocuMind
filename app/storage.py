import json
import logging
import shutil
import tempfile
from pathlib import Path
from uuid import UUID
import faiss

STORE_DIR = Path(__file__).resolve().parents[1] / '.documind'


def document_path(document_id):
    # Only valid UUIDs can be used as storage paths.
    return STORE_DIR / str(UUID(document_id))


def save_document(document_id, doc):
    STORE_DIR.mkdir(parents=True, exist_ok=True)
    target = document_path(document_id)
    temp = Path(tempfile.mkdtemp(prefix='.tmp-', dir=STORE_DIR))

    try:
        (temp / 'metadata.json').write_text(
            json.dumps(doc['metadata'], indent=2), encoding='utf-8'
        )
        (temp / 'chunks.json').write_text(
            json.dumps(doc['chunks']), encoding='utf-8'
        )
        (temp / 'source.pdf').write_bytes(doc['pdf'])
        faiss.write_index(doc['index'], str(temp / 'index.faiss'))
        temp.rename(target)
    except Exception:
        shutil.rmtree(temp, ignore_errors=True)
        raise


def load_documents():
    result = {}
    if not STORE_DIR.exists():
        return result

    for folder in STORE_DIR.iterdir():
        if not folder.is_dir() or folder.name.startswith('.'):
            continue
        try:
            doc_id = str(UUID(folder.name))
            metadata = json.loads((folder / 'metadata.json').read_text(encoding='utf-8'))
            chunks = json.loads((folder / 'chunks.json').read_text(encoding='utf-8'))
            index = faiss.read_index(str(folder / 'index.faiss'))
            if metadata['document_id'] != doc_id or index.ntotal != len(chunks):
                raise ValueError('Inconsistent document index')
            result[doc_id] = {
                'metadata': metadata,
                'chunks': chunks,
                'index': index,
                'pdf': (folder / 'source.pdf').read_bytes()
            }
        except Exception as exc:
            logging.warning('Could not load document %s: %s', folder.name, exc)
    return result


def delete_document(document_id):
    target = document_path(document_id)
    if target.exists():
        shutil.rmtree(target)