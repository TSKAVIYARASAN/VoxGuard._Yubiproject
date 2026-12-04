import { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { request } from "./api";
import { Agents, Categories, Detail, History, Submit, Tiles } from "./components";

function App() {
  const [stats, setStats] = useState(null);
  const [history, setHistory] = useState({ total: 0, items: [] });
  const [filters, setFilters] = useState({ q: "", status: "", risk: "", offset: 0 });
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const query = new URLSearchParams({ ...filters, limit: 20 });
      const [s, h] = await Promise.all([request("/api/analytics"), request(`/api/calls?${query}`)]);
      setStats(s); setHistory(h); setError("");
    } catch (e) { setError(e.message); }
  }, [filters]);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 5000);
    return () => clearInterval(timer);
  }, [refresh]);

  return <>
    <header><h1>VoxGuard</h1><p>AI voice agent safety and compliance monitoring</p></header>
    <main>
      {error && <p className="error" role="alert">{error}</p>}
      {stats && <><Tiles stats={stats} /><div className="two"><Categories data={stats.by_category} /><Agents data={stats.agents} /></div></>}
      <div className="two"><Submit onDone={(a) => { setSelected(a); refresh(); }} /><Detail audit={selected} /></div>
      <History data={history} filters={filters} setFilters={setFilters} onPick={setSelected} />
    </main>
  </>;
}

createRoot(document.getElementById("root")).render(<App />);
