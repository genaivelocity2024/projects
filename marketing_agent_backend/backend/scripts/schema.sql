-- ============================================================
-- Marketing Agent Chatbot — Schema DDL (MS SQL Server / T-SQL)
-- Mirrors app/db/models.py exactly. Run against an empty database.
-- ============================================================

IF OBJECT_ID('dbo.LOGS', 'U') IS NOT NULL DROP TABLE dbo.LOGS;
IF OBJECT_ID('dbo.INTERACTIONS', 'U') IS NOT NULL DROP TABLE dbo.INTERACTIONS;
IF OBJECT_ID('dbo.ORDERS', 'U') IS NOT NULL DROP TABLE dbo.ORDERS;
IF OBJECT_ID('dbo.CUSTOMER', 'U') IS NOT NULL DROP TABLE dbo.CUSTOMER;
IF OBJECT_ID('dbo.EMPLOYEE', 'U') IS NOT NULL DROP TABLE dbo.EMPLOYEE;
IF OBJECT_ID('dbo.PRODUCT', 'U') IS NOT NULL DROP TABLE dbo.PRODUCT;
GO

-- ---------------- PRODUCT ----------------
CREATE TABLE dbo.PRODUCT (
    prod_id      VARCHAR(20)     NOT NULL PRIMARY KEY,
    name         VARCHAR(120)    NOT NULL,
    version      VARCHAR(20)     NULL,
    category     VARCHAR(80)     NULL,
    description  NVARCHAR(MAX)   NULL,
    date         DATETIME        NULL,
    approver     VARCHAR(120)    NULL
);
CREATE INDEX IX_PRODUCT_name ON dbo.PRODUCT (name);
GO

-- ---------------- EMPLOYEE ----------------
CREATE TABLE dbo.EMPLOYEE (
    emp_id       VARCHAR(20)     NOT NULL PRIMARY KEY,
    name         VARCHAR(120)    NOT NULL,
    email        VARCHAR(120)    NULL,
    desgn        VARCHAR(80)     NULL,
    area         VARCHAR(80)     NULL,
    client_id    VARCHAR(20)     NULL,
    prod_id      VARCHAR(20)     NULL,
    CONSTRAINT FK_EMPLOYEE_PRODUCT FOREIGN KEY (prod_id) REFERENCES dbo.PRODUCT(prod_id)
);
CREATE INDEX IX_EMPLOYEE_area ON dbo.EMPLOYEE (area);
GO

-- ---------------- CUSTOMER ----------------
CREATE TABLE dbo.CUSTOMER (
    cust_id      VARCHAR(20)     NOT NULL PRIMARY KEY,
    name         VARCHAR(120)    NOT NULL,
    email        VARCHAR(120)    NULL,
    area         VARCHAR(80)     NULL,
    empl_id      VARCHAR(20)     NULL,
    DOJ          DATETIME        NULL,
    CONSTRAINT FK_CUSTOMER_EMPLOYEE FOREIGN KEY (empl_id) REFERENCES dbo.EMPLOYEE(emp_id)
);
CREATE INDEX IX_CUSTOMER_name ON dbo.CUSTOMER (name);
CREATE INDEX IX_CUSTOMER_area ON dbo.CUSTOMER (area);
GO

-- ---------------- ORDERS ----------------
CREATE TABLE dbo.ORDERS (
    invoice_num  VARCHAR(30)     NOT NULL PRIMARY KEY,
    cust_id      VARCHAR(20)     NULL,
    mat_desc     VARCHAR(255)    NULL,
    quantity     INT             NULL,
    amount       FLOAT           NULL,
    date         DATETIME        NULL,
    emp_id       VARCHAR(20)     NULL,
    prod_id      VARCHAR(20)     NULL,
    CONSTRAINT FK_ORDERS_CUSTOMER FOREIGN KEY (cust_id) REFERENCES dbo.CUSTOMER(cust_id),
    CONSTRAINT FK_ORDERS_EMPLOYEE FOREIGN KEY (emp_id) REFERENCES dbo.EMPLOYEE(emp_id),
    CONSTRAINT FK_ORDERS_PRODUCT FOREIGN KEY (prod_id) REFERENCES dbo.PRODUCT(prod_id)
);
CREATE INDEX IX_ORDERS_emp_date ON dbo.ORDERS (emp_id, date);
GO

-- ---------------- INTERACTIONS ----------------
CREATE TABLE dbo.INTERACTIONS (
    int_id          VARCHAR(30)   NOT NULL PRIMARY KEY,
    emp_id          VARCHAR(20)   NULL,
    int_name        VARCHAR(120)  NULL,
    int_date_time   DATETIME      NULL,
    int_type        VARCHAR(40)   NULL,
    product         VARCHAR(120)  NULL,
    details         NVARCHAR(MAX) NULL,
    status          VARCHAR(30)   NULL,
    CONSTRAINT FK_INTERACTIONS_EMPLOYEE FOREIGN KEY (emp_id) REFERENCES dbo.EMPLOYEE(emp_id)
);
CREATE INDEX IX_INTERACTIONS_emp_date ON dbo.INTERACTIONS (emp_id, int_date_time DESC);
GO

-- ---------------- LOGS ----------------
CREATE TABLE dbo.LOGS (
    req_id              VARCHAR(36)     NOT NULL PRIMARY KEY,
    session_id          VARCHAR(60)     NULL,
    question             NVARCHAR(MAX)   NULL,
    payload              NVARCHAR(MAX)   NULL,
    response              NVARCHAR(MAX)   NULL,
    date_time            DATETIME        NULL,
    agents_scratchpad     NVARCHAR(MAX)   NULL,
    tool_type             VARCHAR(60)     NULL,
    memory                NVARCHAR(MAX)   NULL,
    status                VARCHAR(30)     NULL,
    time_execution        FLOAT           NULL,
    response_time         FLOAT           NULL
);
CREATE INDEX IX_LOGS_session_date ON dbo.LOGS (session_id, date_time DESC);
GO
