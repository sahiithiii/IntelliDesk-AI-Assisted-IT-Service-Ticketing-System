import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { createTicket } from "../api/client";
import { PriorityBadge } from "../components/Badges";

export default function SubmitTicket() {
  const navigate = useNavigate();
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [file, setFile] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const formData = new FormData();
      formData.append("subject", subject);
      formData.append("description", description);
      if (file) formData.append("attachment", file);
      const ticket = await createTicket(formData);
      setResult(ticket);
    } catch (err) {
      setError(err.response?.data?.detail || "Could not submit ticket. Please try again.");
    } finally {
      setSubmitting(false);
    }
  };

  if (result) {
    return (
      <div>
        <div className="page-header">
          <span className="page-eyebrow">Ticket submitted</span>
          <h1 className="page-title">Thanks — we've got it</h1>
          <p className="page-subtitle">
            Ticket #{String(result.id).padStart(4, "0")} was created and routed automatically.
          </p>
        </div>

        <div className="card card-padded" style={{ maxWidth: 560 }}>
          <div className="section-title">AI triage result</div>
          <div className="kv-row">
            <span className="kv-label">Category</span>
            <span className="kv-value">{result.category}</span>
          </div>
          <div className="kv-row">
            <span className="kv-label">Priority</span>
            <span className="kv-value"><PriorityBadge priority={result.priority} /></span>
          </div>
          <div className="kv-row">
            <span className="kv-label">Model confidence</span>
            <span className="kv-value">{Math.round((result.classification_confidence || 0) * 100)}%</span>
          </div>
          <div className="kv-row">
            <span className="kv-label">SLA target</span>
            <span className="kv-value">{result.sla_target_hours}h resolution</span>
          </div>
          <div style={{ display: "flex", gap: 10, marginTop: 20 }}>
            <button className="btn btn-primary" onClick={() => navigate(`/tickets/${result.id}`)}>
              View ticket
            </button>
            <button
              className="btn btn-secondary"
              onClick={() => {
                setResult(null);
                setSubject("");
                setDescription("");
                setFile(null);
              }}
            >
              Submit another
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <span className="page-eyebrow">New request</span>
        <h1 className="page-title">Submit a ticket</h1>
        <p className="page-subtitle">
          Describe what's going on — our classifier will assign a category, priority, and the right
          agent queue automatically.
        </p>
      </div>

      <div className="card card-padded" style={{ maxWidth: 560 }}>
        {error && <div className="banner banner-error">{error}</div>}
        <form onSubmit={handleSubmit}>
          <div className="field">
            <label htmlFor="subject">Subject</label>
            <input
              id="subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. Can't connect to VPN from home"
              required
            />
          </div>
          <div className="field">
            <label htmlFor="description">Description</label>
            <textarea
              id="description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Include what you were doing, any error messages, and how urgent this is for you."
              required
            />
          </div>
          <div className="field">
            <label htmlFor="attachment">Attach a screenshot (optional)</label>
            <input id="attachment" type="file" accept="image/*" onChange={(e) => setFile(e.target.files[0])} />
            <div className="field-hint">PNG or JPG, useful for error messages or hardware issues.</div>
          </div>
          <button className="btn btn-primary" type="submit" disabled={submitting} style={{ width: "100%" }}>
            {submitting ? "Classifying & routing…" : "Submit ticket"}
          </button>
        </form>
      </div>
    </div>
  );
}
