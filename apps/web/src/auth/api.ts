import { createApiClient } from "@lran/api-client";
import { useAuthStore, type AuthUser } from "./session";

const apiBaseUrl = new URL("/api/v1/", window.location.origin).toString();
let refreshInFlight: Promise<string | null> | null = null;

async function getValidAccessToken(): Promise<string | null> {
  const state = useAuthStore.getState();
  if (!state.accessToken) return null;
  if (!state.accessExpiresAt) {
    useAuthStore.getState().clearSession();
    return null;
  }
  if (state.accessExpiresAt > Date.now() + 45_000) return state.accessToken;
  if (!state.refreshToken) {
    useAuthStore.getState().clearSession();
    return null;
  }
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      const response = await fetch(new URL("auth/token/refresh/", apiBaseUrl), {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({ refresh: state.refreshToken }),
      });
      if (!response.ok) throw new Error("نشست منقضی شده است.");
      const tokens = await response.json() as { access: string; refresh?: string };
      const current = useAuthStore.getState();
      if (!current.user) throw new Error("اطلاعات حساب در دسترس نیست.");
      useAuthStore.getState().setSession(tokens.access, tokens.refresh ?? state.refreshToken!, current.user);
      return tokens.access;
    } catch {
      useAuthStore.getState().clearSession();
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();
  return refreshInFlight;
}

export const api = createApiClient({
  baseUrl: apiBaseUrl,
  getAccessToken: getValidAccessToken,
});

interface TokenPair { access: string; refresh: string; }
interface OtpLoginResponse extends TokenPair { user: AuthUser; }
interface MessageResponse { detail: string; }

export async function passwordLogin(username: string, password: string) {
  const tokens = await api.post<TokenPair>("auth/token/", { username, password });
  useAuthStore.getState().setTokens(tokens.access, tokens.refresh);
  try {
    const user = await api.get<AuthUser>("accounts/me/");
    useAuthStore.getState().setUser(user);
    return user;
  } catch (error) {
    useAuthStore.getState().clearSession();
    throw error;
  }
}

export async function requestLoginCode(phone_number: string) {
  return api.post<MessageResponse>("accounts/login/otp/request/", { phone_number });
}

export async function confirmLoginCode(phone_number: string, code: string) {
  const result = await api.post<OtpLoginResponse>("accounts/login/otp/confirm/", { phone_number, code });
  useAuthStore.getState().setSession(result.access, result.refresh, result.user);
  return result.user;
}

export async function registerAccount(input: {
  username: string;
  password: string;
  display_name: string;
  phone_number: string;
  email?: string;
}) {
  return api.post<AuthUser>("accounts/register/", input);
}

export async function requestPhoneVerification(phone_number: string) {
  return api.post<MessageResponse>("accounts/phone/send-code/", { phone_number });
}

export async function confirmPhoneVerification(code: string) {
  const result = await api.post<MessageResponse>("accounts/phone/verify/", { code });
  const user = await api.get<AuthUser>("accounts/me/");
  useAuthStore.getState().setUser(user);
  return result;
}

export async function logoutCurrentSession() {
  try {
    await getValidAccessToken();
    const refresh = useAuthStore.getState().refreshToken;
    if (refresh) await api.post<MessageResponse>("accounts/logout/", { refresh });
  } finally {
    useAuthStore.getState().clearSession();
  }
}

export async function logoutAllSessions() {
  await api.post<MessageResponse>("accounts/logout-all/", {});
  useAuthStore.getState().clearSession();
}

export async function requestPasswordReset(email: string) {
  return api.post<MessageResponse>("accounts/password/reset/", { email });
}

export async function confirmPasswordReset(uid: string, token: string, new_password: string) {
  return api.post<MessageResponse>("accounts/password/reset/confirm/", { uid, token, new_password });
}
