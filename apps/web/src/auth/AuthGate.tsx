import { useAuthStore } from "./session";
import { AuthPage, PhoneVerificationPage } from "./AuthPage";
import App from "../App";

export function AuthGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  const user = useAuthStore(state => state.user);

  if (!accessToken) return <AuthPage />;
  if (user && !user.phone_verified) return <PhoneVerificationPage />;
  return <App />;
}
