# OpsCopilot AI Engine (`opscopilot-ai`)

> High-performance Python & LangGraph orchestration service powering adaptive Corrective RAG (CRAG), semantic document ingestion, and multi-tenant vector operations.

---

## 🌟 Overview

`opscopilot-ai` is the dedicated AI microservice of the **OpsCopilot** platform. It orchestrates intelligent document processing, layout-aware vector indexing, and stateful, self-correcting retrieval workflows designed specifically for complex operational policies, SLAs, and enterprise documents.

### Key Capabilities
- **Corrective RAG (CRAG) Pipeline**: Implements self-evaluating RAG using **LangGraph**. Evaluates retrieved chunk relevance, autonomously rewrites vague or underperforming queries, and enforces strict inline citation grounding (`[Ref-N]`).
- **High-Speed Document Ingestion**: Parses multi-column PDFs with **PyMuPDF** (`fitz`), applies semantic recursive chunking with policy header preservation, and generates dense vector embeddings.
- **Tenant-Isolated Vector Store**: Stores and retrieves embeddings via **MongoDB Atlas Vector Search** scoped strictly by `workspace_id`, featuring atomic zero-orphan deletion filters.
- **Stateful Checkpointing**: Uses **MongoDBSaver** (`langgraph-checkpoint-mongodb`) for multi-turn conversational persistence and interruptible human-in-the-loop workflows.

---

## 🏗️ Architecture

```
                                  +------------------------------------+
                                  | OpsCopilot Application Backend     |
                                  | (Express / Bun API Gateway)        |
                                  +-----------------+------------------+
                                                    | HTTP / REST
                                                    v
+---------------------------------------------------------------------------------------------------+
| FASTAPI AI ENGINE (opscopilot-ai)                                                                 |
|                                                                                                   |
|  +---------------------------+   +---------------------------+   +-----------------------------+  |
|  | Document Ingestion Engine |   | Corrective RAG (CRAG)     |   | Checkpoint / State Engine   |  |
|  | - PyMuPDF Text Extraction |   | - Vector Search Retriever |   | - Durable Mongo Checkpointer|  |
|  | - Semantic Text Splitter  |   | - LLM Document Grader     |   | - Thread Session Tracking   |  |
|  | - Metadata Enrichment     |   | - Dynamic Query Rewriter  |   | - Interruptible Workflows   |  |
|  | - Vector Ingestion        |   | - Grounded Synthesizer    |   |                             |  |
|  |                           |   | - Inline Citation Mapper  |   |                             |  |
|  +-------------+-------------+   +-------------+-------------+   +--------------+--------------+  |
|                |                               |                                |                 |
|                +-------------------------------+--------------------------------+                 |
|                                                |                                                  |
+------------------------------------------------v--------------------------------------------------+
                                  +------------------------------------+
                                  | MongoDB Atlas                      |
                                  | - Vector Search (`document_chunks`)|
                                  | - State Checkpoints (`checkpoints`)|
                                  +------------------------------------+
```

### CRAG Flowchart

```mermaid
flowchart TD
    START([User Query]) --> Retrieve[Vector Search: Atlas]
    Retrieve --> Grade[Grade Document Relevance]
    Grade --> CheckQuality{Is Quality Sufficient?}
    
    CheckQuality -- "No & Retries < Max" --> Rewrite[Rewrite Search Query]
    Rewrite --> Retrieve
    
    CheckQuality -- "Yes OR Max Retries Reached" --> Generate[Generate Grounded Answer]
    Generate --> Citations[Format Citations & Metadata]
    Citations --> END([Return Grounded Response])
```

---

## 🛠️ Tech Stack

| Category | Technology |
|---|---|
| **Language** | Python 3.11+ |
| **Framework** | FastAPI, Uvicorn, Pydantic v2 |
| **Agentic Orchestration** | LangGraph, LangChain Core |
| **Checkpointer** | LangGraph Checkpoint MongoDB (`MongoDBSaver`) |
| **Vector Database** | MongoDB Atlas Vector Search |
| **LLM & Embeddings** | Google Gemini (`google-genai`), `gemini-embedding-2`, `gemini-3.5-flash-lite` |
| **Document Processing** | PyMuPDF (`fitz`), `RecursiveCharacterTextSplitter` |

---

## 📂 Project Structure

```text
OpsCopilot-ai/
├── app/
│   ├── api/
│   │   ├── health.py            # Health probe endpoint
│   │   └── v1/
│   │       ├── router.py        # API v1 route aggregator
│   │       ├── ingest.py        # PDF document upload & ingestion endpoint
│   │       └── crag.py          # Corrective RAG invocation endpoint
│   ├── core/
│   │   ├── config.py            # Pydantic environment configuration
│   │   ├── database.py          # MongoDB client connection pool
│   │   └── gemini.py            # Gemini client initialization
│   ├── graphs/
│   │   └── crag/                # LangGraph Corrective RAG workflow
│   │       ├── nodes/           # Retrieve, Grade, Rewrite, Generate, Citations
│   │       ├── edges/           # Conditional routing logic
│   │       ├── prompts/         # Zero-shot grounding & evaluation prompts
│   │       ├── schemas/         # Pydantic structured output models
│   │       ├── state.py         # CRAGState TypedDict
│   │       └── graph.py         # StateGraph compilation with MongoDBSaver
│   ├── pipelines/
│   │   ├── extractor.py         # PyMuPDF PDF extraction & cleaning
│   │   └── chunker.py           # Recursive chunker preserving legal clauses
│   ├── schemas/                 # API request/response schemas
│   ├── services/
│   │   ├── crag_services.py     # Graph invocation & streaming helpers
│   │   └── ingest_services.py   # Document ingestion lifecycle service
│   ├── vectorstore/
│   │   ├── db_client.py         # Atlas vector index client & tenant isolation
│   │   └── embedding.py         # Gemini dense embedding generator
│   └── main.py                  # FastAPI application entrypoint & lifespan
├── requirements.txt
├── pyproject.toml
└── .env.example
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.11+
- A running MongoDB Atlas instance with Vector Search index enabled
- Google Gemini API Key

### Installation

1. **Clone and navigate to repository:**
   ```bash
   git clone https://github.com/<your-username>/OpsCopilot-ai.git
   cd OpsCopilot-ai
   ```

2. **Create and activate virtual environment:**
   ```bash
   # Windows PowerShell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1

   # Linux / macOS
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Environment Variables:**
   ```bash
   cp .env.example .env
   ```
   Fill in your configuration:
   ```env
   GEMINI_API_KEY="your-gemini-api-key"
   MONGODB_URI="mongodb+srv://<username>:<password>@cluster0.mongodb.net/"
   MONGODB_DATABASE="opscopilot_vectors"
   MONGODB_COLLECTION="document_chunks"
   CHECKPOINT_DATABASE="opscopilot_ai"
   EMBEDDING_MODEL="gemini-embedding-2"
   LLM_MODEL="gemini-3.5-flash-lite"
   PORT=8000
   ```

5. **Start Development Server:**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   Interactive OpenAPI docs will be available at `http://localhost:8000/docs`.

---

## 🔗 Related Services
- **[OpsCopilot-app](https://github.com/<your-username>/OpsCopilot-app)**: Monorepo containing the React frontend and Bun/Express application backend.
