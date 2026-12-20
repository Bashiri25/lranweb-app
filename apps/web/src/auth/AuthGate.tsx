import { useAuthStore } from "./session";
import { AuthPage } from "./AuthPage";
import App from "../App";

export function AuthGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  return accessToken ? <App/> : <AuthPage/>;
}
