"use client";

import { useEffect, useState } from "react";

interface Transaction {
  id: string;
  user_id: string;
  amount: number;
  status: string;
  current_bank: string;
  retry_count: number;
}

interface BankMetric {
  bank_name: string;
  success_rate: number;
  avg_latency: number;
  failure_count: number;
  total_transactions: number;
}

export default function Dashboard() {
  const [metrics, setMetrics] = useState<BankMetric[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loading, setLoading] = useState(false);

  const fetchData = async () => {
    try {
      const resMetrics = await fetch("http://localhost:8000/api/metrics");
      const dataMetrics = await resMetrics.json();
      setMetrics(dataMetrics);

      const resTxs = await fetch("http://localhost:8000/api/transactions");
      const dataTxs = await resTxs.json();
      setTransactions(dataTxs);
    } catch (e) {
      console.error("Fetch error", e);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 2000);
    return () => clearInterval(interval);
  }, []);

  const triggerPayment = async () => {
    setLoading(true);
    try {
      await fetch("http://localhost:8000/api/pay", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_id: "user_" + Math.floor(Math.random() * 1000), amount: 999.0 }),
      });
      fetchData();
    } finally {
      setLoading(false);
    }
  };

  const totalTxs = metrics.reduce((acc, curr) => acc + curr.total_transactions, 0);
  const totalFails = metrics.reduce((acc, curr) => acc + curr.failure_count, 0);
  const globalSuccessRate = totalTxs > 0 ? (((totalTxs - totalFails) / totalTxs) * 100).toFixed(1) : "100.0";

  return (
    <div className="dashboard-container">
      <div className="header">
        <h1>PayFlowX Dashboard</h1>
        <button className="btn-primary" onClick={triggerPayment} disabled={loading}>
          {loading ? "Processing..." : "Trigger Payment"}
        </button>
      </div>

      <div className="metrics-grid">
        <div className="metric-card">
          <h3>Total Transactions</h3>
          <div className="value">{totalTxs}</div>
        </div>
        <div className="metric-card">
          <h3>Live Success Rate</h3>
          <div className="value" style={{ color: "var(--success)" }}>{globalSuccessRate}%</div>
        </div>
        <div className="metric-card">
          <h3>Active Routes</h3>
          <div className="value" style={{ color: "var(--accent-blue)" }}>{metrics.length || 4}</div>
        </div>
      </div>

      <div className="data-section" style={{ marginBottom: "2rem" }}>
        <h2>Live Bank Routing Metrics</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>Bank Gateway</th>
              <th>Total Processed</th>
              <th>Success Rate</th>
              <th>Avg Latency (ms)</th>
              <th>Failures Mitigated</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map((m) => (
              <tr key={m.bank_name}>
                <td style={{ fontWeight: 600 }}>{m.bank_name}</td>
                <td>{m.total_transactions}</td>
                <td style={{ color: m.success_rate < 90 ? "var(--failed)" : "var(--success)" }}>
                  {m.success_rate.toFixed(1)}%
                </td>
                <td>{m.avg_latency.toFixed(0)} ms</td>
                <td>{m.failure_count}</td>
              </tr>
            ))}
            {metrics.length === 0 && (
              <tr>
                <td colSpan={5} style={{ textAlign: "center", color: "var(--text-secondary)" }}>
                  No data available. Trigger a payment!
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <div className="data-section">
        <h2>Live Transaction Stream</h2>
        <table className="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Current Bank Route</th>
              <th>Amount</th>
              <th>Retries Executed</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {transactions.map((tx) => (
              <tr key={tx.id}>
                <td style={{ fontFamily: "monospace", color: "var(--text-secondary)" }}>...{tx.id.slice(-8)}</td>
                <td style={{ fontWeight: "bold" }}>{tx.current_bank || "Pending"}</td>
                <td>₹{tx.amount.toFixed(2)}</td>
                <td>{tx.retry_count}</td>
                <td>
                  <span className={`status-badge status-${tx.status}`}>
                    {tx.status}
                  </span>
                </td>
              </tr>
            ))}
             {transactions.length === 0 && (
              <tr>
                <td colSpan={5} style={{ textAlign: "center", color: "var(--text-secondary)" }}>
                  No transactions yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
