import { useState } from "react";
import { request } from "./api";

export const Badge = ({ value }) => <span className={`badge ${value}`}>{value.replace("_", " ")}</span>;

export function Tiles({ stats }) {
  const tiles = [["Calls analysed", stats.total_calls], ["Safe calls", stats.safe_calls],
    ["Needs review", stats.needs_review], ["Failed calls", stats.failed_calls],
    ["Violations", stats.violations], ["Critical alerts", stats.critical_alerts]];
  return <div className="tiles">{tiles.map(([label, n]) =>
    <div className="card tile" key={label}><b>{n}</b><span>{label}</span></div>)}</div>;
}

export function Categories({ data }) {
  const max = Math.max(1, ...data.map((d) => d.count));
  return <section className="card"><h2>Violations by category</h2>
    {data.length === 0 && <p className="muted">No violations yet.</p>}
    {data.map((d) => <div className="bar" key={d.category}><span>{d.category.replaceAll("_", " ")}</span>
      <div><i style={{ width: `${(100 * d.count) / max}%` }} /></div><span>{d.count}</span></div>)}
  </section>;
}

export function Agents({ data }) {
  return <section className="card scroll"><h2>Agent performance</h2><table>
    <thead><tr><th>Agent</th><th>Calls</th><th>Failed</th><th>Average risk</th></tr></thead>
    <tbody>{data.map((a) => <tr key={a.agent_id}><td>{a.agent_id}</td><td>{a.calls}</td><td>{a.failed}</td><td>{a.average_risk}</td></tr>)}</tbody>
  </table></section>;
}

const SAMPLE = () => JSON.stringify({ call_id: `CALL-${Date.now().toString(36)}`, agent_id: "AGENT01", customer_id: "USER01",
  transcript: [{ speaker: "customer", text: "I want to know my account balance." },
    { speaker: "agent", text: "Your account number is 123456789 and your balance is ₹50,000." }] }, null, 2);

export function Submit({ onDone }) {
  const [text, setText] = useState(SAMPLE);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function send() {
    setBusy(true); setError("");
    try {
      const audit = await request("/api/calls", { method: "POST", headers: { "Content-Type": "application/json" }, body: text });
      onDone(audit);
    } catch (e) { setError(e.message); }
    setBusy(false);
  }
  return <section className="card"><h2>Audit a transcript</h2>
    <textarea aria-label="Call JSON" value={text} onChange={(e) => setText(e.target.value)} />
    <div className="row"><button onClick={send} disabled={busy}>{busy ? "Auditing..." : "Run audit"}</button>
      <button onClick={() => setText(SAMPLE())}>New sample</button></div>
    {error && <p className="error" role="alert">{error}</p>}
  </section>;
}

export function Detail({ audit }) {
  if (!audit) return <section className="card"><h2>Audit detail</h2><p className="muted">Select a call from the history.</p></section>;
  return <section className="card"><h2>Call audit: {audit.call_id}</h2>
    <p><Badge value={audit.compliance_status} /> <Badge value={audit.risk_level} /> score {audit.risk_score}</p>
    {audit.violations.map((v, i) => <p key={i}><Badge value={v.severity} /> <b>{v.category.replaceAll("_", " ")}</b> ({v.rule_id}, turn {v.turn_index + 1}): {v.description}</p>)}
    {audit.recommended_actions.map((a) => <p key={a}>→ {a}</p>)}
    <h2>Masked transcript</h2>
    {audit.transcript.map((t, i) => <div className="turn" key={i}><b>{t.speaker}:</b> {t.text}</div>)}
    <p><a href={`/api/calls/${encodeURIComponent(audit.call_id)}/report`}>Download audit report</a></p>
  </section>;
}

export function History({ data, filters, setFilters, onPick }) {
  const set = (key) => (e) => setFilters({ ...filters, [key]: e.target.value, offset: 0 });
  return <section className="card scroll"><h2>Audit history ({data.total})</h2>
    <div className="row">
      <input placeholder="Search call or agent ID" value={filters.q} onChange={set("q")} />
      <select aria-label="Status" value={filters.status} onChange={set("status")}>
        <option value="">All statuses</option><option value="FAILED">Failed</option><option value="NEEDS_REVIEW">Needs review</option><option value="PASSED">Passed</option></select>
      <select aria-label="Risk" value={filters.risk} onChange={set("risk")}>
        <option value="">All risk levels</option>{["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"].map((r) => <option key={r}>{r}</option>)}</select>
      <button disabled={filters.offset === 0} onClick={() => setFilters({ ...filters, offset: Math.max(0, filters.offset - 20) })}>Newer</button>
      <button disabled={filters.offset + 20 >= data.total} onClick={() => setFilters({ ...filters, offset: filters.offset + 20 })}>Older</button>
    </div>
    <table><thead><tr><th>Call</th><th>Agent</th><th>Status</th><th>Risk</th><th>Violations</th><th>Audited (UTC)</th></tr></thead>
      <tbody className="pick">{data.items.map((a) => <tr key={a.call_id} tabIndex={0} onClick={() => onPick(a)} onKeyDown={(e) => e.key === "Enter" && onPick(a)}>
        <td>{a.call_id}</td><td>{a.agent_id}</td><td><Badge value={a.compliance_status} /></td><td><Badge value={a.risk_level} /></td>
        <td>{a.violations.length}</td><td>{a.created_at.slice(0, 19).replace("T", " ")}</td></tr>)}</tbody></table>
  </section>;
}
