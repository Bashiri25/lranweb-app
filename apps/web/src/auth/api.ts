import { createApiClient } from "@lran/api-client";
import { useAuthStore, type AuthUser } from "./session";

const apiBaseUrl = new URL("/api/v1/", window.location.origin).toString();

export const api = createApiClient({
  baseUrl: apiBaseUrl,
  getAccessToken: async () => useAuthStore.getState().accessToken,
});

interface TokenPair { access: string; refresh: string; }
interface OtpLoginResponse extends TokenPair { user: AuthUser; }
interface MessageResponse { detail: string; }

export async function passwordLogin(username: string, password: string) {
  const tokens = await api.post<TokenPair>("auth/token/", { username, password });
  const user = await api.get<AuthUser>("accounts/me/");
  useAuthStore.getState().setSession(tokens.access, tokens.refresh, user);
  return user;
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
  const refresh = useAuthStore.getState().refreshToken;
  try {
    if (refresh) await api.post<MessageResponse>("accounts/logout/", { refresh });
  } finally {
    useAuthStore.getState().clearSession();
  }
}

export async function logoutAllSessions() {
  await api.post<MessageResponse>("accounts/logout-all/", {});
  useAuthStore.getState().clearSession();
}
