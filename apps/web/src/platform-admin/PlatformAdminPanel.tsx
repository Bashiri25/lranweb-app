import { useEffect, useState, type FormEvent } from "react";
import { api, logoutCurrentSession } from "../auth/api";
import {
  Activity, Building2, ChevronRight, CircleUserRound, Coins, LockKeyhole, Search, Users, ClipboardList, ScrollText,
  LayoutDashboard, LogOut, MessageCircle, RefreshCw, Send, ShieldCheck, Calculator, ArrowLeftRight, Info,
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

type AdminUser = {
  public_id: string;
  username: string;
  display_name: string;
  first_name: string;
  last_name: string;
  email: string;
  phone_number: string;
  phone_verified: boolean;
  city: string;
  roles: string[];
  profile_complete: boolean;
  is_active: boolean;
  joined_at: string;
};
type UserDirectoryResponse = { count: number; page: number; page_size: number; total_pages: number; users: AdminUser[] };
type Section = "overview" | "users" | "messages" | "profile" | "equity" | "requests" | "audit";

const roleLabels: Record<string, string> = {
  idea_owner: "ایده‌پرداز", specialist: "متخصص", investor: "سرمایه‌گذار",
  educator: "مدرس", seller: "فروشنده",
};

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
  ["notifications_total", "اعلان‌های ثبت‌شده"],
] as const;

function AdminAvatar({ profile, size = "normal" }: { profile: PlatformAdminProfile; size?: "normal" | "large" }) {
  return <span className={`platform-admin-avatar ${size === "large" ? "is-large" : ""}`}>
    {profile.avatar_url ? <img src={profile.avatar_url} alt={profile.display_name}/> : <span>{profile.display_name.slice(0, 1) || "م"}</span>}
  </span>;
}

export function PlatformAdminPanel({ admin, peer, previewMode = false }: { admin: PlatformAdminProfile; peer: PlatformAdminProfile | null; previewMode?: boolean }) {
  const [section, setSection] = useState<Section>("overview");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [messages, setMessages] = useState<AdminMessage[]>([]);
  const [chatPeer, setChatPeer] = useState<PlatformAdminProfile | null>(peer);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [directory, setDirectory] = useState<UserDirectoryResponse | null>(null);
  const [userQuery, setUserQuery] = useState("");
  const [userStatus, setUserStatus] = useState<"all" | "active" | "inactive">("all");
  const [userPage, setUserPage] = useState(1);
  const [usersBusy, setUsersBusy] = useState(false);

  async function loadOverview() {
    try {
      const result = await api.get<Overview>("accounts/platform-admin/overview/");
      setOverview(result);
    } catch {
      setNotice("دریافت خلاصه پنل با مشکل روبه‌رو شد.");
    }
  }

  async function loadUsers(query = userQuery, status = userStatus, page = userPage) {
    setUsersBusy(true);
    try {
      const params = `q=${encodeURIComponent(query.trim())}&status=${status}&page=${page}`;
      const result = await api.get<UserDirectoryResponse>(`accounts/platform-admin/users/?${params}`);
      setDirectory(result);
      setUserPage(result.page);
    } catch {
      setNotice("دریافت فهرست کاربران انجام نشد.");
    } finally {
      setUsersBusy(false);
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

  useEffect(() => { if (!previewMode) void loadOverview(); }, [previewMode]);
  useEffect(() => { if (!previewMode && section === "messages") void loadMessages(); }, [section, previewMode]);
  useEffect(() => { if (!previewMode && section === "users") void loadUsers(userQuery, userStatus, 1); }, [section, previewMode]);

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.trim() || busy || !chatPeer || previewMode) return;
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
    {previewMode && <div className="platform-admin-preview-banner"><ShieldCheck size={16}/> حالت پیش‌نمایش مدیران — اطلاعات زیر نمونه نمایشی است؛ هیچ API یا عملیات مدیریتی اجرا نمی‌شود.</div>}
    <aside className="platform-admin-sidebar">
      <div className="platform-admin-brand"><span><ShieldCheck size={20}/></span><div><strong>مرکز مدیریت</strong><small>دسترسی مؤسسان</small></div></div>
      <div className="platform-admin-identity"><AdminAvatar profile={admin} size="large"/><div><strong>{admin.display_name}</strong><small>{admin.seat_label}</small></div></div>
      <nav className="platform-admin-nav">
        <button className={section === "overview" ? "is-active" : ""} onClick={() => setSection("overview")}><LayoutDashboard size={18}/> نمای کلی</button>
        <button className={section === "users" ? "is-active" : ""} onClick={() => setSection("users")}><Users size={18}/> کاربران</button>
        <button className={section === "messages" ? "is-active" : ""} onClick={() => setSection("messages")}><MessageCircle size={18}/> گفتگوی مدیران</button>
        <button className={section === "profile" ? "is-active" : ""} onClick={() => setSection("profile")}><CircleUserRound size={18}/> مشخصات من</button>
        <button className={section === "equity" ? "is-active" : ""} onClick={() => setSection("equity")}><Coins size={18}/> سهام <span className="platform-admin-lock-label">پیش‌نمایش</span></button>
        <button className={section === "requests" ? "is-active" : ""} onClick={() => setSection("requests")}><ClipboardList size={18}/> درخواست‌های کارکنان <span className="platform-admin-lock-label">در انتظار API</span></button>
        <button className={section === "audit" ? "is-active" : ""} onClick={() => setSection("audit")}><ScrollText size={18}/> گزارش فعالیت‌ها</button>
      </nav>
      <div className="platform-admin-sidebar-bottom">
        <div><ShieldCheck size={16}/> پنل خارج از فضای عمومی</div>
        <button onClick={() => void logoutCurrentSession()}><LogOut size={17}/> خروج امن</button>
      </div>
    </aside>

    <section className="platform-admin-main">
      <header className="platform-admin-topbar">
        <div><span>ایران‌وب / مدیریت کل</span><strong>{section === "overview" ? "نمای کلی" : section === "users" ? "مدیریت کاربران" : section === "messages" ? "گفتگوی مدیران" : section === "equity" ? "مدیریت سهام" : section === "requests" ? "درخواست‌های کارکنان" : section === "audit" ? "گزارش فعالیت‌ها" : "مشخصات مدیر"}</strong></div>
        <div className="platform-admin-top-actions"><span className="platform-admin-secure"><ShieldCheck size={15}/> نشست احراز هویت‌شده</span><AdminAvatar profile={admin}/></div>
      </header>

      <div className="platform-admin-content">
        {notice && <div className="platform-admin-notice">{notice}<button onClick={() => setNotice("")}>×</button></div>}
        {section === "overview" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">داشبورد مؤسسان</span><h1>سلام، {admin.display_name}</h1><p>وضعیت کلی پلتفرم و دسترسی‌های مدیریتی شما.</p></div><button className="platform-admin-refresh" onClick={() => void loadOverview()} disabled={previewMode}><RefreshCw size={16}/> به‌روزرسانی</button></div>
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

        {section === "users" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">مدیریت حساب‌ها</span><h1>کاربران پلتفرم</h1><p>جست‌وجو و مشاهده حساب‌ها؛ این نسخه فقط‌خواندنی است و هیچ حسابی را تغییر نمی‌دهد.</p></div><button className="platform-admin-refresh" onClick={() => void loadUsers()} disabled={usersBusy || previewMode}><RefreshCw size={16}/> تازه‌سازی</button></div>
          <form className="platform-admin-user-filters" onSubmit={event => { event.preventDefault(); void loadUsers(userQuery, userStatus, 1); }}>
            <label><Search size={17}/><input value={userQuery} onChange={event => setUserQuery(event.target.value)} maxLength={100} placeholder="جست‌وجو با نام کاربری، نام، ایمیل یا تلفن"/></label>
            <select value={userStatus} onChange={event => { const next = event.target.value as "all" | "active" | "inactive"; setUserStatus(next); void loadUsers(userQuery, next, 1); }}>
              <option value="all">همه حساب‌ها</option><option value="active">حساب‌های فعال</option><option value="inactive">حساب‌های غیرفعال</option>
            </select>
            <button type="submit" disabled={usersBusy}><Search size={15}/> جست‌وجو</button>
          </form>
          <div className="platform-admin-directory-summary"><strong>{directory?.count ?? "—"}</strong><span>حساب پیدا شده</span><small>حساب‌های دو مدیر کل در این فهرست نمایش داده نمی‌شوند.</small></div>
          <div className="platform-admin-user-table-wrap">
            <table className="platform-admin-user-table">
              <thead><tr><th>کاربر</th><th>راه ارتباطی</th><th>نقش‌ها</th><th>شهر</th><th>وضعیت</th><th>تاریخ عضویت</th></tr></thead>
              <tbody>
                {previewMode && <tr><td colSpan={6} className="platform-admin-table-empty">در حالت پیش‌نمایش، اطلاعات واقعی کاربران بارگذاری نمی‌شود.</td></tr>}
                {usersBusy && <tr><td colSpan={6} className="platform-admin-table-empty">در حال دریافت اطلاعات...</td></tr>}
                {!usersBusy && directory?.users.length === 0 && <tr><td colSpan={6} className="platform-admin-table-empty">کاربری با این مشخصات پیدا نشد.</td></tr>}
                {!usersBusy && directory?.users.map(user => <tr key={user.public_id}>
                  <td><strong>{user.display_name}</strong><small>@{user.username}</small><small>{user.profile_complete ? "پروفایل تکمیل‌شده" : "پروفایل ناقص"}</small></td>
                  <td>{user.email || "—"}<small>{user.phone_number || "تلفن ثبت نشده"}{user.phone_verified ? " · تأییدشده" : ""}</small></td>
                  <td>{user.roles.length ? user.roles.map(role => roleLabels[role] ?? role).join("، ") : "بدون نقش"}</td>
                  <td>{user.city || "—"}</td>
                  <td><span className={user.is_active ? "platform-admin-user-status active" : "platform-admin-user-status inactive"}>{user.is_active ? "فعال" : "غیرفعال"}</span></td>
                  <td>{new Date(user.joined_at).toLocaleDateString("fa-IR")}</td>
                </tr>)}
              </tbody>
            </table>
          </div>
          <div className="platform-admin-directory-pagination"><span>صفحه {directory?.page ?? 1} از {directory?.total_pages ?? 1}</span><div><button disabled={usersBusy || !directory || directory.page <= 1} onClick={() => void loadUsers(userQuery, userStatus, userPage - 1)}>قبلی</button><button disabled={usersBusy || !directory || userPage >= directory.total_pages} onClick={() => void loadUsers(userQuery, userStatus, userPage + 1)}>بعدی</button></div></div>
        </section>}

        {section === "messages" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">ارتباط خصوصی مؤسسان</span><h1>گفتگوی مدیران</h1><p>این گفتگو فقط بین دو حساب مدیر کل در دسترس است.</p></div><button className="platform-admin-refresh" onClick={() => void loadMessages()} disabled={previewMode}><RefreshCw size={16}/> تازه‌سازی</button></div>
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
            <form className="platform-admin-chat-compose" onSubmit={sendMessage}><textarea rows={2} maxLength={5000} value={draft} onChange={event => setDraft(event.target.value)} placeholder={previewMode ? "ارسال پیام در حالت پیش‌نمایش غیرفعال است" : "پیام خود را برای مدیر دیگر بنویسید..."} disabled={!chatPeer || previewMode}/><button type="submit" disabled={!draft.trim() || busy || !chatPeer || previewMode}><Send size={17}/>{busy ? "در حال ارسال" : "ارسال پیام"}</button></form>
          </div>
        </section>}

        {section === "equity" && <EquityPreview admin={admin} peer={peer}/>}
        {section === "requests" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">مدیریت منابع انسانی</span><h1>درخواست‌های کارکنان</h1><p>درخواست‌های پرسنل باید به مدیران برسند و مسیر رسیدگی و پاسخ آن‌ها قابل پیگیری باشد.</p></div></div>
          <article className="platform-admin-card">
            <div className="platform-admin-card-title"><ClipboardList size={18}/><h2>صندوق درخواست‌ها</h2></div>
            <div className="platform-admin-chat-empty"><ClipboardList size={25}/><strong>اتصال سرویس درخواست کارکنان هنوز انجام نشده است</strong><span>این بخش فعلاً ساختار رابط را نشان می‌دهد. برای نمایش درخواست‌های واقعی، ابتدا باید API ثبت، ارجاع، پاسخ و تاریخچه درخواست‌ها در بک‌اند تکمیل شود.</span></div>
          </article>
        </section>}
        {section === "audit" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">شفافیت و پاسخ‌گویی</span><h1>گزارش فعالیت‌ها</h1><p>ردیابی عملیات مدیریتی، تصمیم‌ها و تغییرات حساس در پلتفرم.</p></div></div>
          <article className="platform-admin-card">
            <div className="platform-admin-card-title"><ScrollText size={18}/><h2>دفتر ثبت رویدادهای مدیریتی</h2></div>
            <div className="platform-admin-chat-empty"><ScrollText size={25}/><strong>گزارش یکپارچه هنوز به پنل متصل نشده است</strong><span>تا زمان اتصال سرویس ثبت رویدادها، هیچ فعالیت یا سابقه ساختگی نمایش داده نمی‌شود. عملیات حساس باید همراه با عامل، زمان، نتیجه و شناسه پیگیری ثبت شوند.</span></div>
          </article>
        </section>}

        {section === "profile" && <section>
          <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">حساب مدیریتی</span><h1>مشخصات من</h1><p>اطلاعاتی که در پنل و گفتگوی مدیران نمایش داده می‌شود.</p></div></div>
          <article className="platform-admin-card platform-admin-profile-card"><div className="platform-admin-profile-summary"><AdminAvatar profile={admin} size="large"/><div><h2>{admin.display_name}</h2><p>{admin.position}</p><span>@{admin.username} · {admin.seat_label}</span></div></div><div className="platform-admin-profile-details"><div><small>نام و نام خانوادگی</small><strong>{[admin.first_name, admin.last_name].filter(Boolean).join(" ") || "ثبت نشده"}</strong></div><div><small>ایمیل</small><strong>{admin.email || "ثبت نشده"}</strong></div><div><small>معرفی</small><strong>{admin.bio || "ثبت نشده"}</strong></div></div><p className="platform-admin-muted">برای تغییر مشخصات، از بخش تنظیمات حساب مدیریتی در مرحله بعد استفاده می‌کنیم.</p></article>
        </section>}
      </div>
    </section>
  </main>;
}


function EquityPreview({admin,peer}:{admin:PlatformAdminProfile;peer:PlatformAdminProfile|null}) {
  const [total,setTotal]=useState("10000");
  const [first,setFirst]=useState("");
  const [second,setSecond]=useState("");
  const totalValue=Math.max(0,Number(total)||0);
  const firstValue=Math.max(0,Number(first)||0);
  const secondValue=Math.max(0,Number(second)||0);
  const sum=firstValue+secondValue;
  const valid=totalValue>0 && first.trim()!=="" && second.trim()!=="" && sum===totalValue;
  const percent=(value:number)=>totalValue>0?((value/totalValue)*100).toLocaleString("fa-IR",{maximumFractionDigits:2})+"٪":"—";
  return <section className="platform-equity-preview">
    <div className="platform-admin-heading"><div><span className="platform-admin-eyebrow">دفتر مالکیت پلتفرم</span><h1>مدیریت سهام</h1><p>تقسیم اولیه، مشاهده سهم مدیران و گردش انتقال سهام در یک فضای قابل حسابرسی.</p></div><span className="platform-equity-preview__status"><Calculator size={15}/> پیش‌نمایش تعاملی</span></div>
    <div className="platform-equity-preview__notice"><Info size={17}/><span>این فرم در حال حاضر برای مشاهده تجربه کاربری و محاسبه تقسیم سهام است. ثبت نهایی پس از اتصال API دفتر سهام فعال خواهد شد.</span></div>
    <div className="platform-equity-preview__cards">
      <article><span>کل سهام تعریف‌شده</span><strong>{totalValue.toLocaleString("fa-IR")}</strong><small>واحد قابل تقسیم</small></article>
      <article><span>سهم تخصیص‌یافته</span><strong>{sum.toLocaleString("fa-IR")}</strong><small>{totalValue>0?percent(sum):"—"} از کل سهام</small></article>
      <article><span>سهام تخصیص‌نیافته</span><strong>{Math.max(0,totalValue-sum).toLocaleString("fa-IR")}</strong><small>{sum>totalValue?"تقسیم از سقف کل بیشتر است":"باقی‌مانده تقسیم"}</small></article>
    </div>
    <div className="platform-equity-preview__layout">
      <article className="platform-admin-card">
        <div className="platform-admin-card-title"><Calculator size={18}/><h2>تنظیم تقسیم اولیه</h2></div>
        <p>تعداد کل سهام را مشخص کنید و سهم هر یک از دو مدیر را وارد کنید. مجموع باید دقیقاً با کل برابر باشد.</p>
        <label className="platform-equity-field"><span>تعداد کل سهام</span><input type="number" min="1" step="1" value={total} onChange={event=>setTotal(event.target.value)} placeholder="مثلاً ۱۰۰۰۰"/></label>
        <div className="platform-equity-fields">
          <label className="platform-equity-field"><span>سهم مدیر اول</span><input type="number" min="0" step="1" value={first} onChange={event=>setFirst(event.target.value)} placeholder="تعداد واحد"/></label>
          <label className="platform-equity-field"><span>سهم مدیر دوم</span><input type="number" min="0" step="1" value={second} onChange={event=>setSecond(event.target.value)} placeholder="تعداد واحد"/></label>
        </div>
        <div className="platform-equity-preview__split">
          <div><span>مدیر اول</span><strong>{percent(firstValue)}</strong><small>{firstValue.toLocaleString("fa-IR")} واحد</small></div>
          <div><span>مدیر دوم</span><strong>{percent(secondValue)}</strong><small>{secondValue.toLocaleString("fa-IR")} واحد</small></div>
        </div>
        <div className={valid?"platform-equity-validation is-valid":"platform-equity-validation"}>{valid?"تقسیم واردشده از نظر مجموع سهام معتبر است.":sum>totalValue?"مجموع سهام واردشده از کل تعریف‌شده بیشتر است.":"برای معتبرشدن، سهم هر دو مدیر را وارد کنید و مجموع را با کل برابر نگه دارید."}</div>
        <button type="button" className="platform-equity-submit" disabled={!valid || !peer}><LockKeyhole size={15}/> ثبت نهایی پس از اتصال سرویس فعال می‌شود</button>
      </article>
      <aside className="platform-admin-card platform-equity-preview__admins">
        <div className="platform-admin-card-title"><Users size={18}/><h2>حساب‌های مدیران</h2></div>
        <div className="platform-equity-admin"><AdminAvatar profile={admin}/><div><strong>{admin.display_name}</strong><small>{admin.seat_label} · @{admin.username}</small></div><span>حساب شما</span></div>
        {peer?<div className="platform-equity-admin"><AdminAvatar profile={peer}/><div><strong>{peer.display_name}</strong><small>{peer.seat_label} · @{peer.username}</small></div><span>مدیر دیگر</span></div>:<div className="platform-equity-peer-empty"><Users size={20}/><strong>حساب مدیر دوم هنوز فعال نیست</strong><small>برای تقسیم اولیه، هر دو حساب مدیریتی باید آماده باشند.</small></div>}
        <div className="platform-equity-rule"><ShieldCheck size={17}/><p>انتقال سهام هر مدیر فقط پس از بررسی و تصمیم مدیر اصلی دیگر اجرا می‌شود. هیچ مدیری اجازه تأیید درخواست خودش را ندارد.</p></div>
      </aside>
    </div>
    <article className="platform-admin-card platform-equity-preview__history"><div className="platform-admin-card-title"><ArrowLeftRight size={18}/><h2>درخواست‌های انتقال و سوابق</h2></div><div className="platform-equity-history-empty"><ArrowLeftRight size={22}/><strong>هنوز درخواستی ثبت نشده است</strong><span>پس از فعال‌شدن دفتر سهام، درخواست‌ها و تصمیم‌های مدیران در این بخش قابل پیگیری خواهند بود.</span></div></article>
  </section>;
}
