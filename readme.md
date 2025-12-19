# AI-Driven IT Support Desk (Multi-Agent RAG Prototype)

A coursework prototype of an **AI-Driven IT Support Desk** using a **multi-agent workflow**:
**Intake → Knowledge Retrieval (RAG) → Resolution → Escalation (Human Handoff)**

It provides:

- **User Portal (Streamlit)** for ticket submission + troubleshooting chat
- **Admin Desk (Streamlit)** for escalation queue + live handoff + audit log review
- **RAG** over an SOP knowledge base stored in **Pinecone**
- **Audit logging** + ticket lifecycle persisted in **SQLite**

---

## Tech Stack

- **Python** 3.10.x
- **Streamlit** (UI: User Portal + Admin Desk)
- **LangChain** (LLM orchestration / prompt tooling)
- **Groq** (LLM inference)
- **Sentence-Transformers** (`all-MiniLM-L6-v2`) for embeddings
- **Pinecone** (vector DB for SOP retrieval)
- **SQLite + SQLAlchemy** (tickets + escalation + audit logs)
- **python-dotenv** (loads `.env`)

---

## Project Structure (typical)

```text
app/
  main.py                 # User Portal (ticket submission + chat)
  Admin_Desk.py           # Admin Desk (queue + handoff + audit logs)
core/
  ticket_workflow.py      # Orchestrator (routing + state machine)
  config.py               # Loads env + runtime config
agents/
  intake_agent.py         # email validation + category + urgency + summary (JSON)
  knowledge_agent.py      # RAG retrieval from Pinecone + grounded response
  resolution_agent.py     # guided steps + safe simulations
  escalation_agent.py     # escalation package + admin handoff request
assets/
  kb/master_kb.json       # SOP KB in JSON format
  data/tickets.db         # SQLite database file
scripts/
  ingest_kb.py            # embeds + upserts SOP articles into Pinecone
requirements.txt
.env.example
README.md
```

> Your filenames may vary slightly—keep this README aligned with your repo.

---

## Prerequisites

- Python **3.10.x** installed
- A Pinecone account + API key
- A Groq API key (or whichever LLM provider you configured)
- (Optional) Git

Check Python:

```bash
python --version
```

---

## Setup (Virtual Environment)

### 1) Create and activate venv

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Git Bash)**

```bash
python -m venv .venv
source .venv/Scripts/activate
```

### 2) Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

---

## Configuration (.env)

Create a `.env` file in the project root (or copy from `.env.example`):

```bash
cp .env.example .env
```

Example `.env`:

```env
# --- Pinecone ---
PINECONE_API_KEY=your_pinecone_key
PINECONE_INDEX_NAME=it-helpdesk-sop

# --- LLM (Groq) ---
GROQ_API_KEY=your_groq_key
LLM_MODEL_NAME=openai/gpt-oss-20b

# --- Embeddings ---
EMBEDDING_MODEL_NAME=all-MiniLM-L6-v2

# --- Retrieval / Policy (optional if hardcoded) ---
RETRIEVAL_TOP_K=1
RETRIEVAL_THRESHOLD=0.35
MAX_ATTEMPTS=3
ESCALATION_TIMEOUT_MINUTES=5
```

> Do **not** commit `.env` to Git. Add it to `.gitignore`.

---

## Knowledge Base Ingestion (Pinecone)

Before running the app, ingest the SOP KB into Pinecone (one-time or whenever KB changes):

```bash
python scripts/ingest_kb.py --kb assets/kb/master_kb.json
```

If your ingestion script does not take args, run:

```bash
python scripts/ingest_kb.py
```

Expected behavior:

- Embeddings computed for each SOP article (e.g., title + problem + symptoms)
- Upserted into Pinecone with metadata (resolution steps, do_not, escalation criteria, tags)

---

## Run the Application

You typically run **two Streamlit apps** (two terminals):

### Terminal 1 — User Portal

```bash
streamlit run app/main.py
```

### Terminal 2 — Admin Desk

```bash
streamlit run app/Admin_Desk.py
```

Open the URLs Streamlit prints in the terminal (usually `http://localhost:8501` etc.).

---

## Demo Flow (What to Try)

1. In **User Portal**, submit a ticket (e.g., “Forgot password, can’t login”).
2. Workflow runs:

   - Intake Agent → creates ticket + audit entry
   - Knowledge Agent → retrieves SOP (if score ≥ threshold)
   - Resolution Agent → guided steps / simulated fix
   - Escalation Agent → if no SOP / low score / repeated failures

3. In **Admin Desk**, accept escalation and reply.
4. Check audit logs and ticket status changes.

---

## Data & Persistence (SQLite)

Database file (default):

```text
assets/data/tickets.db
```

Tables usually include:

- `tickets`
- `audit_logs`
- `escalation_requests`

Reset database (dev-only):

```bash
# Stop the apps first
rm -f assets/data/tickets.db
```

---

## Key Policies (Prototype Defaults)

- `top_k = 1` (single best SOP to reduce ambiguity)
- `threshold ≈ 0.35` (below this → escalate)
- `max_attempts = 3` (avoid looping → escalate)
- Escalation timeout (simulated) e.g., `5 minutes`

Adjust these in `.env` or in `core/config.py` depending on your implementation.

---

## Troubleshooting

### “Module not found” or import issues

Make sure venv is activated and dependencies installed:

```bash
which python
pip show streamlit
```

### Pinecone errors / empty results

- Confirm `.env` has correct `PINECONE_API_KEY` and `PINECONE_INDEX_NAME`
- Re-run ingestion:

```bash
python scripts/ingest_kb.py
```

### LLM API errors

- Confirm `GROQ_API_KEY`
- Confirm model name matches your provider configuration

### Streamlit port already in use

Run on a different port:

```bash
streamlit run app/main.py --server.port 8502
```

---

## Notes for Coursework Evidence

For your report screenshots:

- User Portal: intake form, chat responses, ticket status panel
- Admin Desk: escalation queue, accept chat, audit log viewer
- Console/log: Pinecone match score + retrieved SOP metadata
- SQLite: ticket row + audit log records

---
