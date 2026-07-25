import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const CATEGORIES = ["Password Reset", "VPN", "Hardware", "Software", "Access Request", "Network"];

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    role: "employee",
    queue: CATEGORIES[0],
    is_senior: false,
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const set = (key) => (e) => {
    const value = e.target.type === "checkbox" ? e.target.checked : e.target.value;
    setForm((f) => ({ ...f, [key]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const payload = { ...form };
      if (payload.role !== "agent") {
        delete payload.queue;
        delete payload.is_senior;
      }
      await register(payload);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Registration failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-shell">
      <div className="auth-card" style={{ width: 420 }}>
        <div className="auth-brand">
          <div className="sidebar-brand-mark">ID</div>
          <div style={{ fontFamily: "var(--font-display)", fontWeight: 600, fontSize: 16 }}>
            IntelliDesk
          </div>
        </div>
        <h1 className="auth-title">Create an account</h1>
        <p className="auth-subtitle">
          Demo self-service signup — in production, agent/admin accounts would be provisioned by IT.
        </p>

        {error && <div className="banner banner-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="name">Full name</label>
            <input id="name" value={form.name} onChange={set("name")} required autoFocus />
          </div>
          <div className="field">
            <label htmlFor="email">Work email</label>
            <input id="email" type="email" value={form.email} onChange={set("email")} required />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input id="password" type="password" value={form.password} onChange={set("password")} required minLength={6} />
          </div>
          <div className="field">
            <label htmlFor="role">Role</label>
            <select id="role" value={form.role} onChange={set("role")}>
              <option value="employee">Employee</option>
              <option value="agent">IT Agent</option>
              <option value="admin">Admin</option>
            </select>
          </div>

          {form.role === "agent" && (
            <>
              <div className="field">
                <label htmlFor="queue">Agent queue</label>
                <select id="queue" value={form.queue} onChange={set("queue")}>
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div className="field" style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <input
                  id="is_senior"
                  type="checkbox"
                  style={{ width: "auto" }}
                  checked={form.is_senior}
                  onChange={set("is_senior")}
                />
                <label htmlFor="is_senior" style={{ marginBottom: 0 }}>
                  Senior agent (receives escalated / SLA-breached tickets)
                </label>
              </div>
            </>
          )}

          <button className="btn btn-primary" type="submit" disabled={submitting} style={{ width: "100%", marginTop: 4 }}>
            {submitting ? "Creating account…" : "Create account"}
          </button>
        </form>

        <div className="auth-switch">
          Already have an account? <Link to="/login">Sign in</Link>
        </div>
      </div>
    </div>
  );
}
