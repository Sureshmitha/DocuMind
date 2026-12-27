from functools import lru_cache
import numpy as np
from fastembed import TextEmbedding
from app.pdf_loader import load_pdf
from app.chunker import chunk_documents


@lru_cache(maxsize=1)
def get_model():
    return TextEmbedding(
        model_name="BAAI/bge-small-en-v1.5"
    )


def embed_documents(texts):
    return np.array(
        list(get_model().passage_embed(texts)),
        dtype="float32"
    )


def embed_query(question):
    return np.array(
        list(get_model().query_embed(question)),
        dtype="float32"
    )


if __name__ == "__main__":
    docs = load_pdf("data/employee_handbook.pdf")
    chunks = chunk_documents(docs)
    vectors = embed_documents([c['text'] for c in chunks])
    print("Embedding shape:", vectors.shape)