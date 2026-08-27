-- ============================================================
-- Synthetic data — validates every tool's decision logic.
-- Run after scripts/schema.sql. Dates are relative to a
-- "current date" of 2026-08-18 so recency-based logic (last
-- interaction, this-month aggregation) behaves predictably.
-- ============================================================

-- ---------------- PRODUCT ----------------
INSERT INTO dbo.PRODUCT (prod_id, name, version, category, description, date, approver) VALUES
('PROD-100', 'MarketPro CRM',        '3.2', 'CRM',       'Core CRM platform for field sales teams.',        '2025-01-15', 'Deepak Rao'),
('PROD-200', 'SalesBoost Analytics', '1.5', 'Analytics', 'Sales performance analytics and dashboards.',     '2025-03-10', 'Deepak Rao'),
('PROD-300', 'FieldConnect Mobile',  '2.0', 'Mobile',    'Mobile companion app for field visits/orders.',   '2025-06-01', 'Sneha Kulkarni');

-- ---------------- EMPLOYEE ----------------
-- EMP-1001: Manager (tier M1) -> org-wide access
-- EMP-1002/1003/1004: employee tier (A1/A2/A3) -> product-scoped access
INSERT INTO dbo.EMPLOYEE (emp_id, name, email, desgn, area, client_id, prod_id) VALUES
('EMP-1001', 'Ravi Sharma',     'ravi.sharma@company.com',     'Regional Manager', 'Pune',      'CLIENT-01', 'PROD-100'),
('EMP-1002', 'Anita Deshmukh',  'anita.deshmukh@company.com',  'Sales Executive',  'Pune',      'CLIENT-01', 'PROD-100'),
('EMP-1003', 'Suresh Patil',    'suresh.patil@company.com',    'Sales Executive',  'Mumbai',    'CLIENT-01', 'PROD-200'),
('EMP-1004', 'Meena Iyer',      'meena.iyer@company.com',      'Sales Executive',  'Bangalore', 'CLIENT-01', 'PROD-300');

-- NOTE: employee_tier itself (M1/A1/A2/A3) is sent by the Front End on every
-- /api/v1/chat call and resolved via TIER_ROLE_MAP — it is not a DB column
-- in the current schema (see DATABASE_REQUIREMENTS.md §7). Use this mapping
-- when constructing test payloads:
--   EMP-1001 -> employee_tier "M1"   (manager)
--   EMP-1002 -> employee_tier "A2"
--   EMP-1003 -> employee_tier "A1"
--   EMP-1004 -> employee_tier "A3"

-- ---------------- CUSTOMER ----------------
-- CUST-2001 / CUST-2002: two "Jhon"s in the SAME area (Pune) but owned by
-- different employees and with different last names -> exercises the
-- Account Name Service disambiguation path.
INSERT INTO dbo.CUSTOMER (cust_id, name, email, area, empl_id, DOJ) VALUES
('CUST-2001', 'Jhon Kamble', 'jhon.kamble@example.com', 'Pune',      'EMP-1002', '2024-02-10'),
('CUST-2002', 'Jhon Shinde', 'jhon.shinde@example.com', 'Pune',      'EMP-1001', '2024-05-22'),
('CUST-2003', 'Priya Nair',  'priya.nair@example.com',  'Mumbai',    'EMP-1003', '2023-11-01'),
('CUST-2004', 'Amit Verma',  'amit.verma@example.com',  'Bangalore', 'EMP-1004', '2024-01-18'),
('CUST-2005', 'Sunita Rao',  'sunita.rao@example.com',  'Pune',      'EMP-1002', '2023-09-30');

-- ---------------- ORDERS ----------------
-- Spread across July and August 2026 for EMP-1002, to validate month-scoped
-- aggregation in both the Performance Assessment Tool and DB Tool.
INSERT INTO dbo.ORDERS (invoice_num, cust_id, mat_desc, quantity, amount, date, emp_id, prod_id) VALUES
('INV-30001', 'CUST-2001', 'CRM License - Annual',     1, 15000, '2026-07-05', 'EMP-1002', 'PROD-100'),
('INV-30002', 'CUST-2005', 'CRM Add-on Module',        2, 5000,  '2026-07-20', 'EMP-1002', 'PROD-100'),
('INV-30003', 'CUST-2001', 'CRM License Renewal',      1, 16000, '2026-08-10', 'EMP-1002', 'PROD-100'),
('INV-30004', 'CUST-2003', 'Analytics Package',        1, 20000, '2026-08-02', 'EMP-1003', 'PROD-200'),
('INV-30005', 'CUST-2004', 'Mobile App License',       3, 9000,  '2026-08-15', 'EMP-1004', 'PROD-300');

-- ---------------- INTERACTIONS ----------------
-- Two interactions with "Jhon Kamble" at different times -> validates that
-- the Daily Activity Tool returns the MOST RECENT one (2026-08-10, not
-- 2026-08-01) when asked "what was my last call with Jhon?".
INSERT INTO dbo.INTERACTIONS (int_id, emp_id, int_name, int_date_time, int_type, product, details, status) VALUES
('INT-4001', 'EMP-1002', 'Jhon Kamble', '2026-08-01T10:00:00', 'call',  'MarketPro CRM',        'Discussed renewal pricing options.',                    'closed'),
('INT-4002', 'EMP-1002', 'Jhon Kamble', '2026-08-10T15:30:00', 'call',  'MarketPro CRM',        'Confirmed renewal; needs follow-up on invoice copy.',   'follow_up_needed'),
('INT-4003', 'EMP-1001', 'Jhon Shinde', '2026-08-05T11:00:00', 'email', 'MarketPro CRM',        'Sent product brochure and pricing sheet.',              'open'),
('INT-4004', 'EMP-1002', 'Sunita Rao',  '2026-07-25T09:00:00', 'visit', 'MarketPro CRM',        'Onsite demo of the CRM add-on module.',                 'closed'),
('INT-4005', 'EMP-1003', 'Priya Nair',  '2026-08-02T14:00:00', 'call',  'SalesBoost Analytics', 'Walkthrough of the analytics dashboard.',               'closed'),
('INT-4006', 'EMP-1004', 'Amit Verma',  '2026-08-14T16:00:00', 'visit', 'FieldConnect Mobile',  'Onboarding session for the mobile app.',                'closed');

-- ---------------- LOGS ----------------
-- One completed turn per session, seeded as PRIOR context so a live second
-- turn against the same session_id can be used to test the Follow-up Tool
-- (e.g. session SESS-9001, ask "What about his last order?" next and
-- confirm it resolves "his" -> Jhon Kamble using this history).
INSERT INTO dbo.LOGS
    (req_id, session_id, question, payload, response, date_time, agents_scratchpad, tool_type, memory, status, time_execution, response_time)
VALUES
(
    'a1111111-1111-1111-1111-111111111111',
    'SESS-9001',
    'What was my last call with Jhon Kamble?',
    '{"employee_id":"EMP-1002","employee_name":"Anita Deshmukh","employee_tier":"A2","question":"What was my last call with Jhon Kamble?","area":"Pune","country":"IN","datetime":"2026-08-18T09:00:00","session_id":"SESS-9001"}',
    'Your last call with Jhon Kamble was on 10 Aug 2026 — you confirmed the renewal and still need to follow up on the invoice copy.',
    '2026-08-18T09:00:05',
    '{"tool":"daily_activity_tool","interaction_id":"INT-4002"}',
    'daily_activity_tool',
    'Last call with Jhon Kamble was 2026-08-10, status follow_up_needed, about invoice copy.',
    'DONE',
    0.85,
    1.20
),
(
    'a2222222-2222-2222-2222-222222222222',
    'SESS-9002',
    'How many orders did I close this month?',
    '{"employee_id":"EMP-1003","employee_name":"Suresh Patil","employee_tier":"A1","question":"How many orders did I close this month?","area":"Mumbai","country":"IN","datetime":"2026-08-18T09:05:00","session_id":"SESS-9002"}',
    'You have closed 1 order this month for a total value of 20,000.',
    '2026-08-18T09:05:04',
    '{"tool":"db_tool","raw_result":{"count":1,"total_amount":20000.0}}',
    'db_tool',
    'This month orders: count=1, total=20000',
    'DONE',
    0.62,
    0.95
);

-- Intentionally NOT seeding INTERACTIONS via the Record Tool path — that
-- table should be populated live by exercising POST /api/v1/chat with a
-- reporting-style question (e.g. "Log a call with Priya Nair about pricing")
-- to validate app/tools/record_tool.py end-to-end.
