import math
import re
from collections import Counter
import faiss
from app.embeddings import embed_query
from app.pdf_loader import load_pdf
from app.chunker import chunk_documents
from app.retriever import build_index


def tokenize(text):
    return re.findall(r'\w+', text.casefold())


def bm25_scores(texts, question, k1=1.5, b=0.75):
    tokens = [tokenize(text) for text in texts]
    frequencies = [Counter(words) for words in tokens]
    count = len(tokens)
    if not count:
        return []
    avg_length = sum(map(len, tokens)) / count or 1
    query_terms = set(tokenize(question))
    scores = []

    for words, tf in zip(tokens, frequencies):
        score = 0.0
        for term in query_terms:
            frequency = tf[term]
            if not frequency:
                continue
            df = sum(term in f for f in frequencies)
            idf = math.log(1 + (count - df + 0.5) / (df + 0.5))
            denominator = frequency + k1 * (1 - b + b * len(words) / avg_length)
            score += idf * frequency * (k1 + 1) / denominator
        scores.append(score)
    return scores


def hybrid_retrieve(documents, question, k=8):
    # documents: (document_id, FAISS index, chunks)
    pool = max(20, k * 3)
    lookup = {}
    dense = {}
    query = embed_query(question)
    faiss.normalize_L2(query)

    for doc_id, index, chunks in documents:
        for i, chunk in enumerate(chunks):
            lookup[(doc_id, i)] = dict(chunk, document_id=doc_id)
        if chunks:
            scores, indices = index.search(query, min(pool, len(chunks)))
            for score, i in zip(scores[0], indices[0]):
                if i >= 0:
                    dense[(doc_id, int(i))] = float(score)

    keys = list(lookup)
    lexical = dict(zip(keys, bm25_scores(
        [lookup[key]['text'] for key in keys], question
    )))
    dense_rank = sorted(dense, key=dense.get, reverse=True)[:pool]
    lexical_rank = sorted(
        (key for key in keys if lexical[key] > 0),
        key=lexical.get, reverse=True
    )[:pool]

    fused = {}
    for ranking in [dense_rank, lexical_rank]:
        for rank, key in enumerate(ranking, 1):
            fused[key] = fused.get(key, 0) + 1 / (60 + rank)

    ranked = sorted(fused, key=fused.get, reverse=True)[:k]
    return [dict(
        lookup[key],
        score=float(fused[key] * 61 / 2),
        score_type='hybrid_rrf',
        dense_score=dense.get(key),
        keyword_score=lexical[key]
    ) for key in ranked]


if __name__ == '__main__':
    documents = []
    for name in ['employee_handbook.pdf', 'benefits_policy.pdf']:
        chunks = chunk_documents(load_pdf('data/' + name))
        documents.append((name, build_index(chunks), chunks))

    results = hybrid_retrieve(documents, 'annual training allowance', k=3)
    for r in results:
        print(r['source'], 'Page', r['page'],
              'Hybrid score:', round(r['score'], 3))