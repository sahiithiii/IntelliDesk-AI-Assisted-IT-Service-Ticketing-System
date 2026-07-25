import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import AppLayout from "./components/AppLayout";

import Login from "./pages/Login";
import Register from "./pages/Register";
import SubmitTicket from "./pages/SubmitTicket";
import MyTickets from "./pages/MyTickets";
import AgentQueue from "./pages/AgentQueue";
import AllTickets from "./pages/AllTickets";
import Analytics from "./pages/Analytics";
import TicketDetail from "./pages/TicketDetail";

function HomeRedirect() {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (user.role === "employee") return <Navigate to="/submit" replace />;
  if (user.role === "agent") return <Navigate to="/queue" replace />;
  return <Navigate to="/all-tickets" replace />;
}

function Wrapped({ children, roles }) {
  return (
    <ProtectedRoute roles={roles}>
      <AppLayout>{children}</AppLayout>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />

          <Route path="/" element={<Wrapped><HomeRedirect /></Wrapped>} />

          <Route path="/submit" element={<Wrapped roles={["employee"]}><SubmitTicket /></Wrapped>} />
          <Route path="/my-tickets" element={<Wrapped roles={["employee"]}><MyTickets /></Wrapped>} />

          <Route path="/queue" element={<Wrapped roles={["agent"]}><AgentQueue /></Wrapped>} />

          <Route path="/all-tickets" element={<Wrapped roles={["admin"]}><AllTickets /></Wrapped>} />
          <Route path="/analytics" element={<Wrapped roles={["admin", "agent"]}><Analytics /></Wrapped>} />

          <Route path="/tickets/:id" element={<Wrapped><TicketDetail /></Wrapped>} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
