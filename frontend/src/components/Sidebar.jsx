import { NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV_BY_ROLE = {
  employee: [
    { to: "/submit", label: "Submit a ticket", icon: "＋" },
    { to: "/my-tickets", label: "My tickets", icon: "☰" },
  ],
  agent: [
    { to: "/queue", label: "My queue", icon: "☰" },
  ],
  admin: [
    { to: "/all-tickets", label: "All tickets", icon: "☰" },
    { to: "/analytics", label: "Analytics", icon: "▤" },
  ],
};

function initials(name) {
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export default function Sidebar() {
  const { user, logout } = useAuth();
  if (!user) return null;
  const items = NAV_BY_ROLE[user.role] || [];

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="sidebar-brand-mark">ID</div>
        <div>
          <div className="sidebar-brand-text">IntelliDesk</div>
          <div className="sidebar-brand-sub">IT Service Desk</div>
        </div>
      </div>

      <nav>
        {items.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) => `nav-item${isActive ? " active" : ""}`}
          >
            <span aria-hidden="true">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="sidebar-footer">
        <div className="user-chip">
          <div className="user-avatar">{initials(user.name)}</div>
          <div>
            <div className="user-name">{user.name}</div>
            <div className="user-role">
              {user.role}
              {user.queue ? ` · ${user.queue}` : ""}
            </div>
          </div>
        </div>
        <button className="logout-btn" onClick={logout}>
          Sign out
        </button>
      </div>
    </aside>
  );
}
