from app.pdf_loader import load_pdf


def chunk_documents(documents, chunk_size=80, overlap=15):
    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid overlap")

    chunks = []
    for doc in documents:
        words = doc['text'].split()
        start = 0

        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunks.append({
                "source": doc['source'],
                "page": doc['page'],
                "text": " ".join(words[start:end])
            })

            if end == len(words):
                break
            start = end - overlap

    return chunks


if __name__ == "__main__":
    docs = load_pdf("data/employee_handbook.pdf")
    chunks = chunk_documents(docs)
    print(f"Total chunks: {len(chunks)}")
    for chunk in chunks:
        print(chunk)