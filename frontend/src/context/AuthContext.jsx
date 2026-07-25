import { createContext, useContext, useState, useEffect, useCallback } from "react";
import { loginRequest, registerRequest, fetchMe } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem("intellidesk_token");
    const cachedUser = localStorage.getItem("intellidesk_user");
    if (token && cachedUser) {
      setUser(JSON.parse(cachedUser));
      // Revalidate in background
      fetchMe()
        .then((u) => {
          setUser(u);
          localStorage.setItem("intellidesk_user", JSON.stringify(u));
        })
        .catch(() => {
          localStorage.removeItem("intellidesk_token");
          localStorage.removeItem("intellidesk_user");
          setUser(null);
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (email, password) => {
    const data = await loginRequest(email, password);
    localStorage.setItem("intellidesk_token", data.access_token);
    localStorage.setItem("intellidesk_user", JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (payload) => {
    const data = await registerRequest(payload);
    localStorage.setItem("intellidesk_token", data.access_token);
    localStorage.setItem("intellidesk_user", JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("intellidesk_token");
    localStorage.removeItem("intellidesk_user");
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
