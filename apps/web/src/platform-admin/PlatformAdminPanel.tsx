import { useEffect, useState, type FormEvent } from "react";
import { api, logoutCurrentSession } from "../auth/api";
import {
  Activity, Building2, ChevronRight, CircleUserRound, Coins, LockKeyhole,
  LayoutDashboard, LogOut, MessageCircle, RefreshCw, Send, ShieldCheck,
} from "lucide-react";

export interface PlatformAdminProfile {
  public_id: string;
  seat: string;
  seat_label: string;
  username: string;
  display_name: string;
  first_name: string;
  last_name: string;
  email: string;
  position: string;
  bio: string;
  avatar_url: string;
  profile_completed: boolean;
}

interface Overview {
  total_users: number;
  active_users: number;
  unread_admin_messages: number;
  platform_stats: Record<string, number>;
}

interface AdminMessage {
  id: number;
  body: string;
  created_at: string;
  read_at: string | null;
  sender: PlatformAdminProfile;
  recipient: PlatformAdminProfile;
  is_mine: boolean;
}

interface MessagesResponse {
  peer: PlatformAdminProfile | null;
  messages: AdminMessage[];
}

type Section = "overview" | "messages" | "profile";

const platformStatLabels = [
  ["ideas_total", "کل ایده‌ها"],
  ["ideas_published", "ایده‌های منتشرشده"],
  ["teams_total", "تیم‌ها"],
  ["verified_experts", "متخصصان تأییدشده"],
  ["active_services", "خدمات فعال"],
  ["active_products", "محصولات فعال بازار"],
  ["orders_total", "سفارش‌ها"],
  ["workspaces_total", "فضاهای پروژه"],
  ["open_tasks", "وظایف باز"],
  ["conversations_total", "گفتگوها"],
  ["community_groups_total", "گروه‌های اجتماعی"],
  ["pending_investment_proposals", "پیشنهادهای سرمایه‌گذاری در انتظار"],
  ["pending_agreements", "توافق‌های در انتظار"],
  ["active_documents", "اسناد فعال"],
  ["ai_requests_total", "درخواست‌های هوش مصنوعی"],
  ["notifications_total", "اعلان‌های ثبت‌شده"],
] as const;

function AdminAvatar({ profile, size = "normal" }: { profile: PlatformAdminProfile; size?: "normal" | "large" }) {
  return <span className={`platform-admin-avatar ${size === "large" ? "is-large" : ""}`}>
    {profile.avatar_url ? <img src={profile.avatar_url} alt={profile.display_name}/> : <span>{profile.display_name.slice(0, 1) || "م"}</span>}
  </span>;
}

export function PlatformAdminPanel({ admin, peer }: { admin: PlatformAdminProfile; peer: PlatformAdminProfile | null }) {
  const [section, setSection] = useState<Section>("overview");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [messages, setMessages] = useState<AdminMessage[]>([]);
  const [chatPeer, setChatPeer] = useState<PlatformAdminProfile | null>(peer);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  async function loadOverview() {
    try {
      const result = await api.get<Overview>("accounts/platform-admin/overview/");
      setOverview(result);
    } catch {
      setNotice("دریافت خلاصه پنل با مشکل روبه‌رو شد.");
    }
  }

  async function loadMessages() {
    try {
      const result = await api.get<MessagesResponse>("accounts/platform-admin/messages/");
      setMessages(result.messages);
      setChatPeer(result.peer);
    } catch {
      setNotice("دریافت گفتگوی مدیران انجام نشد.");
    }
  }

  useEffect(() => { void loadOverview(); }, []);
  useEffect(() => { if (section === "messages") void loadMessages(); }, [section]);

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.trim() || busy || !chatPeer) return;
    setBusy(true);
    setNotice("");
    try {
      const sent = await api.post<AdminMessage>("accounts/platform-admin/messages/", { body: draft.trim() });
      setMessages(current => [...current, sent]);
      setDraft("");
    } catch {
      setNotice("ارسال پیام انجام نشد. دوباره تلاش کنید.");
    } finally {
      setBusy(false);
    }
  }

  return <main className="platform-admin-shell" dir="rtl">
    <aside className="platform-admin-sidebar">
      <div className="platform-admin-brand"><span><ShieldCheck size={20}/></span><div><strong>مرکز مدیریت</strong><small>دسترسی مؤسسان</small></div></div>
      <div className="platform-admin-identity"><AdminAvatar profile={admin} size="large"/><div><strong>{admin.display_name}</strong><small>{admin.seat_label}</small></div></div>
      <nav className="platform-admin-nav">
        <button className={section === "overview" ? "is-active" : ""} onClick={() => setSection("overview")}><LayoutDashboard size={18}/> نمای کلی</button>
        <button className={section === "messages" ? "is-active" : ""} onClick={() => setSection("messages")}><MessageCircle size={18}/> گفتگوی مدیران</button>
        <button className={section === "profile" ? "is-active" : ""} onClick={() => setSection("profile")}><CircleUserRound size={18}/> مشخصات من</button>
        <button type="button" className="is-locked" disabled title="تا زمان ثبت پیشنهاد اولیه و تأیید مدیر دیگر غیرفعال است"><Coins size={18}/> سهام <span className="platform-admin-lock-label"><LockKeyhole size={12}/> قفل</span></button>
      </nav>
      <div className="platform-admin-sidebar-bottom">
        <div><ShieldCheck size={16}/> پنل خارج از فضای عمومی</div>
        <button onClick={() => void logoutCurrentSession()}><LogOut size={17}/> خروج امن</button>
      </div>
    </aside>

    <section className="platform-admin-main">
      <header className="platform-admin-topbar">
        <div><span>ایران‌وب / مدیریت کل</span><strong>{section === "overview" ? "نمای کلی" : section === "messages" ? "گفتگوی مدیران" : "مشخصات مدیر"}</strong></div>
        <div className="platform-admin-top-actions"><span className="platform-admin-secure"><ShieldCheck size={15}/> نشست احراز هویت‌شده</span><AdminAvatar profile={admin}/></div>
      </header>

      <div className="platform-admin-content">
        {notice && <div className="platform-admin-notice">{notice}<button onClick={() => setNotice("")}>×</button></div>}
        {section === "overview" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">داشبورد مؤسسان</span><h1>سلام، {admin.display_name}</h1><p>وضعیت کلی پلتفرم و دسترسی‌های مدیریتی شما.</p></div><button className="platform-admin-refresh" onClick={() => void loadOverview()}><RefreshCw size={16}/> به‌روزرسانی</button></div>
          <div className="platform-admin-stats">
            <article><span className="platform-admin-stat-icon blue"><CircleUserRound size={19}/></span><small>کل حساب‌های کاربری</small><strong>{overview?.total_users ?? "—"}</strong><span>تعداد حساب‌های ثبت‌شده</span></article>
            <article><span className="platform-admin-stat-icon green"><Activity size={19}/></span><small>حساب‌های فعال</small><strong>{overview?.active_users ?? "—"}</strong><span>حساب‌های فعال در سامانه</span></article>
            <article><span className="platform-admin-stat-icon violet"><MessageCircle size={19}/></span><small>پیام‌های خوانده‌نشده مدیران</small><strong>{overview?.unread_admin_messages ?? "—"}</strong><span>ارتباط خصوصی مؤسسان</span></article>
          </div>
          <section className="platform-admin-modules">
            <div className="platform-admin-modules-heading"><h2>وضعیت بخش‌های پلتفرم</h2><span>آمار فقط‌خواندنی از ماژول‌های موجود</span></div>
            <div className="platform-admin-module-stats">
              {platformStatLabels.map(([key, label]) => <article key={key}><span>{label}</span><strong>{overview?.platform_stats?.[key] ?? "—"}</strong></article>)}
            </div>
          </section>
          <div className="platform-admin-overview-grid">
            <article className="platform-admin-card"><div className="platform-admin-card-title"><Building2 size={18}/><h2>وضعیت مدیریت</h2></div><div className="platform-admin-peer">
              <AdminAvatar profile={admin}/><div><strong>{admin.display_name}</strong><small>{admin.position} · {admin.seat_label}</small></div><span className="platform-admin-online">حساب فعال</span>
            </div>
            {chatPeer ? <div className="platform-admin-peer"><AdminAvatar profile={chatPeer}/><div><strong>{chatPeer.display_name}</strong><small>{chatPeer.position} · {chatPeer.seat_label}</small></div><span className="platform-admin-online">حساب فعال</span></div> : <p className="platform-admin-muted">حساب مدیر دوم هنوز فعال نشده است.</p>}
            <button className="platform-admin-link" onClick={() => setSection("messages")}>رفتن به گفتگوی مدیران <ChevronRight size={16}/></button>
            </article>
            <article className="platform-admin-card"><div className="platform-admin-card-title"><ShieldCheck size={18}/><h2>مرزبندی دسترسی‌ها</h2></div><p>این پنل فقط برای حساب‌های ثبت‌شده به‌عنوان مدیر کل قابل استفاده است. دسترسی هر درخواست در سمت سرور بررسی می‌شود.</p><div className="platform-admin-security-note">بخش سهام شرکت فعلاً قفل است. پس از ثبت پیشنهاد اولیه تقسیم سهام توسط یک مدیر و تأیید مدیر دیگر، با مجموع دقیق ۱۰۰٪ فعال می‌شود. هیچ سهمی در حال حاضر ثبت یا تخصیص داده نمی‌شود.</div></article>
          </div>
        </section>}

        {section === "messages" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">ارتباط خصوصی مؤسسان</span><h1>گفتگوی مدیران</h1><p>این گفتگو فقط بین دو حساب مدیر کل در دسترس است.</p></div><button className="platform-admin-refresh" onClick={() => void loadMessages()}><RefreshCw size={16}/> تازه‌سازی</button></div>
          <div className="platform-admin-chat">
            <div className="platform-admin-chat-header">
              {chatPeer ? <><AdminAvatar profile={chatPeer} size="large"/><div><strong>{chatPeer.display_name}</strong><small>{chatPeer.position} · {chatPeer.seat_label}</small><span>@{chatPeer.username}</span></div></> : <p>مدیر دیگر هنوز فعال نشده است.</p>}
            </div>
            <div className="platform-admin-chat-messages">
              {messages.length === 0 ? <div className="platform-admin-chat-empty"><MessageCircle size={25}/><strong>هنوز پیامی وجود ندارد</strong><span>می‌توانید اولین پیام را ارسال کنید.</span></div> : messages.map(message => <article key={message.id} className={message.is_mine ? "platform-admin-message is-mine" : "platform-admin-message"}>
                <AdminAvatar profile={message.sender}/>
                <div className="platform-admin-message-body"><div className="platform-admin-message-meta"><strong>{message.sender.display_name}</strong><span>{message.sender.position}</span></div><p>{message.body}</p><time>{new Date(message.created_at).toLocaleString("fa-IR")}</time></div>
              </article>)}
            </div>
            <form className="platform-admin-chat-compose" onSubmit={sendMessage}><textarea rows={2} maxLength={5000} value={draft} onChange={event => setDraft(event.target.value)} placeholder="پیام خود را برای مدیر دیگر بنویسید..." disabled={!chatPeer}/><button type="submit" disabled={!draft.trim() || busy || !chatPeer}><Send size={17}/>{busy ? "در حال ارسال" : "ارسال پیام"}</button></form>
          </div>
        </section>}

        {section === "profile" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">حساب مدیریتی</span><h1>مشخصات من</h1><p>اطلاعاتی که در پنل و گفتگوی مدیران نمایش داده می‌شود.</p></div></div>
          <article className="platform-admin-card platform-admin-profile-card"><div className="platform-admin-profile-summary"><AdminAvatar profile={admin} size="large"/><div><h2>{admin.display_name}</h2><p>{admin.position}</p><span>@{admin.username} · {admin.seat_label}</span></div></div><div className="platform-admin-profile-details"><div><small>نام و نام خانوادگی</small><strong>{[admin.first_name, admin.last_name].filter(Boolean).join(" ") || "ثبت نشده"}</strong></div><div><small>ایمیل</small><strong>{admin.email || "ثبت نشده"}</strong></div><div><small>معرفی</small><strong>{admin.bio || "ثبت نشده"}</strong></div></div><p className="platform-admin-muted">برای تغییر مشخصات، از بخش تنظیمات حساب مدیریتی در مرحله بعد استفاده می‌کنیم.</p></article>
        </section>}
      </div>
    </section>
  </main>;
}
