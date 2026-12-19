import React, { useEffect, useState } from 'react';
import { Gauge, Play } from 'lucide-react';
import { api } from '../services/api';

export default function BenchmarkLabPage({ onNotify }) {
  const [runs, setRuns] = useState([]);
  const [includeGroq, setIncludeGroq] = useState(false);
  const [running, setRunning] = useState(false);

  const load = async () => {
    try {
      const res = await api.listBenchmarks();
      if (res.success) setRuns(res.data.benchmarks || []);
    } catch (e) {
      onNotify?.(e.message, 'error');
    }
  };

  useEffect(() => { load(); }, []);

  const runNow = async () => {
    setRunning(true);
    try {
      const res = await api.runBenchmark(includeGroq);
      onNotify?.(res.result, res.success ? 'success' : 'error');
      await load();
    } catch (e) {
      onNotify?.(e.message, 'error');
    } finally {
      setRunning(false);
    }
  };

  const latest = runs[0];

  return (
    <div className="stack">
      <div className="page-header">
        <div>
          <h1 className="page-title">Benchmark Lab</h1>
          <p className="page-subtitle">Measured latency and health checks across storage, companion, monitoring, discovery, and Groq API.</p>
        </div>
        <div className="row">
          <label className="row" style={{ fontSize: 12.5, gap: 6 }}>
            <input type="checkbox" checked={includeGroq} onChange={(e) => setIncludeGroq(e.target.checked)} />
            Include live Groq API probe
          </label>
          <button type="button" className="btn btn-primary" onClick={runNow} disabled={running}>
            <Play size={14} /> {running ? 'Running...' : 'Run Benchmark'}
          </button>
        </div>
      </div>

      {latest && (
        <div className="card-white">
          <div className="card-title">
            <span className="row"><Gauge size={16} color="var(--accent)" /> Latest Run — {latest.created_at?.slice(0, 19).replace('T', ' ')}</span>
            <span className="badge badge-success">{latest.metrics.passed}/{latest.metrics.total_checks} Passed • Avg {latest.metrics.avg_latency_ms} ms</span>
          </div>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Check</th><th>Status</th><th>Latency</th><th>Measured Detail</th></tr></thead>
              <tbody>
                {(latest.metrics.checks || []).map((c, idx) => (
                  <tr key={idx}>
                    <td style={{ fontWeight: 500 }}>{c.name}</td>
                    <td><span className={`badge ${c.status === 'passed' ? 'badge-success' : c.status === 'failed' ? 'badge-danger' : 'badge-warning'}`}>{c.status}</span></td>
                    <td className="mono">{c.latency_ms} ms</td>
                    <td className="muted">{c.detail}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="card-white">
        <div className="card-title">History ({runs.length})</div>
        {runs.length === 0 ? <div className="empty-state">No benchmark runs yet.</div> : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Timestamp</th><th>Passed</th><th>Avg Latency</th></tr></thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.id}>
                    <td className="mono">{r.created_at?.slice(0, 19).replace('T', ' ')}</td>
                    <td>{r.metrics.passed} / {r.metrics.total_checks}</td>
                    <td className="mono">{r.metrics.avg_latency_ms} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
