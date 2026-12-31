# Multi-Agent AI Customer Support Automation System

An automated customer support ticket-handling system powered by specialized AI agents, semantic search, Retrieval-Augmented Generation (RAG), a local FAISS vector database, a FastAPI backend, and a web frontend.

---

## Overview

When a customer support ticket arrives, the system runs a multi-agent pipeline to:

1. Summarize the ticket into a concise overview.
2. Route the ticket to the appropriate support team.
3. Estimate the expected resolution time based on priority.
4. Retrieve the most similar historical support tickets from a FAISS vector database.
5. Generate an actionable resolution response tailored to the issue.

---

## Tech Stack

- **Backend:** FastAPI, Uvicorn, Pydantic
- **RAG & Embeddings:** LangChain, `langchain-community`, `sentence-transformers/all-MiniLM-L6-v2`, FAISS (`faiss-cpu`)
- **Data Processing:** Pandas, scikit-learn, Tiktoken
- **Frontend:** HTML, CSS, Vanilla JavaScript

---

## Architecture & Full Project Flow

```text
Customer Ticket (Frontend UI / CLI)
       |
       v
FastAPI Backend (api/main.py)  [or CLI: agents/master_agent.py]
       |
       +---> Summarizer Agent (agents/summarizer_agent.py)
       +---> Routing Agent (agents/routing_agent.py)
       +---> Prediction Agent (agents/prediction_agent.py)
       +---> RAG Retrieval (rag/retriever.py -> FAISS)
       +---> Response Agent (agents/response_agent.py)
       |
       v
Combined JSON Analysis / AI Resolution
```

---

## Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Build the Vector Database (Run Once Initially)

Before starting the backend, build the local FAISS index from the historical ticket documents in `data/tickets/`:

```bash
python vector_store/build_vector_store.py
```

This script:
- Loads all `.txt` files from `data/tickets/`
- Splits them into chunks (`chunk_size=500`, `chunk_overlap=50`)
- Generates embeddings using `sentence-transformers/all-MiniLM-L6-v2`
- Saves the vector index locally to `vector_store/faiss_index/`

Re-run this command only if you add or modify ticket documents in `data/tickets/`.

### 3. Start the Backend Server

Always start the FastAPI backend before using the frontend:

```bash
uvicorn api.main:app --reload
```

The API server runs at `http://127.0.0.1:8000` by default.

### 4. Launch the Frontend

Open `http://127.0.0.1:8000` in your web browser (served by the FastAPI backend) to submit support tickets and view the multi-agent analysis.

### Optional: Run via CLI

You can also run the master orchestrator directly in the terminal:

```bash
python -m agents.master_agent
```

---

## API Reference

### `GET /`

Health check endpoint.

**Response:**

```json
{
  "message": "AI Support Backend Running"
}
```

### `POST /analyze-ticket`

Runs the multi-agent pipeline on a submitted support ticket.

**Request Body:**

```json
{
  "ticket": "payment ssl issue"
}
```

**Response:**

```json
{
  "summary": "payment ssl issue",
  "department": "Security / Payment Team",
  "estimated_resolution_time": "Estimated Resolution: 3 Hours",
  "similar_tickets": [
    "..."
  ],
  "ai_resolution": "..."
}
```

**Example Request (`curl`):**

```bash
curl -X POST http://127.0.0.1:8000/analyze-ticket \
  -H "Content-Type: application/json" \
  -d '{"ticket": "payment ssl issue"}'
```

---

## How the Agents Work

| Agent | File | Responsibility |
| :--- | :--- | :--- |
| **Master Agent** | `agents/master_agent.py` | CLI orchestrator that runs all agents sequentially and prints the full analysis. |
| **Summarizer Agent** | `agents/summarizer_agent.py` | Normalizes whitespace and extracts the first two sentences as a short ticket summary. |
| **Routing Agent** | `agents/routing_agent.py` | Routes tickets by keywords to `Security / Payment Team`, `Networking Team`, `Installation Team`, `Cloud Sync Team`, or `General Support`. |
| **Prediction Agent** | `agents/prediction_agent.py` | Estimates resolution time by priority (`critical`: 1 Hour, `high`: 3 Hours, `medium`: 1 Day, default: 2 Days). |
| **RAG Retrieval Agent** | `agents/rag_agents.py` & `rag/retriever.py` | Queries the FAISS vector store (`k=2`) using `all-MiniLM-L6-v2` embeddings to find similar historical tickets. |
| **Response Agent** | `agents/response_agent.py` | Generates recommended troubleshooting actions based on the ticket category and retrieved context. |
| **Action Agent** | `agents/action_agent.py` | Extracts concrete remediation actions (e.g., cache clearing, disabling antivirus, TLS 1.3 upgrade) from ticket text. |

---

## RAG Pipeline & Knowledge Base

- **Embedding Model (`rag/embeddings.py`):** Loads `sentence-transformers/all-MiniLM-L6-v2` via `HuggingFaceEmbeddings`.
- **Vector Store Loader (`rag/vector_store.py`):** Loads the persisted FAISS index from `vector_store/faiss_index/`.
- **Retriever (`rag/retriever.py`):** Exposes `retrieve_similar_tickets(query, k=2)` for similarity search.
- **Knowledge Base (`data/tickets/`):** Contains historical `.txt` support ticket records:
  - `Account Synchronization Bug.txt`
  - `Device Compatibility Error.txt`
  - `Network Connectivity Issue.txt`
  - `Payment Gateway Integration Failure.txt`
  - `Software Installation Failure.txt`
- **Tabular Dataset (`data/Historical_ticket_data.csv`):** Historical ticket dataset for reference and analysis.

---

## Project Structure

```text
Multi-Agent-AI-Customer-Support-Automation-System/
├── agents/
│   ├── __init__.py
│   ├── action_agent.py
│   ├── master_agent.py
│   ├── prediction_agent.py
│   ├── rag_agents.py
│   ├── response_agent.py
│   ├── routing_agent.py
│   └── summarizer_agent.py
├── api/
│   └── main.py
├── data/
│   ├── Historical_ticket_data.csv
│   └── tickets/
│       ├── Account Synchronization Bug.txt
│       ├── Device Compatibility Error.txt
│       ├── Network Connectivity Issue.txt
│       ├── Payment Gateway Integration Failure.txt
│       └── Software Installation Failure.txt
├── frontend/
│   ├── index.html
│   ├── script.js
│   └── style.css
├── rag/
│   ├── __init__.py
│   ├── embeddings.py
│   ├── retriever.py
│   └── vector_store.py
├── vector_store/
│   └── build_vector_store.py
├── .gitignore
├── README.md
└── requirements.txt
```
