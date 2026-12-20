import { useAuthStore } from "./session";
import { AuthPage, PhoneVerificationPage } from "./AuthPage";
import App from "../App";

export function AuthGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  const user = useAuthStore(state => state.user);\n  if (!accessToken) return <AuthPage/>;\n  if (user && !user.phone_verified) return <PhoneVerificationPage/>;\n  return <App/>;
}
