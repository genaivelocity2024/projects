# Marketing Agent Chatbot — Backend

End-to-end FastAPI backend implementing the architecture from:
- **Dia. 1 — Architecture Diagram** (Processing Agent + tool fan-out)
- **Dia. 2 — Data Flow Diagram** (Employee / Customer / Product / Orders / Interactions / Logs)
- **Dia. 3 — Functional Flow Diagram** (FE payload → Backend → Process)

## 1. High-level flow

```
Front End
   │  POST /api/v1/chat
   │  { employee_id, employee_name, employee_tier, question, area, country, datetime, session_id }
   ▼
FastAPI (api/v1/endpoints/chat.py)
   │  writes initial LOGS row (req_id, session_id, question, payload, status="RECEIVED")
   ▼
Master / Processing Agent (agents/master_agent.py)
   │  1. Follow-up Tool  → standalone vs follow-up (reads session memory from LOGS)
   │  2. Intent classification (LLM) → picks ONE downstream tool
   ▼
┌───────────────┬──────────────────┬────────────────────────┬───────────────────┬──────────────┬───────────────┐
│ Daily Activity │ Doc Reader (RAG) │ Performance Assessment │ External Chatbot   │ Record Tool  │ DB Tool       │
│ Tool           │ Tool             │ Tool                   │ Tool (ticketing)   │ (write DB)   │ (SQL Q&A)     │
└───────┬───────┴─────────┬────────┴───────────┬────────────┴──────────┬────────┴──────┬───────┴───────┬───────┘
        │                 │                     │                      │               │               │
        ▼                 ▼                     ▼                      ▼               ▼               ▼
  Account/Product   VectorDB (Policy,      Interactions +        External Ticketing   Interactions   DB-Tables via
  Name Services      Product PDFs)          Orders (MS SQL)       API (webhook)        table (write)   dynamic SQL
        │                 │                     │                      │               │               │
        └─────────────────┴─────────┬───────────┴──────────────────────┴───────────────┴───────────────┘
                                     ▼
                          LLM API (query formation / response generation)
                                     ▼
                        Response written back to LOGS row (response, status, time_execution)
                                     ▼
                                 Front End
```

Stage-2 capabilities (Image Processing, Speech-to-Text / Text-to-Speech) sit as separate
endpoints (`/api/v1/image`, `/api/v1/speech/*`) whose *output* (extracted text / transcript)
is fed back into the same `/api/v1/chat` pipeline, so the Master Agent doesn't need to know
whether the original input was text, image, or voice.

## 2. Project layout

```
app/
  main.py                     FastAPI app, includes routers, startup/shutdown
  core/config.py              env-driven settings (DB, LLM keys, vector db, external bot url)
  core/logging_config.py      structured logging
  api/v1/router.py            aggregates endpoint routers
  api/v1/endpoints/chat.py    POST /chat  – Dia.3 entrypoint
  api/v1/endpoints/image.py   POST /image – Stage 2 image processing tool
  api/v1/endpoints/speech.py  POST /speech/stt, /speech/tts – Stage 2 voice
  schemas/chat.py             Pydantic request/response models (matches Dia.3 JSON)
  schemas/common.py           shared enums (ToolType, SessionStatus...)
  agents/master_agent.py      Processing Agent orchestrator (Dia.1 diamond)
  agents/follow_up_tool.py    standalone-vs-follow-up classifier (1d)
  tools/daily_activity_tool.py       (1a)
  tools/doc_reader_tool.py           (1b) RAG over policy/product docs
  tools/performance_assessment_tool.py (1c)
  tools/external_chatbot_tool.py     (1e) ticket routing
  tools/record_tool.py               "RECORD TOOL" in Dia.1 (write new event/email)
  tools/db_tool.py                   "DB TOOL" in Dia.1 (dynamic SQL Q&A)
  tools/image_processing_tool.py     Stage 2a
  tools/speech_tool.py               Stage 2b
  services/account_name_service.py   disambiguates "Jhon" → Kamble/Shinde by area
  services/product_name_service.py   product name → product_id
  services/llm_service.py            thin wrapper around Anthropic Messages API
  services/vector_db_service.py      RAG store for Policy/Product PDFs
  db/session.py                      SQLAlchemy engine/session (MS SQL via pyodbc)
  db/models.py                       Employee, Customer, Product, Orders, Interactions, Logs
  db/crud.py                         reusable query helpers
  utils/timing.py                    response_time / time_execution instrumentation
```

## 3. Database (MS SQL) — from Dia.2

| Table | Key columns |
|---|---|
| `EMPLOYEE` | emp_id (PK), name, email, desgn, area, client_id, prod_id |
| `CUSTOMER` | cust_id (PK), name, email, area, empl_id (FK→EMPLOYEE), DOJ |
| `PRODUCT` | prod_id (PK), name, version, category, description, date, approver |
| `ORDERS` | invoice_num (PK), cust_id (FK), mat_desc, quantity, amount, date, emp_id (FK), prod_id (FK) |
| `INTERACTIONS` | emp_id (FK), int_id (PK), int_name, int_date_time, int_type, product, details, status |
| `LOGS` | req_id (PK), session_id, question, payload, response, date_time, agents_scratchpad, tool_type, memory, status, time_execution, response_time |

`VECTORDB` (product_details, Policy_details) is not MS SQL — it's a vector store
(implemented as a pluggable interface in `services/vector_db_service.py`, default backed by
Chroma; swap for Azure AI Search / Pinecone in production).

## 4. Access control (from "Access notes" board)

Two role scopes, enforced in `agents/master_agent.py` before tool dispatch:
- **Manager** — full access to Performance Assessment Tool + all employees' Interactions.
- **Employee** — product-based access only (own Interactions/Orders + doc reader scoped to their `prod_id`).

`employee_tier` in the payload (e.g. `"A2"`) is resolved to a role + scope filter in
`core/config.py::TIER_ROLE_MAP` (edit to match your real tier table).

## 5. Running it

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in DB + LLM credentials
uvicorn app.main:app --reload
```

`POST /api/v1/chat` body (matches Dia. 3):

```json
{
  "employee_id": "123",
  "employee_name": "abc",
  "employee_tier": "A2",
  "question": "What was my last call with Jhon?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T10:30:00",
  "session_id": "sess-001"
}
```

## 6. Notes / assumptions made explicit

- LLM calls (query formation + response generation, used across every tool) are centralised
  in `services/llm_service.py` so the model/provider can be swapped in one place.
- `db_tool.py` builds parameterised SQL from a schema-aware prompt rather than raw string
  interpolation, and runs everything through SQLAlchemy `text()` with bound params — never
  string-formats user input directly into SQL.
- `record_tool.py` is intentionally separated from `db_tool.py`: the diagram shows one path
  that *reads* (DB Tool) and one that *writes* (Record Tool, "Asking MAB to record data").
- External Chatbot Tool posts to a configurable webhook (`EXTERNAL_BOT_URL`) rather than
  hardcoding a specific ticketing vendor.
- Image processing and speech tools return normalized text back to the chat pipeline instead
  of being separate agents — keeps the Master Agent single-purpose per Dia.1.
