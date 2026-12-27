import faiss
from app.embeddings import embed_documents, embed_query
from app.pdf_loader import load_pdf
from app.chunker import chunk_documents


def build_index(chunks):
    if not chunks:
        raise ValueError("No document chunks found")
    vectors = embed_documents([c['text'] for c in chunks])
    faiss.normalize_L2(vectors)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    return index


def retrieve(index, chunks, question, k=3):
    query = embed_query(question)
    faiss.normalize_L2(query)
    scores, ids = index.search(query, min(k, len(chunks)))

    return [
        {**chunks[i], "score": float(score)}
        for i, score in zip(ids[0], scores[0])
        if i >= 0
    ]


if __name__ == "__main__":
    docs = load_pdf("data/employee_handbook.pdf")
    chunks = chunk_documents(docs)
    index = build_index(chunks)

    results = retrieve(index, chunks, "How many annual leave days do employees get?")

    for result in results:
        print(f"\nPage {result['page']} | Score: {result['score']:.3f}")
        print(result['text'])