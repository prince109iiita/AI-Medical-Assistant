"use client";

/**
 * AI-MedAssist — Authentication Context
 *
 * Manages user authentication state, JWT cookie-based auth,
 * and provides login/register/logout methods to all child components.
 */

import React, { createContext, useContext, useState, useEffect, useCallback } from "react";
import { api, ApiError } from "@/lib/api";
import { API_ENDPOINTS } from "@/lib/constants";

interface User {
  id: string;
  email: string;
  display_name: string;
  is_active: boolean;
  created_at: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
}

interface AuthContextValue extends AuthState {
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, displayName: string) => Promise<void>;
  logout: () => Promise<void>;
  clearError: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [state, setState] = useState<AuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
    error: null,
  });

  // Check for existing session on mount
  useEffect(() => {
    checkAuth();
  }, []);

  // Silent token refresh interval (every 13 minutes for 15-minute tokens)
  useEffect(() => {
    if (!state.isAuthenticated) return;

    const interval = setInterval(async () => {
      try {
        await api.post(API_ENDPOINTS.AUTH.REFRESH);
      } catch {
        // Refresh failed — session expired
        setState((prev) => ({
          ...prev,
          user: null,
          isAuthenticated: false,
        }));
      }
    }, 13 * 60 * 1000);

    return () => clearInterval(interval);
  }, [state.isAuthenticated]);

  const checkAuth = async () => {
    try {
      const data = await api.get<{ user: User }>(API_ENDPOINTS.AUTH.ME);
      setState({
        user: data.user,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });
    } catch {
      setState({
        user: null,
        isAuthenticated: false,
        isLoading: false,
        error: null,
      });
    }
  };

  const login = useCallback(async (email: string, password: string) => {
    setState((prev) => ({ ...prev, isLoading: true, error: null }));

    try {
      const data = await api.post<{ user: User; message: string }>(
        API_ENDPOINTS.AUTH.LOGIN,
        { email, password }
      );

      setState({
        user: data.user,
        isAuthenticated: true,
        isLoading: false,
        error: null,
      });
    } catch (err) {
      const apiError = err as ApiError;
      setState((prev) => ({
        ...prev,
        isLoading: false,
        error: apiError.error || "Login failed",
      }));
      throw err;
    }
  }, []);

  const register = useCallback(
    async (email: string, password: string, displayName: string) => {
      setState((prev) => ({ ...prev, isLoading: true, error: null }));

      try {
        const data = await api.post<{ user: User; message: string }>(
          API_ENDPOINTS.AUTH.REGISTER,
          { email, password, display_name: displayName }
        );

        setState({
          user: data.user,
          isAuthenticated: true,
          isLoading: false,
          error: null,
        });
      } catch (err) {
        const apiError = err as ApiError;
        setState((prev) => ({
          ...prev,
          isLoading: false,
          error: apiError.error || "Registration failed",
        }));
        throw err;
      }
    },
    []
  );

  const logout = useCallback(async () => {
    try {
      await api.post(API_ENDPOINTS.AUTH.LOGOUT);
    } catch {
      // Logout endpoint failed — clear local state anyway
    }

    setState({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
    });
  }, []);

  const clearError = useCallback(() => {
    setState((prev) => ({ ...prev, error: null }));
  }, []);

  return (
    <AuthContext.Provider
      value={{ ...state, login, register, logout, clearError }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}

export default AuthContext;
