from sqlalchemy.orm import Session
from .models import BankMetric

class RoutingEngine:
    @staticmethod
    def get_best_bank(db: Session, exclude_banks: list[str] = None):
        """
        Dynamically routes to the best-performing bank based on:
        score = success_rate - (latency * weight)
        """
        if exclude_banks is None:
            exclude_banks = []
            
        metrics = db.query(BankMetric).filter(BankMetric.bank_name.notin_(exclude_banks)).all()
        
        # Fallback if no metrics available or all excluded
        if not metrics:
            all_banks = ["HDFC", "ICICI", "SBI", "AXIS"]
            available = [b for b in all_banks if b not in exclude_banks]
            return available[0] if available else "HDFC"
            
        best_bank = None
        best_score = -9999.0
        
        # Latency weight is configurable (e.g. 1% success rate drop per 100ms)
        latency_weight = 0.05 
        
        for m in metrics:
            score = m.success_rate - (m.avg_latency * latency_weight)
            if score > best_score:
                best_score = score
                best_bank = m.bank_name
                
        return best_bank or "HDFC"
        
    @staticmethod
    def classify_failure(status: str) -> str:
        """
        Returns the action based on failure type:
        - TIMEOUT: RETRY_SAME
        - BANK_DOWN: SWITCH_BANK
        - SOFT_FAIL: RETRY_SWITCH
        - HARD_FAIL: STOP
        """
        mapping = {
            "TIMEOUT": "RETRY_SAME",
            "BANK_DOWN": "SWITCH_BANK",
            "SOFT_FAIL": "RETRY_SWITCH",
            "HARD_FAIL": "STOP",
            "SUCCESS": "DONE"
        }
        return mapping.get(status, "STOP")
