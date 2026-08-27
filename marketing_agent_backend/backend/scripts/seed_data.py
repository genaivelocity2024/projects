"""
Seeds the database with the same synthetic dataset as scripts/seed_data.sql,
but through the project's own SQLAlchemy models — useful for local dev/test
where you don't want to hand-run T-SQL.

Usage:
    python -m scripts.seed_data
"""
from datetime import datetime

from app.db.models import Employee, Customer, Product, Order, Interaction, LogEntry
from app.db.session import Base, SessionLocal, engine


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # ---------------- PRODUCT ----------------
        products = [
            Product(prod_id="PROD-100", name="MarketPro CRM", version="3.2", category="CRM",
                    description="Core CRM platform for field sales teams.",
                    date=datetime(2025, 1, 15), approver="Deepak Rao"),
            Product(prod_id="PROD-200", name="SalesBoost Analytics", version="1.5", category="Analytics",
                    description="Sales performance analytics and dashboards.",
                    date=datetime(2025, 3, 10), approver="Deepak Rao"),
            Product(prod_id="PROD-300", name="FieldConnect Mobile", version="2.0", category="Mobile",
                    description="Mobile companion app for field visits/orders.",
                    date=datetime(2025, 6, 1), approver="Sneha Kulkarni"),
        ]

        # ---------------- EMPLOYEE ----------------
        # employee_tier per employee (used when building test payloads, not stored in DB):
        #   EMP-1001 -> "M1" (manager)   EMP-1002 -> "A2"
        #   EMP-1003 -> "A1"             EMP-1004 -> "A3"
        employees = [
            Employee(emp_id="EMP-1001", name="Ravi Sharma", email="ravi.sharma@company.com",
                     desgn="Regional Manager", area="Pune", client_id="CLIENT-01", prod_id="PROD-100"),
            Employee(emp_id="EMP-1002", name="Anita Deshmukh", email="anita.deshmukh@company.com",
                     desgn="Sales Executive", area="Pune", client_id="CLIENT-01", prod_id="PROD-100"),
            Employee(emp_id="EMP-1003", name="Suresh Patil", email="suresh.patil@company.com",
                     desgn="Sales Executive", area="Mumbai", client_id="CLIENT-01", prod_id="PROD-200"),
            Employee(emp_id="EMP-1004", name="Meena Iyer", email="meena.iyer@company.com",
                     desgn="Sales Executive", area="Bangalore", client_id="CLIENT-01", prod_id="PROD-300"),
        ]

        # ---------------- CUSTOMER ----------------
        # Two "Jhon"s, same area (Pune), different owners -> disambiguation test.
        customers = [
            Customer(cust_id="CUST-2001", name="Jhon Kamble", email="jhon.kamble@example.com",
                     area="Pune", empl_id="EMP-1002", DOJ=datetime(2024, 2, 10)),
            Customer(cust_id="CUST-2002", name="Jhon Shinde", email="jhon.shinde@example.com",
                     area="Pune", empl_id="EMP-1001", DOJ=datetime(2024, 5, 22)),
            Customer(cust_id="CUST-2003", name="Priya Nair", email="priya.nair@example.com",
                     area="Mumbai", empl_id="EMP-1003", DOJ=datetime(2023, 11, 1)),
            Customer(cust_id="CUST-2004", name="Amit Verma", email="amit.verma@example.com",
                     area="Bangalore", empl_id="EMP-1004", DOJ=datetime(2024, 1, 18)),
            Customer(cust_id="CUST-2005", name="Sunita Rao", email="sunita.rao@example.com",
                     area="Pune", empl_id="EMP-1002", DOJ=datetime(2023, 9, 30)),
        ]

        # ---------------- ORDERS ----------------
        # Spread across Jul/Aug 2026 for EMP-1002 -> monthly aggregation tests.
        orders = [
            Order(invoice_num="INV-30001", cust_id="CUST-2001", mat_desc="CRM License - Annual",
                  quantity=1, amount=15000, date=datetime(2026, 7, 5), emp_id="EMP-1002", prod_id="PROD-100"),
            Order(invoice_num="INV-30002", cust_id="CUST-2005", mat_desc="CRM Add-on Module",
                  quantity=2, amount=5000, date=datetime(2026, 7, 20), emp_id="EMP-1002", prod_id="PROD-100"),
            Order(invoice_num="INV-30003", cust_id="CUST-2001", mat_desc="CRM License Renewal",
                  quantity=1, amount=16000, date=datetime(2026, 8, 10), emp_id="EMP-1002", prod_id="PROD-100"),
            Order(invoice_num="INV-30004", cust_id="CUST-2003", mat_desc="Analytics Package",
                  quantity=1, amount=20000, date=datetime(2026, 8, 2), emp_id="EMP-1003", prod_id="PROD-200"),
            Order(invoice_num="INV-30005", cust_id="CUST-2004", mat_desc="Mobile App License",
                  quantity=3, amount=9000, date=datetime(2026, 8, 15), emp_id="EMP-1004", prod_id="PROD-300"),
        ]

        # ---------------- INTERACTIONS ----------------
        # Two calls with "Jhon Kamble" -> validates "last call" picks the
        # more recent one (2026-08-10), not the earlier one (2026-08-01).
        interactions = [
            Interaction(int_id="INT-4001", emp_id="EMP-1002", int_name="Jhon Kamble",
                        int_date_time=datetime(2026, 8, 1, 10, 0), int_type="call", product="MarketPro CRM",
                        details="Discussed renewal pricing options.", status="closed"),
            Interaction(int_id="INT-4002", emp_id="EMP-1002", int_name="Jhon Kamble",
                        int_date_time=datetime(2026, 8, 10, 15, 30), int_type="call", product="MarketPro CRM",
                        details="Confirmed renewal; needs follow-up on invoice copy.", status="follow_up_needed"),
            Interaction(int_id="INT-4003", emp_id="EMP-1001", int_name="Jhon Shinde",
                        int_date_time=datetime(2026, 8, 5, 11, 0), int_type="email", product="MarketPro CRM",
                        details="Sent product brochure and pricing sheet.", status="open"),
            Interaction(int_id="INT-4004", emp_id="EMP-1002", int_name="Sunita Rao",
                        int_date_time=datetime(2026, 7, 25, 9, 0), int_type="visit", product="MarketPro CRM",
                        details="Onsite demo of the CRM add-on module.", status="closed"),
            Interaction(int_id="INT-4005", emp_id="EMP-1003", int_name="Priya Nair",
                        int_date_time=datetime(2026, 8, 2, 14, 0), int_type="call", product="SalesBoost Analytics",
                        details="Walkthrough of the analytics dashboard.", status="closed"),
            Interaction(int_id="INT-4006", emp_id="EMP-1004", int_name="Amit Verma",
                        int_date_time=datetime(2026, 8, 14, 16, 0), int_type="visit", product="FieldConnect Mobile",
                        details="Onboarding session for the mobile app.", status="closed"),
        ]

        # ---------------- LOGS ----------------
        # Prior-turn context for two sessions, so a live second turn can be
        # used to validate the Follow-up Tool (app/agents/follow_up_tool.py).
        logs = [
            LogEntry(
                req_id="a1111111-1111-1111-1111-111111111111",
                session_id="SESS-9001",
                question="What was my last call with Jhon Kamble?",
                payload='{"employee_id":"EMP-1002","employee_name":"Anita Deshmukh","employee_tier":"A2",'
                        '"question":"What was my last call with Jhon Kamble?","area":"Pune","country":"IN",'
                        '"datetime":"2026-08-18T09:00:00","session_id":"SESS-9001"}',
                response="Your last call with Jhon Kamble was on 10 Aug 2026 — you confirmed the renewal "
                         "and still need to follow up on the invoice copy.",
                date_time=datetime(2026, 8, 18, 9, 0, 5),
                agents_scratchpad='{"tool":"daily_activity_tool","interaction_id":"INT-4002"}',
                tool_type="daily_activity_tool",
                memory="Last call with Jhon Kamble was 2026-08-10, status follow_up_needed, about invoice copy.",
                status="DONE",
                time_execution=0.85,
                response_time=1.20,
            ),
            LogEntry(
                req_id="a2222222-2222-2222-2222-222222222222",
                session_id="SESS-9002",
                question="How many orders did I close this month?",
                payload='{"employee_id":"EMP-1003","employee_name":"Suresh Patil","employee_tier":"A1",'
                        '"question":"How many orders did I close this month?","area":"Mumbai","country":"IN",'
                        '"datetime":"2026-08-18T09:05:00","session_id":"SESS-9002"}',
                response="You have closed 1 order this month for a total value of 20,000.",
                date_time=datetime(2026, 8, 18, 9, 5, 4),
                agents_scratchpad='{"tool":"db_tool","raw_result":{"count":1,"total_amount":20000.0}}',
                tool_type="db_tool",
                memory="This month orders: count=1, total=20000",
                status="DONE",
                time_execution=0.62,
                response_time=0.95,
            ),
        ]

        db.add_all(products)
        db.add_all(employees)
        db.add_all(customers)
        db.add_all(orders)
        db.add_all(interactions)
        db.add_all(logs)
        db.commit()

        print(
            f"Seeded {len(products)} products, {len(employees)} employees, "
            f"{len(customers)} customers, {len(orders)} orders, "
            f"{len(interactions)} interactions, {len(logs)} log rows."
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed()
