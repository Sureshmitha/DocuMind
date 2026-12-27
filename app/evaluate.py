import json
from pathlib import Path
from time import perf_counter
from statistics import mean
from datetime import datetime, timezone
from app.pdf_loader import load_pdf
from app.chunker import chunk_documents
from app.retriever import build_index, retrieve

TEST_CASES = [
    ('How many sick leave days?', [('employee_handbook.pdf', 1)]),
    ('Who approves leave requests?', [('employee_handbook.pdf', 1)]),
    ('What are the office hours?', [('employee_handbook.pdf', 2)]),
    ('How often can employees work remotely?', [('employee_handbook.pdf', 2)]),
    ('What is required to reset a password?', [('employee_handbook.pdf', 3)]),
    ('Who handles technical issues?', [('employee_handbook.pdf', 3)]),
    ('What is the annual training allowance?', [('benefits_policy.pdf', 1)]),
    ('Do employees receive health insurance?', [('benefits_policy.pdf', 1)]),
    ('How many sick leave days and what training allowance?',
     [('employee_handbook.pdf', 1), ('benefits_policy.pdf', 1)])
]


def evaluate():
    documents = []
    for name in ['employee_handbook.pdf', 'benefits_policy.pdf']:
        chunks = chunk_documents(load_pdf(Path('data') / name))
        documents.append((build_index(chunks), chunks))

    rows = []
    for question, expected in TEST_CASES:
        start = perf_counter()
        candidates = []
        for index, chunks in documents:
            candidates.extend(retrieve(index, chunks, question, k=3))
        candidates.sort(key=lambda p: p['score'], reverse=True)
        top = candidates[:3]
        elapsed = (perf_counter() - start) * 1000

        actual = [(p['source'], p['page']) for p in top]
        relevant = set(expected)
        recall = len(set(actual) & relevant) / len(relevant)
        rank = next((i for i, p in enumerate(actual, 1)
                     if p in relevant), None)

        rows.append({
            'question': question,
            'expected': [f'{f}, page {p}' for f, p in expected],
            'retrieved': [f'{f}, page {p}' for f, p in actual],
            'recall_at_3': recall,
            'reciprocal_rank': 1 / rank if rank else 0,
            'hit_at_1': int(bool(actual) and actual[0] in relevant),
            'time_ms': round(elapsed, 2),
            'passed': recall == 1
        })

    report = {
        'evaluated_at': datetime.now(timezone.utc).isoformat(),
        'questions': len(rows),
        'passed': sum(r['passed'] for r in rows),
        'hit_at_1': round(mean(r['hit_at_1'] for r in rows), 4),
        'recall_at_3': round(mean(r['recall_at_3'] for r in rows), 4),
        'mrr_at_3': round(mean(r['reciprocal_rank'] for r in rows), 4),
        'avg_retrieval_ms': round(mean(r['time_ms'] for r in rows), 2),
        'cases': rows
    }

    Path('data/evaluation_results.json').write_text(
        json.dumps(report, indent=2), encoding='utf-8'
    )
    print(json.dumps({k: v for k, v in report.items() if k != 'cases'}, indent=2))


if __name__ == '__main__':
    evaluate()