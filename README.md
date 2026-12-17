# AgentOps — AI-Powered IT Support and Incident Resolution Agent

An enterprise-grade AI agent system that automates IT support ticket classification, investigation, and resolution with human-in-the-loop approval for sensitive actions.

## Features

- **Multi-Agent Workflow** — LangGraph orchestration of specialized agents:
  - Classification Agent: Categorizes and prioritizes tickets
  - Knowledge Retrieval Agent: RAG-powered search of company documentation
  - Investigation Agent: Identifies root causes using context
  - Resolution Agent: Proposes troubleshooting steps and flags sensitive actions
  - Human Approval Gate: Pauses workflow for IT approver decisions
  - Audit Agent: Records complete decision trail

- **Retrieval-Augmented Generation (RAG)** — ChromaDB + sentence-transformers for knowledge base search

- **Human-in-the-Loop** — LangGraph interrupt/checkpoint for approval workflows

- **Full Audit Trail** — PostgreSQL-backed logging of every agent decision and human action

- **Streamlit Dashboard** — Submit tickets, track progress, approve/reject resolutions

- **FastAPI Backend** — REST API for integration and automation

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Intake    │────▶│  Classify   │────▶│  Retrieve   │────▶│ Investigate │
│  (Ticket)   │     │   Agent     │     │  (RAG)      │     │   Agent     │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                                                                    │
                                                                    ▼
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│    Audit    │◀────│  Approval   │◀────│  Resolve    │────▶│  (Optional) │
│   Agent     │     │   Gate      │     │   Agent     │     │  Approval   │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|------------|
| Orchestration | LangGraph |
| LLM | OpenAI-compatible API (with mock fallback) |
| RAG / Vector DB | ChromaDB + sentence-transformers |
| Backend API | FastAPI + SQLAlchemy |
| Database | PostgreSQL (SQLite fallback for demo) |
| Dashboard | Streamlit |
| Language | Python 3.10+ |

## Quick Start

### Prerequisites

- Python 3.10+
- (Optional) PostgreSQL 14+ — otherwise uses SQLite

### Installation

```bash
# Clone and enter directory
cd AgentOps

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template and configure
cp .env.example .env
# Edit .env with your settings (LLM API key, database URL, etc.)

# Ingest knowledge base
python -c "from app.rag.ingest import ingest_directory; print(ingest_directory('knowledge_base'))"
```

### Run the API Server

```bash
uvicorn app.main:app --reload --port 8000
```

API docs available at http://localhost:8000/docs

### Run the Streamlit Dashboard

```bash
streamlit run streamlit_app/app.py --server.port 8501
```

Dashboard available at http://localhost:8501

## Usage

### Submit a Ticket (API)

```bash
curl -X POST http://localhost:8000/tickets \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Cannot connect to company VPN",
    "description": "My laptop cannot connect to the company VPN. I have restarted it twice but it still does not work.",
    "employee_email": "jane.doe@company.com"
  }'
```

### Approve/Reject a Resolution

```bash
curl -X POST http://localhost:8000/tickets/TKT-ABC12345/approve \
  -H "Content-Type: application/json" \
  -d '{
    "action": "approve",
    "approver": "it.admin@company.com",
    "reason": "Verified user identity, approved certificate reset"
  }'
```

### Ingest Custom Knowledge

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "source": "internal-wiki/vpn-policy.md",
    "content": "# VPN Policy\nAll employees must use MFA..."
  }'
```

## Project Structure

```
AgentOps/
├── app/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Settings management
│   ├── database.py          # SQLAlchemy engine/session
│   ├── models.py            # ORM models (Ticket, AuditLog, Approval)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── llm.py               # LLM client (real + mock fallback)
│   ├── rag/
│   │   ├── embeddings.py    # Embedding provider
│   │   ├── vectorstore.py   # ChromaDB + fallback
│   │   └── ingest.py        # Document ingestion & search
│   └── agents/
│       ├── workflow.py      # LangGraph StateGraph
│       ├── classification.py
│       ├── knowledge.py
│       ├── investigation.py
│       ├── resolution.py
│       ├── approval.py      # Human-in-the-loop interrupt
│       └── audit.py
├── streamlit_app/
│   ├── app.py               # Streamlit dashboard
│   └── components/
│       ├── ticket_form.py
│       └── ticket_list.py
├── knowledge_base/
│   └── vpn_troubleshooting.md
├── requirements.txt
├── pyproject.toml
├── .env.example
└── README.md
```

## Configuration

Key environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_API_KEY` | OpenAI-compatible API key | (mock mode) |
| `LLM_MODEL` | Model name | `gpt-4o-mini` |
| `DATABASE_URL` | PostgreSQL connection string | SQLite |
| `CHROMA_PERSIST_DIR` | Vector store directory | `./data/chroma` |
| `EMBEDDING_MODEL` | Sentence-transformers model | `all-MiniLM-L6-v2` |

## Demo Mode

Without an `LLM_API_KEY`, the system runs in **demo mode** using deterministic mock responses. All agents produce realistic outputs based on keyword matching, allowing full workflow demonstration without API costs.

## License

MIT License — feel free to use for learning, demos, or as a starting point for enterprise agent systems.
