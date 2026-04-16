from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func
from .database import Base

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, index=True)
    amount = Column(Float)
    status = Column(String, default="INIT") # INIT, PROCESSING, SUCCESS, FAILED, FINAL_FAIL
    current_bank = Column(String, nullable=True)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class RetryLog(Base):
    __tablename__ = "retry_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    transaction_id = Column(String, index=True)
    attempt_number = Column(Integer)
    bank_used = Column(String)
    result = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BankMetric(Base):
    __tablename__ = "bank_metrics"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    bank_name = Column(String, unique=True, index=True)
    success_rate = Column(Float, default=100.0)
    avg_latency = Column(Float, default=0.0)
    failure_count = Column(Integer, default=0)
    total_transactions = Column(Integer, default=0)
