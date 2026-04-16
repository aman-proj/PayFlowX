import random
import time

banks_config = {
    "HDFC": {"success_rate": 0.90, "latency_ms": 100, "down": False},
    "ICICI": {"success_rate": 0.95, "latency_ms": 200, "down": False},
    "SBI": {"success_rate": 0.80, "latency_ms": 500, "down": False},
    "AXIS": {"success_rate": 0.85, "latency_ms": 150, "down": False},
}

class BankSimulator:
    @staticmethod
    def process_payment(bank_name: str, amount: float):
        """Simulates processing a payment with a specific bank gateway."""
        if bank_name not in banks_config:
            return {"status": "HARD_FAIL", "latency_ms": 0, "message": "Unknown Bank"}
        
        config = banks_config[bank_name]
        
        # Simulate Network Latency
        latency = config["latency_ms"] + random.randint(-50, 100)
        time.sleep(latency / 1000.0) # Convert ms to seconds
        
        if config["down"]:
            return {"status": "BANK_DOWN", "latency_ms": latency, "message": "Bank server is down"}
            
        if latency > 600:
            return {"status": "TIMEOUT", "latency_ms": latency, "message": "Gateway timeout"}
            
        success_roll = random.random()
        if success_roll <= config["success_rate"]:
            return {"status": "SUCCESS", "latency_ms": latency, "message": "Transaction successful"}
        else:
            # Randomly classify failure as SOFT or HARD
            fail_type = random.choices(["SOFT_FAIL", "HARD_FAIL"], weights=[0.8, 0.2])[0]
            return {"status": fail_type, "latency_ms": latency, "message": f"Bank returned {fail_type}"}

    @staticmethod
    def trigger_downtime(bank_name: str, is_down: bool):
        if bank_name in banks_config:
            banks_config[bank_name]["down"] = is_down
