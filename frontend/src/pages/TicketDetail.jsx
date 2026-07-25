import { useEffect, useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { getTicket, updateTicket, listUsers } from "../api/client";
import { PriorityBadge, StatusBadge, SLAChip } from "../components/Badges";
import { useAuth } from "../context/AuthContext";

const STATUSES = ["Open", "In Progress", "Resolved", "Closed"];
const CATEGORIES = ["Password Reset", "VPN", "Hardware", "Software", "Access Request", "Network"];
const PRIORITIES = ["Low", "Medium", "High", "Critical"];

function formatDateTime(d) {
  return new Date(d).toLocaleString(undefined, {
    month: "short", day: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

export default function TicketDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();
  const [ticket, setTicket] = useState(null);
  const [error, setError] = useState("");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);
  const [banner, setBanner] = useState("");
  const [agents, setAgents] = useState([]);

  const load = () => {
    getTicket(id)
      .then((t) => {
        setTicket(t);
        setNotes(t.resolution_notes || "");
      })
      .catch(() => setError("Could not load this ticket, or you don't have access to it."));
  };

  useEffect(() => { load(); /* eslint-disable-next-line */ }, [id]);

  useEffect(() => {
    if (user?.role === "admin") {
      listUsers("agent").then(setAgents).catch(() => {});
    }
  }, [user]);

  const canWork = user?.role === "agent" && ticket?.assigned_to === user.id;
  const isAdmin = user?.role === "admin";

  const doUpdate = async (payload, successMsg) => {
    setSaving(true);
    setBanner("");
    try {
      await updateTicket(id, payload);
      setBanner(successMsg);
      load();
    } catch (err) {
      setBanner(err.response?.data?.detail || "Update failed.");
    } finally {
      setSaving(false);
    }
  };

  if (error) {
    return (
      <div>
        <div className="banner banner-error">{error}</div>
        <Link to="/" className="btn btn-secondary">Back</Link>
      </div>
    );
  }

  if (!ticket) {
    return <div className="loading-screen" style={{ height: 300 }}><div className="spinner" /></div>;
  }

  return (
    <div>
      <div className="page-header">
        <span className="page-eyebrow">Ticket #{String(ticket.id).padStart(4, "0")}</span>
        <h1 className="page-title">{ticket.subject}</h1>
        <div style={{ display: "flex", gap: 8, marginTop: 12, alignItems: "center" }}>
          <PriorityBadge priority={ticket.priority} />
          <StatusBadge status={ticket.status} />
          <SLAChip ticket={ticket} />
          {ticket.escalated && <span className="badge" style={{ color: "var(--priority-critical)", background: "var(--priority-critical-soft)" }}>ESCALATED</span>}
          {ticket.category_overridden && <span className="badge" style={{ color: "var(--ink-600)", background: "var(--canvas)" }}>CATEGORY OVERRIDDEN</span>}
        </div>
      </div>

      {banner && <div className="banner banner-info">{banner}</div>}

      <div className="detail-grid">
        <div>
          <div className="card card-padded" style={{ marginBottom: 20 }}>
            <div className="section-title">Description</div>
            <p style={{ fontSize: 14, lineHeight: 1.6, color: "var(--ink-700)" }}>{ticket.description}</p>
            {ticket.attachment_path && (
              <div style={{ marginTop: 12 }}>
                <a href={`${import.meta.env.VITE_API_BASE_URL || "http://localhost:8000"}${ticket.attachment_path}`} target="_blank" rel="noreferrer">
                  View attachment
                </a>
              </div>
            )}

            <div style={{ marginTop: 18, paddingTop: 18, borderTop: "1px solid var(--border)" }}>
              <div className="section-title">AI triage</div>
              <div className="kv-row">
                <span className="kv-label">Predicted category</span>
                <span className="kv-value">{ticket.predicted_category || "—"}</span>
              </div>
              <div className="kv-row">
                <span className="kv-label">Predicted priority</span>
                <span className="kv-value">{ticket.predicted_priority || "—"}</span>
              </div>
              <div className="kv-row">
                <span className="kv-label">Model confidence</span>
                <span className="kv-value">{Math.round((ticket.classification_confidence || 0) * 100)}%</span>
              </div>
              <div className="confidence-bar-track">
                <div className="confidence-bar-fill" style={{ width: `${Math.round((ticket.classification_confidence || 0) * 100)}%` }} />
              </div>
            </div>
          </div>

          {canWork && (
            <div className="card card-padded" style={{ marginBottom: 20 }}>
              <div className="section-title">Work this ticket</div>
              <div className="field">
                <label>Status</label>
                <select
                  value={ticket.status}
                  onChange={(e) => doUpdate({ status: e.target.value }, `Status updated to ${e.target.value}.`)}
                  disabled={saving}
                >
                  {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                </select>
              </div>
              <div className="field">
                <label>Resolution notes</label>
                <textarea value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="What did you do to resolve this?" />
              </div>
              <button
                className="btn btn-primary"
                disabled={saving}
                onClick={() => doUpdate({ resolution_notes: notes }, "Resolution notes saved.")}
              >
                Save notes
              </button>
            </div>
          )}

          {isAdmin && (
            <div className="card card-padded" style={{ marginBottom: 20 }}>
              <div className="section-title">Admin controls</div>
              <div className="field">
                <label>Reassign to agent</label>
                <select
                  defaultValue=""
                  onChange={(e) => e.target.value && doUpdate({ assigned_to: Number(e.target.value) }, "Ticket reassigned.")}
                  disabled={saving}
                >
                  <option value="">Select an agent…</option>
                  {agents.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.name} ({a.queue}{a.is_senior ? ", senior" : ""})
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>Override category</label>
                <select
                  defaultValue=""
                  onChange={(e) => e.target.value && doUpdate({ category: e.target.value }, "Category overridden and ticket re-routed.")}
                  disabled={saving}
                >
                  <option value="">Change category…</option>
                  {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </div>
              <div className="field">
                <label>Override priority</label>
                <select
                  defaultValue=""
                  onChange={(e) => e.target.value && doUpdate({ priority: e.target.value }, "Priority updated and SLA recalculated.")}
                  disabled={saving}
                >
                  <option value="">Change priority…</option>
                  {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                </select>
              </div>
            </div>
          )}

          <div className="card card-padded">
            <div className="section-title">Audit log</div>
            {ticket.history.length === 0 ? (
              <p style={{ fontSize: 13, color: "var(--ink-600)" }}>No history yet.</p>
            ) : (
              ticket.history.slice().reverse().map((h) => (
                <div className="history-item" key={h.id}>
                  <div className="history-dot" />
                  <div>
                    <div>
                      <strong>{h.field_changed}</strong>
                      {h.old_value ? ` changed from ${h.old_value} to ${h.new_value}` : ` set to ${h.new_value}`}
                    </div>
                    <div className="history-time">{formatDateTime(h.timestamp)}</div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div>
          {ticket.kb_suggestion && (
            <div className="kb-card">
              <div className="kb-card-title">📄 Suggested KB article</div>
              <div className="kb-card-body">{ticket.kb_suggestion}</div>
            </div>
          )}

          <div className="card card-padded">
            <div className="section-title">Similar past tickets</div>
            {ticket.similar_tickets.length === 0 ? (
              <p style={{ fontSize: 13, color: "var(--ink-600)" }}>
                No similar resolved tickets found yet.
              </p>
            ) : (
              ticket.similar_tickets.map((s) => (
                <div className="similar-item" key={s.id}>
                  <div style={{ fontWeight: 600 }}>{s.subject}</div>
                  <div className="similar-sim">{Math.round(s.similarity * 100)}% similar</div>
                  {s.resolution_notes && (
                    <div style={{ color: "var(--ink-600)", marginTop: 4 }}>{s.resolution_notes}</div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
