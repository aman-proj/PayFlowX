from fastapi import FastAPI, Depends, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from uuid import uuid4
from pydantic import BaseModel
from typing import List
from . import models, database, simulator, tasks

app = FastAPI(title="PayFlowX API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class PaymentRequest(BaseModel):
    user_id: str
    amount: float

@app.post("/api/pay")
def initiate_payment(payment: PaymentRequest, db: Session = Depends(database.get_db)):
    tx_id = str(uuid4())
    new_tx = models.Transaction(
        id=tx_id,
        user_id=payment.user_id,
        amount=payment.amount,
        status="INIT"
    )
    db.add(new_tx)
    db.commit()
    db.refresh(new_tx)
    
    # Trigger Async Payment Processing
    tasks.process_payment_task.delay(tx_id, 1, [])
    
    return {"transaction_id": tx_id, "status": "INIT"}

@app.get("/api/pay/{transaction_id}")
def get_transaction_status(transaction_id: str, db: Session = Depends(database.get_db)):
    tx = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
        
    logs = db.query(models.RetryLog).filter(models.RetryLog.transaction_id == transaction_id).all()
    
    return {
        "id": tx.id,
        "amount": tx.amount,
        "status": tx.status,
        "current_bank": tx.current_bank,
        "retry_count": tx.retry_count,
        "logs": [{"attempt": l.attempt_number, "bank": l.bank_used, "result": l.result} for l in logs]
    }

@app.get("/api/metrics")
def get_bank_metrics(db: Session = Depends(database.get_db)):
    metrics = db.query(models.BankMetric).all()
    return metrics

@app.post("/api/simulator/downtime")
def toggle_bank_downtime(bank_name: str, is_down: bool):
    simulator.BankSimulator.trigger_downtime(bank_name, is_down)
    return {"message": f"Bank {bank_name} downtime set to {is_down}"}

@app.get("/api/transactions")
def list_transactions(db: Session = Depends(database.get_db)):
    txs = db.query(models.Transaction).order_by(models.Transaction.created_at.desc()).limit(50).all()
    return txs
