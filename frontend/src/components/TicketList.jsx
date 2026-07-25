import { useNavigate } from "react-router-dom";
import { PriorityBadge, StatusBadge, SLAChip, priorityBorderColor } from "./Badges";

function timeAgo(dateStr) {
  const diffMs = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.floor(mins / 60);
  if (hrs < 24) return `${hrs}h ago`;
  const days = Math.floor(hrs / 24);
  return `${days}d ago`;
}

export default function TicketList({ tickets, emptyTitle = "No tickets here", emptyBody = "" }) {
  const navigate = useNavigate();

  if (!tickets || tickets.length === 0) {
    return (
      <div className="card">
        <div className="empty-state">
          <h3>{emptyTitle}</h3>
          <p>{emptyBody}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="ticket-list">
      {tickets.map((t) => (
        <div
          key={t.id}
          className="ticket-row"
          style={{ borderLeftColor: priorityBorderColor(t.priority) }}
          onClick={() => navigate(`/tickets/${t.id}`)}
        >
          <span className="ticket-id">#{String(t.id).padStart(4, "0")}</span>
          <div className="ticket-main">
            <div className="ticket-subject">{t.subject}</div>
            <div className="ticket-meta">
              {t.category} · submitted {timeAgo(t.created_at)}
            </div>
          </div>
          <div className="ticket-side">
            <PriorityBadge priority={t.priority} />
            <StatusBadge status={t.status} />
            <SLAChip ticket={t} />
          </div>
        </div>
      ))}
    </div>
  );
}
