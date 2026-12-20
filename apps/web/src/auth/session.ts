import { create } from "zustand";

export interface AuthUser {
  public_id: string;
  username: string;
  email: string;
  phone_number: string | null;
  phone_verified: boolean;
  display_name: string;
  city: string;
  roles: string[];
  is_profile_complete: boolean;
}

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  accessExpiresAt: number | null;
  user: AuthUser | null;
  setTokens: (accessToken: string, refreshToken: string) => void;
  setSession: (accessToken: string, refreshToken: string, user: AuthUser) => void;
  setUser: (user: AuthUser) => void;
  clearSession: () => void;
}

function readExpiry(token: string): number | null {
  try {
    const payload = token.split(".")[1];
    if (!payload) return null;
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    const claims = JSON.parse(atob(normalized)) as { exp?: number };
    return typeof claims.exp === "number" ? claims.exp * 1000 : null;
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  refreshToken: null,
  accessExpiresAt: null,
  user: null,
  setTokens: (accessToken, refreshToken) => set({
    accessToken,
    refreshToken,
    accessExpiresAt: readExpiry(accessToken),
  }),
  setSession: (accessToken, refreshToken, user) => set({
    accessToken,
    refreshToken,
    accessExpiresAt: readExpiry(accessToken),
    user,
  }),
  setUser: (user) => set({ user }),
  clearSession: () => set({
    accessToken: null,
    refreshToken: null,
    accessExpiresAt: null,
    user: null,
  }),
}));
