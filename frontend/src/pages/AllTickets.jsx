import { useEffect, useState } from "react";
import { listTickets } from "../api/client";
import TicketList from "../components/TicketList";

const STATUSES = ["Open", "In Progress", "Resolved", "Closed"];
const CATEGORIES = ["Password Reset", "VPN", "Hardware", "Software", "Access Request", "Network"];

export default function AllTickets() {
  const [tickets, setTickets] = useState(null);
  const [error, setError] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  useEffect(() => {
    const params = {};
    if (statusFilter) params.status_filter = statusFilter;
    if (categoryFilter) params.category_filter = categoryFilter;
    listTickets(params)
      .then(setTickets)
      .catch(() => setError("Could not load tickets."));
  }, [statusFilter, categoryFilter]);

  return (
    <div>
      <div className="page-header">
        <span className="page-eyebrow">Organization-wide</span>
        <h1 className="page-title">All tickets</h1>
        <p className="page-subtitle">Every ticket across every queue. Open one to reassign or override triage.</p>
      </div>

      <div className="filter-bar">
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All statuses</option>
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
        <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
          <option value="">All categories</option>
          {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {tickets === null ? (
        <div className="loading-screen" style={{ height: 200 }}><div className="spinner" /></div>
      ) : (
        <TicketList tickets={tickets} emptyTitle="No tickets match" emptyBody="Try clearing your filters." />
      )}
    </div>
  );
}
