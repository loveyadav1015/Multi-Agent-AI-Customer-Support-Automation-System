# Multi-Agent AI Customer Support Automation System

An automated customer support ticket-handling system powered by AI agents, semantic search, Retrieval-Augmented Generation (RAG), a FAISS vector database, and a FastAPI backend.

---

## Quick Start

### 1. Build the Vector Database (Run Once Initially)

Load all support tickets, convert them into embeddings, and store the vectors inside the FAISS index (`vector_store/faiss_index/`):

```bash
python vector_store/build_vector_store.py
```

### 2. Start the Backend Server

Always run the backend first:

```bash
uvicorn api.main:app --reload
```

### 3. Launch the Frontend

Open `frontend/index.html` in your browser to submit tickets and view the analysis.

---

## Architecture & Full Project Flow

```text
Customer Ticket
       ↓
FastAPI Backend (api/main.py)
       ↓
Master Agent (agents/master_agent.py)
       ├── Summarizer Agent
       ├── Routing Agent
       ├── Prediction Agent
       ├── RAG Retrieval Agent
       └── Response Agent
               ↓
Final AI Response
```

---

## Step-by-Step Workflow

### 1. User Sends Ticket

Example input:

```text
payment ssl issue
```

This request is sent to `api/main.py` via the endpoint:

```http
POST /analyze-ticket
```

### 2. API Calls Master Agent

Inside `api/main.py`, the backend invokes:

```python
master_agent(ticket)
```

### 3. Master Agent Orchestrates Everything

- **File:** `agents/master_agent.py`
- **Role:** The main coordinator of the system that orchestrates all agents sequentially.

### 4. Summarizer Agent

- **File:** `agents/summarizer_agent.py`
- **Role:** Reads a long ticket and produces a concise summary.

Example:

```text
"software update failing..." -> "Software installation issue"
```

### 5. Routing Agent

- **File:** `agents/routing_agent.py`
- **Role:** Determines the appropriate department for the ticket.

Example:

```text
payment issue -> Security / Payment Team
```

### 6. Prediction Agent

- **File:** `agents/prediction_agent.py`
- **Role:** Estimates the resolution time for the ticket.

Example:

```text
Estimated Resolution: 3 Hours
```

### 7. RAG Retrieval Agent

- **Files:** `rag/retriever.py`, `rag/vector_store.py`, `rag/embeddings.py`
- **Role:** Provides historical memory and context by:
  1. Converting the incoming ticket into embeddings.
  2. Searching the FAISS vector database.
  3. Retrieving similar historical tickets.

Example:

```text
payment ssl issue -> retrieves old payment SSL failure tickets
```

### 8. Response Agent

- **File:** `agents/response_agent.py`
- **Role:** Generates the final AI support response.

Example:

```text
Verify SSL certificate and TLS configuration.
```

### 9. Final API Response

All agent outputs are combined into a JSON payload:

```json
{
  "summary": "...",
  "department": "...",
  "prediction": "...",
  "similar_tickets": [...],
  "ai_response": "..."
}
```

---

## Vector Database

- **Builder Script:** `vector_store/build_vector_store.py`
- **Generated Index:** `vector_store/faiss_index/`

This script loads all support tickets, converts them into vector embeddings, and persists them in a local FAISS index. You only need to run it once initially (or whenever the knowledge base changes).

---

## Project Structure

### `agents/`

Contains all AI agents.

| File | Purpose |
| :--- | :--- |
| `master_agent.py` | Controls and orchestrates all agents |
| `summarizer_agent.py` | Summarizes incoming tickets |
| `routing_agent.py` | Routes tickets to the right department |
| `prediction_agent.py` | Predicts estimated resolution time |
| `response_agent.py` | Generates the final AI response |
| `rag_agents.py` | Tests RAG retrieval |

### `rag/`

Contains the RAG pipeline.

| File | Purpose |
| :--- | :--- |
| `embeddings.py` | Embedding model configuration |
| `retriever.py` | Searches for similar historical tickets |
| `vector_store.py` | Loads the FAISS database |

### `vector_store/`

Contains vector database creation logic.

| File | Purpose |
| :--- | :--- |
| `build_vector_store.py` | Creates the FAISS vector database |

### `data/tickets/`

Contains historical support ticket documents used as the AI knowledge base.

### `api/`

Contains the FastAPI backend.

| File | Purpose |
| :--- | :--- |
| `main.py` | FastAPI application and API endpoints |

### `frontend/`

Contains the web interface (`index.html`, `style.css`, `script.js`).
