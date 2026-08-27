# Workflow Validation — Test Scenarios

Once `scripts/seed_data.sql` (or `python -m scripts.seed_data`) has been loaded, use these
`POST /api/v1/chat` calls to exercise every tool end-to-end. All examples use the seeded
`session_id`s / employee IDs from the synthetic dataset.

### 1. Daily Activity Tool — last interaction lookup
```json
{
  "employee_id": "EMP-1002",
  "employee_name": "Anita Deshmukh",
  "employee_tier": "A2",
  "question": "What was my last call with Jhon Kamble?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:00:00",
  "session_id": "SESS-2001"
}
```
Expect: routes to `daily_activity_tool`, resolves to interaction `INT-4002` (2026-08-10,
not the earlier `INT-4001`).

### 2. Account Name Service disambiguation
```json
{
  "employee_id": "EMP-1001",
  "employee_name": "Ravi Sharma",
  "employee_tier": "M1",
  "question": "What was my last call with Jhon?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:10:00",
  "session_id": "SESS-2002"
}
```
Expect: `needs_clarification: true`, listing both `Jhon Kamble` and `Jhon Shinde` in Pune.

### 3. DB Tool — quantitative question
```json
{
  "employee_id": "EMP-1002",
  "employee_name": "Anita Deshmukh",
  "employee_tier": "A2",
  "question": "How many orders did I close in August for MarketPro CRM?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:15:00",
  "session_id": "SESS-2003"
}
```
Expect: routes to `db_tool`, count = 1 (`INV-30003`), total_amount = 16000.

### 4. Performance Assessment Tool — manager-only
```json
{
  "employee_id": "EMP-1001",
  "employee_name": "Ravi Sharma",
  "employee_tier": "M1",
  "question": "Assess my August performance",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:20:00",
  "session_id": "SESS-2004"
}
```
Then repeat with `employee_tier: "A2"` for `EMP-1002` and confirm the tool returns
`"Performance assessment is only available to managers."` (access-control check).

### 5. Record Tool — write path
```json
{
  "employee_id": "EMP-1003",
  "employee_name": "Suresh Patil",
  "employee_tier": "A1",
  "question": "Log a call with Priya Nair — she asked about the analytics dashboard pricing, follow up needed.",
  "area": "Mumbai",
  "country": "IN",
  "datetime": "2026-08-18T09:25:00",
  "session_id": "SESS-2005"
}
```
Expect: routes to `record_tool`, inserts a new `INTERACTIONS` row. Verify with:
```sql
SELECT * FROM INTERACTIONS WHERE emp_id = 'EMP-1003' ORDER BY int_date_time DESC;
```

### 6. Follow-up Tool — multi-turn session
Turn 1 (same as scenario 1, but reuse `session_id: "SESS-9001"`, which already has a prior
turn pre-seeded in `LOGS`):
```json
{ "...": "same as scenario 1", "session_id": "SESS-9001" }
```
Turn 2:
```json
{
  "employee_id": "EMP-1002",
  "employee_name": "Anita Deshmukh",
  "employee_tier": "A2",
  "question": "What about his last order?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:01:00",
  "session_id": "SESS-9001"
}
```
Expect: `query_mode: "follow_up"`, question resolved to something like "What was Jhon
Kamble's last order?", routed to `db_tool`, returning order `INV-30003`.

### 7. External Chatbot Tool — ticket routing
```json
{
  "employee_id": "EMP-1004",
  "employee_name": "Meena Iyer",
  "employee_tier": "A3",
  "question": "Raise a support ticket — the mobile app is crashing on order sync.",
  "area": "Bangalore",
  "country": "IN",
  "datetime": "2026-08-18T09:30:00",
  "session_id": "SESS-2006"
}
```
Expect: routes to `external_chatbot_tool` (requires `EXTERNAL_BOT_URL` reachable, or mock it
in tests).

### 8. Doc Reader Tool — product/policy RAG
Requires the vector store to be pre-populated (`services/vector_db_service.py::ingest_document`)
with at least one chunk tagged `prod_id: "PROD-100"` before testing:
```json
{
  "employee_id": "EMP-1002",
  "employee_name": "Anita Deshmukh",
  "employee_tier": "A2",
  "question": "What is the refund policy for MarketPro CRM annual licenses?",
  "area": "Pune",
  "country": "IN",
  "datetime": "2026-08-18T09:35:00",
  "session_id": "SESS-2007"
}
```

Every call above also lands a row in `LOGS` — inspect `tool_type`, `time_execution`, and
`response_time` there to confirm routing and timing instrumentation are working as designed.
