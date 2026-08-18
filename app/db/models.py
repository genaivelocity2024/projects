"""
ORM models — one-to-one with the boxes in Dia. 2 (Data Flow Diagram):
EMPLOYEE -> CUSTOMER -> ORDERS
         -> INTERACTIONS
         -> VECTORDB (product_details, Policy_details)  [not relational, see vector_db_service]
PRODUCT is referenced by VECTORDB, ORDERS and EMPLOYEE.
LOGS is the audit / memory trail used by the Follow-up Tool and for analytics.
"""
from datetime import datetime

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.db.session import Base


class Employee(Base):
    __tablename__ = "EMPLOYEE"

    emp_id = Column(String(20), primary_key=True)
    name = Column(String(120), nullable=False)
    email = Column(String(120))
    desgn = Column(String(80))          # designation
    area = Column(String(80), index=True)
    client_id = Column(String(20))
    prod_id = Column(String(20), ForeignKey("PRODUCT.prod_id"))

    product = relationship("Product", back_populates="employees")
    interactions = relationship("Interaction", back_populates="employee")
    orders = relationship("Order", back_populates="employee")
    customers = relationship("Customer", back_populates="employee")


class Customer(Base):
    __tablename__ = "CUSTOMER"

    cust_id = Column(String(20), primary_key=True)
    name = Column(String(120), nullable=False, index=True)   # e.g. "Jhon Kamble"
    email = Column(String(120))
    area = Column(String(80), index=True)
    empl_id = Column(String(20), ForeignKey("EMPLOYEE.emp_id"))
    DOJ = Column(DateTime)

    employee = relationship("Employee", back_populates="customers")
    orders = relationship("Order", back_populates="customer")


class Product(Base):
    __tablename__ = "PRODUCT"

    prod_id = Column(String(20), primary_key=True)
    name = Column(String(120), nullable=False, index=True)
    version = Column(String(20))
    category = Column(String(80))
    description = Column(Text)
    date = Column(DateTime)
    approver = Column(String(120))

    employees = relationship("Employee", back_populates="product")
    orders = relationship("Order", back_populates="product")


class Order(Base):
    __tablename__ = "ORDERS"

    invoice_num = Column(String(30), primary_key=True)
    cust_id = Column(String(20), ForeignKey("CUSTOMER.cust_id"))
    mat_desc = Column(String(255))
    quantity = Column(Integer)
    amount = Column(Float)
    date = Column(DateTime)
    emp_id = Column(String(20), ForeignKey("EMPLOYEE.emp_id"))
    prod_id = Column(String(20), ForeignKey("PRODUCT.prod_id"))

    customer = relationship("Customer", back_populates="orders")
    employee = relationship("Employee", back_populates="orders")
    product = relationship("Product", back_populates="orders")


class Interaction(Base):
    __tablename__ = "INTERACTIONS"

    int_id = Column(String(30), primary_key=True)
    emp_id = Column(String(20), ForeignKey("EMPLOYEE.emp_id"), index=True)
    int_name = Column(String(120))          # e.g. customer / contact name ("Jhon Kamble")
    int_date_time = Column(DateTime, default=datetime.utcnow, index=True)
    int_type = Column(String(40))           # call, email, visit, ticket...
    product = Column(String(120))
    details = Column(Text)
    status = Column(String(30))             # open, closed, follow_up_needed...

    employee = relationship("Employee", back_populates="interactions")


class LogEntry(Base):
    """
    Session memory + audit trail. Powers the Follow-up Tool (standalone vs
    follow-up detection reads recent rows for the same session_id) and gives
    full observability into which tool handled a query and how long it took.
    """
    __tablename__ = "LOGS"

    req_id = Column(String(36), primary_key=True)
    session_id = Column(String(60), index=True)
    question = Column(Text)
    payload = Column(Text)                  # raw JSON of the FE payload
    response = Column(Text, nullable=True)
    date_time = Column(DateTime, default=datetime.utcnow)
    agents_scratchpad = Column(Text, nullable=True)   # intermediate reasoning / tool trace
    tool_type = Column(String(60), nullable=True)     # which tool handled it
    memory = Column(Text, nullable=True)              # condensed context carried to next turn
    status = Column(String(30), default="RECEIVED")   # RECEIVED / PROCESSING / DONE / ERROR
    time_execution = Column(Float, nullable=True)      # seconds spent in tool execution
    response_time = Column(Float, nullable=True)       # total end-to-end seconds
