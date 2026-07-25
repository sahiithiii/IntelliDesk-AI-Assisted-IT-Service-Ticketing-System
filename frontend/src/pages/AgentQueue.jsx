import { useEffect, useState } from "react";
import { listTickets } from "../api/client";
import TicketList from "../components/TicketList";
import { useAuth } from "../context/AuthContext";

const STATUSES = ["Open", "In Progress", "Resolved", "Closed"];

export default function AgentQueue() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState(null);
  const [error, setError] = useState("");
  const [statusFilter, setStatusFilter] = useState("");

  const load = () => {
    listTickets(statusFilter ? { status_filter: statusFilter } : {})
      .then(setTickets)
      .catch(() => setError("Could not load your queue."));
  };

  useEffect(() => { load(); /* eslint-disable-next-line */ }, [statusFilter]);

  const openCount = tickets?.filter((t) => t.status === "Open").length ?? 0;
  const breachedCount = tickets?.filter((t) => t.sla_breached).length ?? 0;

  return (
    <div>
      <div className="page-header">
        <span className="page-eyebrow">{user?.queue} queue</span>
        <h1 className="page-title">My queue</h1>
        <p className="page-subtitle">Tickets routed to you based on category. Update status as you work them.</p>
      </div>

      <div className="stat-grid" style={{ gridTemplateColumns: "repeat(3, 1fr)" }}>
        <div className="card stat-card">
          <div className="stat-label">Assigned to you</div>
          <div className="stat-value">{tickets?.length ?? "—"}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">Open</div>
          <div className="stat-value">{openCount}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">SLA breached</div>
          <div className="stat-value" style={{ color: breachedCount ? "var(--priority-critical)" : undefined }}>
            {breachedCount}
          </div>
        </div>
      </div>

      <div className="filter-bar">
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {tickets === null ? (
        <div className="loading-screen" style={{ height: 200 }}><div className="spinner" /></div>
      ) : (
        <TicketList
          tickets={tickets}
          emptyTitle="Queue is empty"
          emptyBody="Nothing assigned to you right now — nice work staying on top of it."
        />
      )}
    </div>
  );
}
