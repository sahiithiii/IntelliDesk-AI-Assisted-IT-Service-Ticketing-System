import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listTickets } from "../api/client";
import TicketList from "../components/TicketList";

export default function MyTickets() {
  const [tickets, setTickets] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    listTickets()
      .then(setTickets)
      .catch(() => setError("Could not load your tickets."));
  }, []);

  return (
    <div>
      <div className="page-header" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <span className="page-eyebrow">Your requests</span>
          <h1 className="page-title">My tickets</h1>
          <p className="page-subtitle">Track the status and SLA of everything you've submitted.</p>
        </div>
        <Link to="/submit" className="btn btn-primary">+ New ticket</Link>
      </div>

      {error && <div className="banner banner-error">{error}</div>}

      {tickets === null ? (
        <div className="loading-screen" style={{ height: 200 }}><div className="spinner" /></div>
      ) : (
        <TicketList
          tickets={tickets}
          emptyTitle="No tickets yet"
          emptyBody="Submit your first ticket and we'll route it automatically."
        />
      )}
    </div>
  );
}
