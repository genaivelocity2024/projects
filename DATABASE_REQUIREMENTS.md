# Database Requirements Document
## Marketing Agent Chatbot — Backend Data Layer

**Target platform:** Microsoft SQL Server (Azure SQL / on-prem SQL Server 2019+)
**ORM:** SQLAlchemy (see `app/db/models.py`)
**Related diagrams:** Dia. 2 — Data Flow Diagram, Dia. 3 — Functional Flow Diagram, "Access notes" board

---

## 1. Purpose & Scope

This database supports a Marketing/Sales Agent chatbot used by field sales employees. It must:

1. Hold **master data** for employees, customers, and products.
2. Hold **transactional data** for orders and every customer-facing interaction.
3. Hold a **session/audit log** that powers the Follow-up Tool (standalone vs. follow-up
   detection), analytics on tool usage, and troubleshooting.
4. Support **product-scoped access** for regular employees and **org-wide access** for
   managers (per the Access notes board).
5. Support the **Account Name Service** disambiguation requirement: when a first name
   (e.g. "Jhon") matches more than one customer in an employee's area, the system must be
   able to list all candidates with their distinguishing last name and area.

Out of scope for this relational database: the policy/product PDF corpus used for RAG
(lives in the vector store — see `app/services/vector_db_service.py`), and any raw
audio/image blobs from the Stage-2 tools (stored in blob storage, referenced by URL only).

---

## 2. Entity-Relationship Overview

```
PRODUCT (1) ───< (M) EMPLOYEE
PRODUCT (1) ───< (M) ORDERS
EMPLOYEE (1) ───< (M) CUSTOMER
EMPLOYEE (1) ───< (M) ORDERS
EMPLOYEE (1) ───< (M) INTERACTIONS
CUSTOMER (1) ───< (M) ORDERS
LOGS  — independent audit table, linked logically (not by FK) via session_id
```

- An **Employee** is assigned to one primary **Product** line (`EMPLOYEE.prod_id`), which
  drives Doc-Reader RAG scoping for employee-tier users.
- A **Customer** belongs to one owning **Employee** (`CUSTOMER.empl_id`) — the account
  manager relationship the Account Name Service resolves against.
- **Orders** and **Interactions** are the two transactional tables the Performance
  Assessment Tool and DB Tool aggregate over.
- **Logs** is intentionally denormalized (no FKs) since it must remain writable and fast
  even if referenced entities change or are archived.

---

## 3. Table Specifications

### 3.1 `EMPLOYEE`

Master record for each sales employee, referenced by nearly every other table.

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `emp_id` | `VARCHAR(20)` | NO | **PK** | Unique employee identifier, e.g. `EMP-1001` |
| `name` | `VARCHAR(120)` | NO | | Full name |
| `email` | `VARCHAR(120)` | YES | | Corporate email |
| `desgn` | `VARCHAR(80)` | YES | | Designation, e.g. `Sales Executive`, `Regional Manager` |
| `area` | `VARCHAR(80)` | YES | index | Operating area/territory, e.g. `Pune` |
| `client_id` | `VARCHAR(20)` | YES | | Owning client/tenant, for multi-tenant deployments |
| `prod_id` | `VARCHAR(20)` | YES | **FK** → `PRODUCT.prod_id` | Primary product line this employee sells (drives access scope) |

> **Note:** `employee_tier` (`A1`/`A2`/`M1`...) arrives on every chat payload from the
> Front End and is resolved to role/scope via `core/config.py::TIER_ROLE_MAP`. It is **not**
> persisted redundantly here to avoid drift between FE-supplied and DB-stored tier; if you
> need tier as a queryable attribute, add `employee_tier VARCHAR(10)` and make the Master
> Agent validate the FE-supplied value against it rather than trusting it blindly.

---

### 3.2 `CUSTOMER`

Customer/contact records, owned by an employee. Primary target of the **Account Name
Service** disambiguation logic.

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `cust_id` | `VARCHAR(20)` | NO | **PK** | Unique customer identifier, e.g. `CUST-2001` |
| `name` | `VARCHAR(120)` | NO | index | Full name, e.g. `Jhon Kamble` — indexed for the `LIKE 'Jhon%'` lookup |
| `email` | `VARCHAR(120)` | YES | | Contact email |
| `area` | `VARCHAR(80)` | YES | index | Customer's area — used to scope disambiguation |
| `empl_id` | `VARCHAR(20)` | YES | **FK** → `EMPLOYEE.emp_id` | Owning account manager |
| `DOJ` | `DATETIME` | YES | | Date of joining / onboarding as customer |

---

### 3.3 `PRODUCT`

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `prod_id` | `VARCHAR(20)` | NO | **PK** | Unique product identifier, e.g. `PROD-100` |
| `name` | `VARCHAR(120)` | NO | index | Product name — matched against free-text questions by the Product Name Service |
| `version` | `VARCHAR(20)` | YES | | Product version/release |
| `category` | `VARCHAR(80)` | YES | | Product category |
| `description` | `NVARCHAR(MAX)` | YES | | Long-form description (also chunked into the vector store for RAG) |
| `date` | `DATETIME` | YES | | Launch/release date |
| `approver` | `VARCHAR(120)` | YES | | Internal approver of record |

---

### 3.4 `ORDERS`

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `invoice_num` | `VARCHAR(30)` | NO | **PK** | Invoice/order number, e.g. `INV-30001` |
| `cust_id` | `VARCHAR(20)` | YES | **FK** → `CUSTOMER.cust_id` | Purchasing customer |
| `mat_desc` | `VARCHAR(255)` | YES | | Material/line-item description |
| `quantity` | `INT` | YES | | Units ordered |
| `amount` | `FLOAT` | YES | | Order value (use `DECIMAL(12,2)` in production for currency precision) |
| `date` | `DATETIME` | YES | index | Order date — filtered by month/year in DB Tool and Performance Assessment queries |
| `emp_id` | `VARCHAR(20)` | YES | **FK** → `EMPLOYEE.emp_id` | Employee who closed the order |
| `prod_id` | `VARCHAR(20)` | YES | **FK** → `PRODUCT.prod_id` | Product ordered |

---

### 3.5 `INTERACTIONS`

Every customer-facing touchpoint — the backbone of the Daily Activity Tool and Record Tool.

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `int_id` | `VARCHAR(30)` | NO | **PK** | Unique interaction id (UUID string) |
| `emp_id` | `VARCHAR(20)` | YES | **FK** → `EMPLOYEE.emp_id`, index | Employee who logged it |
| `int_name` | `VARCHAR(120)` | YES | | Contact/customer name involved, e.g. `Jhon Kamble` |
| `int_date_time` | `DATETIME` | YES | index | When the interaction happened — sorted DESC for "last interaction" queries |
| `int_type` | `VARCHAR(40)` | YES | | `call` \| `email` \| `visit` \| `meeting` \| `other` |
| `product` | `VARCHAR(120)` | YES | | Product discussed |
| `details` | `NVARCHAR(MAX)` | YES | | Free-text notes |
| `status` | `VARCHAR(30)` | YES | | `open` \| `closed` \| `follow_up_needed` |

---

### 3.6 `LOGS`

Session memory and full audit trail — every `/api/v1/chat` call writes/updates exactly one row here.

| Field | Data Type | Nullable | Key | Description |
|---|---|---|---|---|
| `req_id` | `VARCHAR(36)` | NO | **PK** | UUID per request |
| `session_id` | `VARCHAR(60)` | YES | index | Groups turns of a conversation — read by the Follow-up Tool |
| `question` | `NVARCHAR(MAX)` | YES | | Raw user question |
| `payload` | `NVARCHAR(MAX)` | YES | | Full FE payload as JSON text |
| `response` | `NVARCHAR(MAX)` | YES | | Generated answer |
| `date_time` | `DATETIME` | YES | | Request timestamp |
| `agents_scratchpad` | `NVARCHAR(MAX)` | YES | | Intermediate tool result/reasoning trace, for debugging |
| `tool_type` | `VARCHAR(60)` | YES | | Which tool handled the request, e.g. `daily_activity_tool` |
| `memory` | `NVARCHAR(MAX)` | YES | | Condensed resolved question/context carried to the next turn |
| `status` | `VARCHAR(30)` | YES | | `RECEIVED` \| `PROCESSING` \| `DONE` \| `ERROR` |
| `time_execution` | `FLOAT` | YES | | Seconds spent inside the dispatched tool |
| `response_time` | `FLOAT` | YES | | Total end-to-end seconds |

---

## 4. Indexing Recommendations

| Table | Index | Reason |
|---|---|---|
| `CUSTOMER` | `(name)` | Account Name Service does `LIKE 'FirstName%'` lookups on every question mentioning a person |
| `CUSTOMER` | `(area)` | Disambiguation scopes by area first |
| `EMPLOYEE` | `(area)` | Territory-based queries |
| `PRODUCT` | `(name)` | Product Name Service substring matching |
| `INTERACTIONS` | `(emp_id, int_date_time DESC)` | "Last interaction" queries always filter by employee then sort by recency |
| `ORDERS` | `(emp_id, date)` | Monthly performance/DB Tool aggregations |
| `LOGS` | `(session_id, date_time DESC)` | Follow-up Tool pulls last N rows per session |

---

## 5. Referential Integrity & Constraints

- `EMPLOYEE.prod_id` → `PRODUCT.prod_id` (nullable — an employee may be unassigned during onboarding)
- `CUSTOMER.empl_id` → `EMPLOYEE.emp_id`
- `ORDERS.cust_id` → `CUSTOMER.cust_id`, `ORDERS.emp_id` → `EMPLOYEE.emp_id`, `ORDERS.prod_id` → `PRODUCT.prod_id`
- `INTERACTIONS.emp_id` → `EMPLOYEE.emp_id`
- `LOGS` has **no foreign keys by design** — it must never fail to write because of a
  dangling reference, since it is the audit trail of record.
- Recommend `ON DELETE NO ACTION` (default) on all FKs — sales/transaction history should
  never cascade-delete; deactivate via a `status`/`is_active` flag instead (see §7).

---

## 6. Data Volume & Retention (planning estimates)

| Table | Est. rows (Year 1, mid-size deployment: ~200 employees) | Retention |
|---|---|---|
| `EMPLOYEE` | ~200 | Indefinite |
| `CUSTOMER` | ~5,000 | Indefinite |
| `PRODUCT` | ~50 | Indefinite |
| `ORDERS` | ~50,000/yr | 7 years (finance/compliance) |
| `INTERACTIONS` | ~150,000/yr | 3 years, then archive |
| `LOGS` | ~500,000+/yr (every chat turn) | 90 days hot, then archive to cold storage — this table grows fastest and should be partitioned by `date_time` |

---

## 7. Suggested Future Enhancements (not yet in `db/models.py`)

- `EMPLOYEE.employee_tier` and `EMPLOYEE.is_active` — persist tier server-side instead of
  trusting the FE payload; soft-delete flag instead of hard deletes.
- `CUSTOMER.is_active` for soft-delete.
- `ORDERS.amount` as `DECIMAL(12,2)` instead of `FLOAT` for currency precision.
- A `PRODUCT_DOC` mapping table (`prod_id`, `vector_doc_id`) to trace which vector-store
  chunks back a given product, for RAG citation/audit.
- Partitioning `LOGS` by month for the retention policy in §6.

---

## 8. Synthetic Data Coverage

`scripts/seed_data.sql` (raw T-SQL) and `scripts/seed_data.py` (via the existing
SQLAlchemy models) populate every table with data specifically designed to exercise each
tool's logic:

| Scenario | Data provided |
|---|---|
| Account Name Service disambiguation | Two customers named **Jhon** (`Jhon Kamble`, `Jhon Shinde`) in the **same area (Pune)**, owned by different employees |
| Daily Activity Tool ("last call with Jhon") | Multiple `INTERACTIONS` rows for both Jhons at different timestamps, so "last" resolves to the most recent |
| Doc/Product-scoped access | Employees assigned to different `prod_id`s (manager vs. two product-scoped employees) |
| Performance Assessment Tool | `ORDERS` and `INTERACTIONS` spread across two different months for the same employee |
| DB Tool (quantitative Q&A) | Multiple orders per employee/product/month with varying `amount` and `quantity` |
| Record Tool | Left empty intentionally — this table is meant to be **written to** during a live test, not pre-seeded |
| Follow-up Tool | Two `LOGS` rows in the same `session_id`, where the second question ("What about his last order?") depends on the first ("What was my last call with Jhon Kamble?") |
| Manager vs. Employee access | One `M1`-tier employee (manager) and several `A1`/`A2`/`A3`-tier employees, matching `TIER_ROLE_MAP` |

See §9 for how to load it.

---

## 9. Loading the Data

```bash
# Option A — raw SQL (any SQL Server client / sqlcmd)
sqlcmd -S <server> -d MarketingAgentDB -i scripts/schema.sql
sqlcmd -S <server> -d MarketingAgentDB -i scripts/seed_data.sql

# Option B — Python, using the project's own SQLAlchemy models
# (creates tables via Base.metadata.create_all, then inserts the same synthetic rows)
python -m scripts.seed_data
```

Either path leaves the database in an identical state — use whichever fits your workflow
(pure DBA/SQL review vs. a repeatable dev/test fixture wired into the FastAPI app).
