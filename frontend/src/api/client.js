import axios from "axios";

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

const client = axios.create({ baseURL: API_BASE_URL });

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("intellidesk_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response && err.response.status === 401) {
      localStorage.removeItem("intellidesk_token");
      localStorage.removeItem("intellidesk_user");
      if (!window.location.pathname.startsWith("/login")) {
        window.location.href = "/login";
      }
    }
    return Promise.reject(err);
  }
);

// ---- Auth ----
export const loginRequest = (email, password) =>
  client.post("/api/auth/login-json", { email, password }).then((r) => r.data);

export const registerRequest = (payload) =>
  client.post("/api/auth/register", payload).then((r) => r.data);

export const fetchMe = () => client.get("/api/auth/me").then((r) => r.data);

// ---- Tickets ----
export const createTicket = (formData) =>
  client
    .post("/api/tickets", formData, { headers: { "Content-Type": "multipart/form-data" } })
    .then((r) => r.data);

export const listTickets = (params = {}) =>
  client.get("/api/tickets", { params }).then((r) => r.data);

export const getTicket = (id) => client.get(`/api/tickets/${id}`).then((r) => r.data);

export const updateTicket = (id, payload) =>
  client.patch(`/api/tickets/${id}`, payload).then((r) => r.data);

// ---- Users ----
export const listUsers = (role) =>
  client.get("/api/users", { params: role ? { role } : {} }).then((r) => r.data);

// ---- Analytics ----
export const fetchAnalytics = () => client.get("/api/analytics").then((r) => r.data);

export default client;
