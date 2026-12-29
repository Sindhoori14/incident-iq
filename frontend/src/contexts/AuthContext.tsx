import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, clearTokens, getAccessToken, getRefreshToken, saveTokens } from "../lib/api";
import type { OrgRole, TokenResponse, User } from "../types";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  activeRole: OrgRole | null;
  activeOrgSlug: string | null;
  activeOrgName: string | null;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: {
    email: string;
    full_name: string;
    password: string;
    organization_name: string;
    job_title?: string;
  }) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const profile = await apiRequest<User>("/users/me");
      setUser(profile);
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await apiRequest<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    saveTokens(data.access_token, data.refresh_token);
    setUser(data.user);
  }, []);

  const register = useCallback(
    async (payload: {
      email: string;
      full_name: string;
      password: string;
      organization_name: string;
      job_title?: string;
    }) => {
      const data = await apiRequest<TokenResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      saveTokens(data.access_token, data.refresh_token);
      setUser(data.user);
    },
    []
  );

  const logout = useCallback(async () => {
    const refresh = getRefreshToken();
    if (refresh) {
      try {
        await apiRequest("/auth/logout", {
          method: "POST",
          body: JSON.stringify({ refresh_token: refresh }),
        });
      } catch {
        // ignore logout network errors
      }
    }
    clearTokens();
    setUser(null);
  }, []);

  const primaryOrg = user?.organizations[0] ?? null;

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        activeRole: primaryOrg?.role ?? null,
        activeOrgSlug: primaryOrg?.slug ?? null,
        activeOrgName: primaryOrg?.name ?? null,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
