import { useEffect, useState, type FormEvent } from "react";
import { api, logoutCurrentSession } from "../auth/api";
import { AuthPage } from "../auth/AuthPage";
import { useAuthStore } from "../auth/session";
import { PlatformAdminPanel, type PlatformAdminProfile } from "./PlatformAdminPanel";
import "./platform-admin.css";

interface Bootstrap {
  admin: PlatformAdminProfile;
  peer: PlatformAdminProfile | null;
  profile_required: boolean;
}

export function PlatformAdminGate() {
  const accessToken = useAuthStore(state => state.accessToken);
  const [bootstrap, setBootstrap] = useState<Bootstrap | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const result = await api.get<Bootstrap>("accounts/platform-admin/me/");
      setBootstrap(result);
    } catch {
      setBootstrap(null);
      setError("این حساب اجازه ورود به پنل مدیریت کل را ندارد.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (accessToken) void load();
    else setBootstrap(null);
  }, [accessToken]);

  if (!accessToken) return <AuthPage />;

  if (loading && !bootstrap) {
    return <main className="platform-admin-screen" dir="rtl"><div className="platform-admin-state">در حال بررسی دسترسی امن...</div></main>;
  }

  if (error || !bootstrap) {
    return <main className="platform-admin-screen" dir="rtl"><section className="platform-admin-state">
      <div className="platform-admin-lock">⌁</div>
      <h1>دسترسی امکان‌پذیر نیست</h1>
      <p>{error || "اطلاعات پنل دریافت نشد."}</p>
      <div className="platform-admin-state-actions">
        <button onClick={() => void load()}>تلاش دوباره</button>
        <button className="is-muted" onClick={() => void logoutCurrentSession()}>خروج از حساب</button>
      </div>
    </section></main>;
  }

  if (bootstrap.profile_required) {
    return <PlatformAdminProfileSetup
      admin={bootstrap.admin}
      onComplete={result => setBootstrap({ ...bootstrap, admin: result.admin, profile_required: false })}
    />;
  }

  return <PlatformAdminPanel admin={bootstrap.admin} peer={bootstrap.peer} />;
}

function PlatformAdminProfileSetup({
  admin,
  onComplete,
}: {
  admin: PlatformAdminProfile;
  onComplete: (result: { admin: PlatformAdminProfile }) => void;
}) {
  const [displayName, setDisplayName] = useState(admin.display_name === admin.username ? "" : admin.display_name);
  const [firstName, setFirstName] = useState(admin.first_name);
  const [lastName, setLastName] = useState(admin.last_name);
  const [position, setPosition] = useState(admin.position);
  const [email, setEmail] = useState(admin.email);
  const [bio, setBio] = useState(admin.bio);
  const [avatarUrl, setAvatarUrl] = useState(admin.avatar_url);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await api.patch<{ admin: PlatformAdminProfile; profile_required: boolean }>(
        "accounts/platform-admin/profile/",
        {
          display_name: displayName.trim(),
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          position: position.trim(),
          email: email.trim(),
          bio: bio.trim(),
          avatar_url: avatarUrl.trim(),
        },
      );
      onComplete(result);
    } catch {
      setError("ذخیره مشخصات انجام نشد. اطلاعات را بررسی و دوباره تلاش کنید.");
    } finally {
      setBusy(false);
    }
  }

  return <main className="platform-admin-screen" dir="rtl">
    <form className="platform-admin-profile-setup" onSubmit={submit}>
      <span className="platform-admin-eyebrow">راه‌اندازی اولیه حساب مدیریتی</span>
      <h1>به پنل مدیریت خوش آمدید</h1>
      <p>پیش از ورود، مشخصات نمایشی خود را تکمیل کنید. اطلاعات سهام‌داری در این مرحله دریافت نمی‌شود.</p>
      <div className="platform-admin-seat">{admin.seat_label} · @{admin.username}</div>
      {error && <div className="platform-admin-error">{error}</div>}
      <div className="platform-admin-form-grid">
        <label><span>نام نمایشی *</span><input required maxLength={120} value={displayName} onChange={event => setDisplayName(event.target.value)} placeholder="نامی که مدیر دیگر می‌بیند"/></label>
        <label><span>سمت یا عنوان کاری *</span><input required maxLength={120} value={position} onChange={event => setPosition(event.target.value)} placeholder="مثلاً مدیر مؤسس"/></label>
        <label><span>نام</span><input maxLength={150} value={firstName} onChange={event => setFirstName(event.target.value)}/></label>
        <label><span>نام خانوادگی</span><input maxLength={150} value={lastName} onChange={event => setLastName(event.target.value)}/></label>
        <label><span>ایمیل</span><input type="email" maxLength={254} value={email} onChange={event => setEmail(event.target.value)}/></label>
        <label><span>نشانی تصویر پروفایل (HTTPS)</span><input type="url" maxLength={500} value={avatarUrl} onChange={event => setAvatarUrl(event.target.value)} placeholder="https://..."/></label>
        <label className="is-wide"><span>معرفی کوتاه</span><textarea rows={3} maxLength={1000} value={bio} onChange={event => setBio(event.target.value)} placeholder="اطلاعاتی که در گفتگوی مدیران نمایش داده می‌شود"/></label>
      </div>
      <button className="platform-admin-primary" type="submit" disabled={busy}>{busy ? "در حال ذخیره..." : "ذخیره مشخصات و ورود به پنل"}</button>
    </form>
  </main>;
}


export function PlatformAdminPreview() {
  const admin: PlatformAdminProfile = {
    public_id: "preview-admin-one", seat: "first", seat_label: "مدیر اول",
    username: "founder.one", display_name: "مدیر نمونه اول", first_name: "مدیر", last_name: "اول",
    email: "founder-one@example.invalid", position: "مدیر مؤسس", bio: "حساب نمایشی برای بررسی رابط پنل.",
    avatar_url: "", profile_completed: true,
  };
  const peer: PlatformAdminProfile = {
    public_id: "preview-admin-two", seat: "second", seat_label: "مدیر دوم",
    username: "founder.two", display_name: "مدیر نمونه دوم", first_name: "مدیر", last_name: "دوم",
    email: "founder-two@example.invalid", position: "مدیر مؤسس", bio: "حساب نمایشی دوم برای بررسی رابط پنل.",
    avatar_url: "", profile_completed: true,
  };
  return <PlatformAdminPanel admin={admin} peer={peer} previewMode/>;
}
