const PRIORITY_MAP = {
  Critical: { color: "var(--priority-critical)", soft: "var(--priority-critical-soft)" },
  High: { color: "var(--priority-high)", soft: "var(--priority-high-soft)" },
  Medium: { color: "var(--priority-medium)", soft: "var(--priority-medium-soft)" },
  Low: { color: "var(--priority-low)", soft: "var(--priority-low-soft)" },
};

const STATUS_MAP = {
  Open: { color: "var(--status-open)", soft: "var(--status-open-soft)" },
  "In Progress": { color: "var(--status-progress)", soft: "var(--status-progress-soft)" },
  Resolved: { color: "var(--status-resolved)", soft: "var(--status-resolved-soft)" },
  Closed: { color: "var(--status-closed)", soft: "var(--status-closed-soft)" },
};

export function PriorityBadge({ priority }) {
  const cfg = PRIORITY_MAP[priority] || PRIORITY_MAP.Medium;
  return (
    <span className="badge" style={{ color: cfg.color, background: cfg.soft }}>
      <span className="badge-dot" style={{ background: cfg.color }} />
      {priority}
    </span>
  );
}

export function StatusBadge({ status }) {
  const cfg = STATUS_MAP[status] || STATUS_MAP.Open;
  return (
    <span className="badge" style={{ color: cfg.color, background: cfg.soft }}>
      <span className="badge-dot" style={{ background: cfg.color }} />
      {status}
    </span>
  );
}

export function priorityBorderColor(priority) {
  return (PRIORITY_MAP[priority] || PRIORITY_MAP.Medium).color;
}

export function SLAChip({ ticket }) {
  if (!ticket.sla_target_hours) return null;
  const isFinished = ticket.status === "Resolved" || ticket.status === "Closed";

  if (ticket.sla_breached) {
    return <span className="sla-chip sla-breach">SLA BREACHED</span>;
  }
  if (isFinished) {
    return <span className="sla-chip sla-ok">MET SLA</span>;
  }

  const created = new Date(ticket.created_at);
  const now = new Date();
  const elapsedHrs = (now - created) / 36e5;
  const remaining = ticket.sla_target_hours - elapsedHrs;
  const approaching = remaining <= ticket.sla_target_hours * 0.2;

  const label =
    remaining > 0
      ? remaining < 1
        ? `${Math.max(0, Math.round(remaining * 60))}m left`
        : `${remaining.toFixed(1)}h left`
      : "overdue";

  return (
    <span className={`sla-chip ${approaching ? "sla-warn" : "sla-ok"}`}>
      {label}
    </span>
  );
}
