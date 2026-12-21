import { useEffect, useState } from "react";
import { api } from "./api";
import { useAuthStore } from "./session";
import { AuthPage, PhoneVerificationPage } from "./AuthPage";
import { PasswordResetPage } from "./PasswordResetPage";
import App from "../App";
import { PlatformAdminGate, PlatformAdminPreview } from "../platform-admin/PlatformAdminGate";

export function AuthGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  const user = useAuthStore(state => state.user);
  const configuredAdminPath = import.meta.env.VITE_PLATFORM_ADMIN_PATH?.replace(/^\/+|\/+$/g, "");
  const isPrivateAdminPath = Boolean(configuredAdminPath) && window.location.pathname === `/${configuredAdminPath}`;
  const resetParams = new URLSearchParams(window.location.search);
  const hasResetLink = resetParams.has("uid") && resetParams.has("token");
  const uiPreview = import.meta.env.DEV && resetParams.get("ui-preview") === "1";
  const adminPreview = import.meta.env.DEV && resetParams.get("ui-preview") === "admin";

  // A password-reset link must remain usable even if another account is signed in.
  if (hasResetLink) return <PasswordResetPage />;
  if (adminPreview) return <PlatformAdminPreview />;
  if (uiPreview) return <App />;
  if (isPrivateAdminPath) return <PlatformAdminGate />;
  if (!accessToken) return <AuthPage />;
  return <PublicAppGate adminPath={configuredAdminPath} phoneVerified={user?.phone_verified ?? true} />;
}


function PublicAppGate({ adminPath, phoneVerified }: { adminPath?: string; phoneVerified: boolean }) {
  const accessToken = useAuthStore(state => state.accessToken);
  const [checked, setChecked] = useState(!adminPath);
  useEffect(() => {
    if (!adminPath || !accessToken) return;
    let active = true;
    api.get("accounts/platform-admin/me/").then(() => {
      if (active) window.location.replace(`/${adminPath}`);
    }).catch(() => {
      // Ordinary accounts receive the normal public application.
    }).finally(() => { if (active) setChecked(true); });
    return () => { active = false; };
  }, [adminPath, accessToken]);
  if (!phoneVerified && !checked) return <main className="auth-page" dir="rtl"><p>در حال بررسی حساب...</p></main>;
  if (!phoneVerified) return <PhoneVerificationPage />;
  return <App />;
}
