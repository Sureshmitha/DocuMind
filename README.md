# DocuMind | Intelligent Document Assistant

**An advanced full-stack Retrieval-Augmented Generation (RAG) application for document intelligence, grounded question answering, and retrieval evaluation.**

DocuMind enables users to upload multiple PDF documents, search their contents using semantic or hybrid retrieval, and receive AI-generated answers supported by page-level citations. The application combines a Python-based RAG backend with an interactive React workspace, persistent vector storage, conversational query rewriting, and an evaluation dashboard.

---

## Problem Statement

Traditional document search depends heavily on exact keywords and requires users to manually navigate lengthy PDFs. General-purpose language models can answer questions fluently, but may produce information that is unsupported by the user's documents.

DocuMind addresses these challenges through a retrieval-first approach: relevant document passages are identified before answer generation, giving users access to traceable source evidence and enabling them to verify responses against the original PDFs.

## Project Objectives

- Extract and organize knowledge from multiple PDF documents.
- Combine semantic similarity and keyword relevance for flexible retrieval.
- Generate context-aware answers supported by document evidence.
- Reduce unsupported answers through grounded prompting and abstention.
- Preserve indexed documents and vectors across application restarts.
- Provide measurable retrieval performance and a reproducible testing workflow.

## Core Features

| Feature | Description |
|---|---|
| Multi-document workspace | Upload, index, select, search and remove multiple PDF documents. |
| Semantic retrieval | Retrieve passages by meaning using BGE embeddings and a FAISS vector index. |
| Hybrid retrieval | Combine semantic search with BM25 keyword ranking through Reciprocal Rank Fusion (RRF). |
| Grounded answers | Generate answers using Gemini and retrieved document evidence, with filename and page citations. |
| Query rewriting | Resolve ambiguous conversational follow-ups using the previous question when follow-up mode is enabled. |
| PDF preview | Open original documents and navigate to cited pages for verification. |
| Persistent storage | Save original PDFs, chunk metadata and FAISS indexes locally without re-indexing after every restart. |
| Duplicate prevention | Reject identical PDFs and conflicting filenames to keep the document library consistent. |
| Conversation history | Store and revisit conversations in the browser. |
| Export | Download questions, answers and retrieved citations as a text file. |
| Evaluation dashboard | Visualize retrieval metrics, latency and individual benchmark results. |
| Automated testing | Test backend behavior with pytest, mocked model calls and isolated temporary storage. |

---

## System Architecture

```mermaid
flowchart TD
    U[User] --> R[React Document Workspace]
    R --> A[FastAPI REST API]

    A --> P[PDF Extraction]
    P --> C[Text Chunking]
    C --> E[BGE Embeddings]
    E --> F[FAISS Vector Index]

    C --> S[Persistent Document Storage]
    F --> S

    A --> Q[User Question]
    Q --> W[Optional Conversational Query Rewriting]
    W --> D[Semantic Retrieval]
    W --> B[BM25 Keyword Retrieval]
    F --> D
    S --> B

    D --> X[Retrieved Evidence]
    D --> H[Reciprocal Rank Fusion]
    B --> H
    H --> X
    X --> G[Gemini LLM]
    G --> Y[Grounded Answer + Citations]
    Y --> R

    V[Retrieval Benchmark] --> T[Evaluation Dashboard]
    T --> R
```

### How the RAG Pipeline Works

1. **Document ingestion:** Uploaded PDFs are validated, checked for duplicates and parsed into page-level text.
2. **Chunking:** Extracted text is divided into overlapping passages while retaining the source filename and page number.
3. **Embedding generation:** A lightweight BGE embedding model converts passages into 384-dimensional vectors.
4. **Vector indexing:** Normalized vectors are stored in a FAISS index for similarity-based retrieval.
5. **Hybrid search:** Users can combine FAISS semantic results with BM25 keyword results using Reciprocal Rank Fusion.
6. **Query rewriting:** Optional follow-up mode converts ambiguous questions into standalone retrieval queries.
7. **Grounded generation:** Relevant passages are supplied to Gemini, which is instructed to answer from the evidence and cite the source.
8. **Evidence verification:** Retrieved passages and PDF preview links are displayed alongside the generated response.

### Why Hybrid Retrieval?

Semantic search can identify conceptually related passages even when the wording differs. BM25 can help identify specific terminology, identifiers and exact keyword matches.

Reciprocal Rank Fusion combines the two ranked result lists. This allows the system to support both retrieval strategies without treating their raw similarity scores as directly comparable.

Hybrid scores represent ranking relevance, not the probability that an answer is correct.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.11, JavaScript |
| Frontend | React, Vite, CSS, Lucide React |
| Backend | FastAPI, Uvicorn, Pydantic |
| PDF processing | PyPDF, ReportLab |
| Embedding model | BAAI/bge-small-en-v1.5 via FastEmbed |
| Vector database/index | FAISS |
| Keyword retrieval | BM25 |
| Rank fusion | Reciprocal Rank Fusion |
| Large language model | Google Gemini API |
| Persistence | Local PDF files, JSON metadata, FAISS index files |
| Evaluation | Python-based retrieval benchmark |
| Testing | pytest, FastAPI TestClient |
| Version control | Git and GitHub |

---

## Project Structure

```text
DocuMind/
├── app/
│   ├── api.py             # FastAPI REST endpoints
│   ├── pdf_loader.py       # Extract page-level PDF text
│   ├── chunker.py          # Document chunking
│   ├── embeddings.py       # Generate BGE vectors
│   ├── retriever.py        # FAISS semantic retrieval
│   ├── hybrid.py           # BM25 and reciprocal rank fusion
│   ├── rag.py              # Grounded Gemini answer generation
│   ├── conversation.py     # Follow-up query rewriting
│   ├── storage.py          # Persistent document/index storage
│   └── evaluate.py         # Retrieval benchmark
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Document workspace
│   │   ├── Evaluation.jsx   # Evaluation dashboard
│   │   ├── index.css        # Application styling
│   │   └── assets/
│   │       └── Evaluation.css
│   ├── package.json
│   └── vite.config.js
├── tests/
│   └── test_api.py          # Automated API tests
├── data/
│   ├── employee_handbook.pdf
│   ├── benefits_policy.pdf
│   └── evaluation_results.json
├── create_sample.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

The generated local document store, `.documind/`, is excluded from version control.

---

## API Reference

The FastAPI backend provides these REST endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Check backend availability |
| GET | /documents | List indexed documents |
| POST | /documents | Upload and index a PDF |
| GET | /documents/{document_id}/pdf | Preview the original PDF |
| DELETE | /documents/{document_id} | Remove a document and its local index |
| POST | /ask | Query selected documents with semantic or hybrid retrieval |
| GET | /evaluation | Retrieve saved benchmark results |

### Example Question Request

Replace the example IDs with document identifiers returned by the upload endpoint.

```json
{
  "document_ids": ["document-id-1", "document-id-2"],
  "question": "How many sick leave days are provided, and what is the annual training allowance?",
  "retrieval_mode": "hybrid"
}
```

The response contains the generated answer, retrieved passages, source document IDs, page numbers, elapsed response time, retrieval mode and resolved search query.

Interactive API documentation is available locally at:

http://127.0.0.1:8000/docs

---

## Retrieval Evaluation

The project includes a reproducible benchmark containing nine questions over two synthetic employee-policy PDFs.

| Metric | Observed Result | Interpretation |
|---|---:|---|
| Benchmark cases passed | 9/9 | All expected evidence appeared in the top three results |
| Hit@1 | 100% | The first result contained relevant evidence |
| Recall@3 | 100% | All required evidence was retrieved within the top three |
| MRR@3 | 1.00 | Relevant evidence consistently ranked first |
| Average retrieval latency | 11.67 ms | Average local retrieval time on the development machine |

These are measured results from a small **semantic retrieval benchmark**, not a claim of universal answer accuracy, hybrid superiority or production performance. Retrieval latency excludes LLM answer generation and may vary across hardware.

### Automated Testing

The API test suite covers:

- Health endpoint
- Duplicate PDF detection
- Multiple-document retrieval
- Hybrid search
- Persistent index and document loading
- PDF preview and removal
- Unknown document handling
- Invalid file rejection
- Conversational query rewriting

External model calls are mocked during automated API tests to make the suite reproducible without consuming Gemini requests. Separate manual tests verify real Gemini-generated answers and citations.

---

## Installation and Setup

### Prerequisites

- Python 3.11
- Node.js and npm
- Git
- A Google Gemini API key
- Internet access for the initial embedding model download and Gemini requests

### 1. Clone the Repository

```powershell
git clone https://github.com/Sureshmitha/DocuMind.git
cd DocuMind
```

### 2. Configure the Python Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Configure the Gemini API

```powershell
Copy-Item .env.example .env
```

Open the local `.env` file and enter your Gemini API key and supported model name:

```dotenv
GEMINI_API_KEY=your_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never commit a real API key.

### 4. Start the Backend

```powershell
python -m uvicorn app.api:app --reload
```

Backend URL: http://127.0.0.1:8000

### 5. Start the Frontend

Open a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Application URL: http://localhost:5173

Keep both terminals running.

### 6. Run Tests and Evaluation

From the main project directory:

```powershell
python -m pytest -q
python -m app.evaluate
```

The evaluation script writes results to `data/evaluation_results.json`, which the dashboard displays.

---

## Example Use Cases

### Human Resources Document Assistant

Ask questions about employee leave, work policies, benefits, and IT procedures.

### Multi-Document Research

Compare details across several uploaded PDF documents and retrieve citations from different sources.

### Knowledge-Based Question Answering

Locate relevant information in manuals, guidelines, research materials and documentation.

### Conversational Search

Ask an initial question and use follow-up mode for questions such as “Who approves them?” without repeating the full earlier question.

### Example Interaction

**Question:** How many sick leave days do employees receive, and what is their annual training allowance?

**Answer:** Employees receive 10 sick leave days and an annual training allowance of INR 10,000, citing the employee handbook and benefits policy.

**Unsupported question:** What is the CEO's salary?

**Expected behavior:** The assistant indicates the information could not be found in the provided documents.

---

## Security, Privacy and Limitations

- This is a locally running portfolio and learning project, not a production multi-tenant application.
- It does not implement authentication, role-based permissions or encrypted document storage.
- Use only public or synthetic PDFs. Retrieved passages are sent to the Gemini API.
- Uploaded PDFs, chunks and FAISS indexes remain in the local `.documind/` directory.
- Chat history is saved locally in browser storage and can be cleared.
- The API key, virtual environment and local document store are excluded from Git.
- Follow-up mode may require an additional Gemini request.
- AI-generated answers can still be incorrect. Users should verify claims against cited sources.

## Future Enhancements

- Larger and more diverse retrieval evaluation datasets
- Hybrid-versus-semantic performance comparison
- Document-level authentication and access control
- OCR support for scanned PDFs
- Cross-encoder reranking
- Containerized deployment and CI/CD
- Production-grade vector database integration

## Learning Outcomes

Through DocuMind, I gained practical experience in:

- Designing an end-to-end RAG pipeline
- Working with embeddings and vector similarity search
- Implementing BM25 and rank fusion
- Building FastAPI services and a React interface
- Integrating an external LLM API
- Managing persistent local indexes and document metadata
- Evaluating retrieval quality and latency
- Writing automated backend tests and debugging frontend/backend integration

## Author

**Devu Sureshmitha**  
B.Tech in Artificial Intelligence & Data Science

