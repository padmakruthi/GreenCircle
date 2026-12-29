import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [communities, setCommunities] = useState([]);
  const [activeCommunity, setActiveCommunity] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadCommunities = useCallback(async (preferredId = null) => {
    const list = await api.listCommunities();
    setCommunities(list);
    const savedId = preferredId || localStorage.getItem("gc_active_community_id");
    const chosen = list.find((c) => c.id === savedId) || list[0] || null;
    setActiveCommunity(chosen);
    if (chosen) {
      localStorage.setItem("gc_active_community_id", chosen.id);
    }
    return list;
  }, []);

  const bootstrap = useCallback(async () => {
    const token = localStorage.getItem("gc_token");
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      await loadCommunities();
    } catch {
      localStorage.removeItem("gc_token");
      setUser(null);
      setCommunities([]);
      setActiveCommunity(null);
    } finally {
      setLoading(false);
    }
  }, [loadCommunities]);

  useEffect(() => {
    bootstrap();
  }, [bootstrap]);

  const login = async (email, password) => {
    const res = await api.login({ email, password });
    localStorage.setItem("gc_token", res.access_token);
    setUser(res.user);
    const list = await loadCommunities();
    return { user: res.user, communities: list };
  };

  const register = async (name, email, password) => {
    const res = await api.register({ name, email, password });
    localStorage.setItem("gc_token", res.access_token);
    setUser(res.user);
    setCommunities([]);
    setActiveCommunity(null);
    return res.user;
  };

  const logout = () => {
    localStorage.removeItem("gc_token");
    localStorage.removeItem("gc_active_community_id");
    setUser(null);
    setCommunities([]);
    setActiveCommunity(null);
  };

  const selectCommunity = (comm) => {
    setActiveCommunity(comm);
    if (comm) {
      localStorage.setItem("gc_active_community_id", comm.id);
    }
  };

  const refreshCommunityState = useCallback(async (preferredId = null) => {
    return loadCommunities(preferredId || activeCommunity?.id);
  }, [loadCommunities, activeCommunity?.id]);

  return (
    <AuthContext.Provider
      value={{
        user,
        communities,
        activeCommunity,
        loading,
        login,
        register,
        logout,
        selectCommunity,
        refreshCommunityState,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
