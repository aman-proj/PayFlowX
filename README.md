<img width="1893" height="913" alt="Screenshot 2026-04-17 020024" src="https://github.com/user-attachments/assets/b98e259e-49f0-40aa-8b73-78cbf32d9e38" />

# PayFlowX
**Intelligent UPI Retry & Routing Engine**

PayFlowX is a robust, asynchronous backend simulation system and Next.js dashboard designed to mimic and solve real-world digital payment failures. It utilizes **exponential backoff** and **dynamic routing algorithms** to instantly detect network failures, switch to optimal bank gateways, and retry transactions without dropping the user.

---

## The Problem & Solution
In standard payment gateways (UPI, Cards), if a bank router (like SBI) goes down, thousands of transactions fail, resulting in revenue loss and frustrated users. 
**PayFlowX solves this by:**
1. **Detecting** failures in milliseconds. 
2. **Scoring** bank performance mathematically `score = success_rate - (latency * weight)`.
3. **Automatically routing** the failed transaction to the healthiest backup bank.
4. Executing safe, async **Exponential Backoffs** to prevent server overloads.

---

## System Architecture & Tech Stack

### 1. Backend API & Engine
- **FastAPI (Python):** Handles incoming web requests and powers the routing matrix.
- **SQLAlchemy + SQLite:** Embedded relational persistence layer for transactions and logs.

### 2. Async Workers
- **Celery:** Executes background jobs for safe retry attempts outside of the main API thread.
- **Redis:** The blazing-fast message broker powering the Celery queues.

### 3. Frontend Dashboard
- **Next.js (React 19):** Reactive frontend running locally on `localhost:3000`.
- **Vanilla CSS:** Custom dark-mode, glassmorphic UI avoiding bloat.

### 4. Containerization
- **Docker & Docker Compose:** Orchestrates the API, Redis, and Celery into one network.

---

## Setup & Installation

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (must be running)
- [Node.js](https://nodejs.org/en/) & npm

### 1. Start the Backend (Docker)
Open your terminal inside the root folder (`payFlowX`) and launch the Docker cluster:
```bash
docker-compose up -d --build
```
*This will automatically launch:*
- FastAPI Server (`http://localhost:8000`)
- Redis Database (`port 6379`)
- Celery Task Worker

### 2. Start the Frontend (Next.js)
Open a separate terminal window and run:
```bash
cd frontend
npm install
npm run dev
```
*The interactive dashboard will now be live at `http://localhost:3000`.*

---

## Using The Interface

Navigate to the [Next.js Dashboard](http://localhost:3000). You will see three things:
1. **Trigger Payment Button:** Click this to simulate a ₹999.00 payment processing.
2. **Live Routing Metrics:** Watch how the Engine continuously grades HDFC, ICICI, SBI, and AXIS banks based on their fake latencies and mock success rates.
3. **Live Transaction Stream:** See exactly when a payment goes from `INIT` -> `FAILED` -> `SWITCH BANK` -> `SUCCESS`!

---

## Core API Endpoints

Explore the full interactive documentation at the [Swagger UI Portal (`http://localhost:8000/docs`)](http://localhost:8000/docs).

### Initiating a transaction
**`POST /api/pay`**
```json
{
  "user_id": "user_123",
  "amount": 999.0
}
```
*Triggers the Celery Worker.*

### Checking Transaction Lifecycle
**`GET /api/pay/{transaction_id}`**
Returns the full retry timeline, showing exactly which banks failed and what attempts succeeded.

### Simulating an Outage (Demo Feature!)
**`POST /api/simulator/downtime?bank_name=SBI&is_down=true`**
Forcefully crash a bank server in the Simulator Engine. Watch the Next.js Dashboard automatically react by lowering SBI's score and routing all future retries away from it!

---

## Project Structure

```
payFlowX/
│
├── docker-compose.yml        # Orchestrates network
│
├── backend/                  # FastAPI & Celery Engine
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py           # API routes & setup
│       ├── routing.py        # Brain: Mathematical Routing & Scoring logic
│       ├── simulator.py      # Generates fake Bank outages & latencies
│       ├── tasks.py          # Celery Exponential Backoffs logic
│       ├── database.py       # SQLAlchemy setup
│       └── models.py         # SQLite DB schemas
│
└── frontend/                 # Next.js Application
    ├── package.json
    └── src/
        └── app/
            ├── page.tsx      # Dashboard UI (React)
            ├── layout.tsx    # App Shell
            └── globals.css   # Dark Mode styling
```
