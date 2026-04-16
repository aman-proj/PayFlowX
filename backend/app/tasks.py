import os
from celery import Celery
from .database import SessionLocal, engine, Base
from .models import Transaction, RetryLog, BankMetric
from .simulator import BankSimulator
from .routing import RoutingEngine
import time

Base.metadata.create_all(bind=engine)

redis_url = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
celery_app = Celery("payflow_tasks", broker=redis_url, backend=redis_url)

def update_bank_metrics(db, bank_name, status, latency_ms):
    metric = db.query(BankMetric).filter(BankMetric.bank_name == bank_name).first()
    if not metric:
        metric = BankMetric(bank_name=bank_name)
        db.add(metric)
        db.commit()
        db.refresh(metric)
    
    metric.total_transactions += 1
    
    # Running average for latency
    metric.avg_latency = ((metric.avg_latency * (metric.total_transactions - 1)) + latency_ms) / metric.total_transactions
    
    if status == "SUCCESS":
        # Recalculate success rate roughly
        metric.success_rate = ((metric.total_transactions - metric.failure_count) / metric.total_transactions) * 100
    else:
        metric.failure_count += 1
        metric.success_rate = ((metric.total_transactions - metric.failure_count) / metric.total_transactions) * 100
        
    db.commit()


@celery_app.task(bind=True, max_retries=5)
def process_payment_task(self, transaction_id: str, attempt: int = 1, exclude_banks: list = None):
    db = SessionLocal()
    if exclude_banks is None:
        exclude_banks = []
        
    # Get transaction
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        db.close()
        return "Transaction not found"
        
    if txn.status in ["SUCCESS", "FINAL_FAIL"]:
        db.close()
        return f"Transaction already finalized: {txn.status}"
        
    # Intelligent Routing Phase
    action = "START"
    if attempt > 1:
        # Determine Routing Action based on last failed log
        last_log = db.query(RetryLog).filter(RetryLog.transaction_id == transaction_id).order_by(RetryLog.attempt_number.desc()).first()
        if last_log:
            action = RoutingEngine.classify_failure(last_log.result)
    
    # Decide which bank to use
    if action in ["START", "SWITCH_BANK", "RETRY_SWITCH"]:
        selected_bank = RoutingEngine.get_best_bank(db, exclude_banks)
    elif action == "RETRY_SAME":
        selected_bank = txn.current_bank
    else:
        # HARD FAIL -> Stop
        txn.status = "FINAL_FAIL"
        db.commit()
        db.close()
        return "Final Failure reached"
        
    txn.current_bank = selected_bank
    txn.retry_count = attempt - 1
    txn.status = "PROCESSING"
    db.commit()
    
    # Process Payment via Simulator
    response = BankSimulator.process_payment(selected_bank, txn.amount)
    
    # Log Attempt
    log = RetryLog(
        transaction_id=transaction_id,
        attempt_number=attempt,
        bank_used=selected_bank,
        result=response["status"]
    )
    db.add(log)
    
    # Update Metrics
    update_bank_metrics(db, selected_bank, response["status"], response["latency_ms"])
    
    action_next = RoutingEngine.classify_failure(response["status"])
    
    if action_next == "DONE":
        txn.status = "SUCCESS"
        db.commit()
        db.close()
        return "Transaction Successful"
        
    elif action_next == "STOP" or attempt >= self.max_retries:
        txn.status = "FINAL_FAIL"
        db.commit()
        db.close()
        return "Transaction Failed Unrecoverably"
    
    else:
        # Needs Retry -> Execute Exponential Backoff
        txn.status = "FAILED"
        if action_next in ["SWITCH_BANK", "RETRY_SWITCH"]:
            exclude_banks.append(selected_bank)
            
        db.commit()
        db.close()
        
        # Calculate Backoff (base 2 seconds)
        delay = 2 * (2 ** (attempt - 1))
        self.retry(countdown=delay, kwargs={
            "transaction_id": transaction_id,
            "attempt": attempt + 1,
            "exclude_banks": exclude_banks
        })
