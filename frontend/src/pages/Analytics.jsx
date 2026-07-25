import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from "recharts";
import { fetchAnalytics } from "../api/client";

const PRIORITY_COLORS = {
  Critical: "#D6453D", High: "#DB8A2B", Medium: "#2F5FD1", Low: "#3F9B57",
};
const STATUS_COLORS = {
  Open: "#5B6478", "In Progress": "#0E7C86", Resolved: "#3F9B57", Closed: "#8992A6",
};
const CATEGORY_COLOR = "#0E7C86";

export default function Analytics() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchAnalytics().then(setData).catch(() => setError("Could not load analytics."));
  }, []);

  if (error) return <div className="banner banner-error">{error}</div>;
  if (!data) return <div className="loading-screen" style={{ height: 300 }}><div className="spinner" /></div>;

  return (
    <div>
      <div className="page-header">
        <span className="page-eyebrow">Operations overview</span>
        <h1 className="page-title">Analytics</h1>
        <p className="page-subtitle">Ticket volume, SLA performance, and agent workload across the desk.</p>
      </div>

      <div className="stat-grid">
        <div className="card stat-card">
          <div className="stat-label">Total tickets</div>
          <div className="stat-value">{data.total_tickets}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">Avg. resolution time</div>
          <div className="stat-value">{data.avg_resolution_hours != null ? `${data.avg_resolution_hours}h` : "—"}</div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">SLA compliance</div>
          <div className="stat-value" style={{ color: data.sla_compliance_pct != null && data.sla_compliance_pct < 90 ? "var(--priority-high)" : undefined }}>
            {data.sla_compliance_pct != null ? `${data.sla_compliance_pct}%` : "—"}
          </div>
        </div>
        <div className="card stat-card">
          <div className="stat-label">Currently breached</div>
          <div className="stat-value" style={{ color: data.breached_count > 0 ? "var(--priority-critical)" : undefined }}>
            {data.breached_count}
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1.3fr 1fr", gap: 20, marginBottom: 20 }}>
        <div className="card card-padded">
          <div className="section-title">Tickets by category</div>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={data.by_category} layout="vertical" margin={{ left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E3E6EE" horizontal={false} />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
              <YAxis type="category" dataKey="category" width={110} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Bar dataKey="count" fill={CATEGORY_COLOR} radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-padded">
          <div className="section-title">Tickets by priority</div>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie
                data={data.by_priority}
                dataKey="count"
                nameKey="category"
                cx="50%"
                cy="50%"
                outerRadius={85}
                label={(entry) => `${entry.category} (${entry.count})`}
                labelLine={false}
              >
                {data.by_priority.map((entry) => (
                  <Cell key={entry.category} fill={PRIORITY_COLORS[entry.category] || "#999"} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1.3fr", gap: 20 }}>
        <div className="card card-padded">
          <div className="section-title">Tickets by status</div>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={data.by_status} dataKey="count" nameKey="category" cx="50%" cy="50%" outerRadius={75}>
                {data.by_status.map((entry) => (
                  <Cell key={entry.category} fill={STATUS_COLORS[entry.category] || "#999"} />
                ))}
              </Pie>
              <Legend />
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="card card-padded">
          <div className="section-title">Agent workload</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={data.agent_workload}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E3E6EE" />
              <XAxis dataKey="agent_name" tick={{ fontSize: 10 }} interval={0} angle={-25} textAnchor="end" height={70} />
              <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="open_tickets" name="Open" stackId="a" fill={STATUS_COLORS.Open} />
              <Bar dataKey="in_progress_tickets" name="In Progress" stackId="a" fill={STATUS_COLORS["In Progress"]} />
              <Bar dataKey="resolved_tickets" name="Resolved" stackId="a" fill={STATUS_COLORS.Resolved} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
