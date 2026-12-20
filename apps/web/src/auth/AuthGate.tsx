import { useAuthStore } from "./session";
import { AuthPage, PhoneVerificationPage } from "./AuthPage";
import { PasswordResetPage } from "./PasswordResetPage";
import App from "../App";

export function AuthGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  const user = useAuthStore(state => state.user);
  const resetParams = new URLSearchParams(window.location.search);
  const hasResetLink = resetParams.has("uid") && resetParams.has("token");

  // A password-reset link must remain usable even if another account is signed in.
  if (hasResetLink) return <PasswordResetPage />;
  if (!accessToken) return <AuthPage />;
  if (user && !user.phone_verified) return <PhoneVerificationPage />;
  return <App />;
}
