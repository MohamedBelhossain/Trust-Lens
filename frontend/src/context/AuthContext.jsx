import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import api from "../services/api.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const clearSession = useCallback(() => {
    localStorage.removeItem("trustlens.token");
    setUser(null);
  }, []);

  useEffect(() => {
    const onUnauthorized = () => setUser(null);
    window.addEventListener("trustlens:unauthorized", onUnauthorized);
    const token = localStorage.getItem("trustlens.token");
    if (!token) {
      setLoading(false);
      return () => window.removeEventListener("trustlens:unauthorized", onUnauthorized);
    }
    api.get("/auth/me/")
      .then(({ data }) => setUser(data))
      .catch(clearSession)
      .finally(() => setLoading(false));
    return () => window.removeEventListener("trustlens:unauthorized", onUnauthorized);
  }, [clearSession]);

  const login = useCallback(async (credentials) => {
    const { data } = await api.post("/auth/login/", credentials);
    localStorage.setItem("trustlens.token", data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const register = useCallback(async (details) => {
    const { data } = await api.post("/auth/register/", details);
    localStorage.setItem("trustlens.token", data.token);
    setUser(data.user);
    return data.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/auth/logout/");
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const value = useMemo(() => ({ user, loading, login, register, logout }), [user, loading, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AuthProvider");
  return value;
}
