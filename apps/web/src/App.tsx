import { useState, type ReactNode } from "react";
import { useAuthStore } from "./auth/session";
import { logoutCurrentSession } from "./auth/api";
import { SecuritySessions } from "./security/SecuritySessions";
import { NotificationCenter } from "./notifications/NotificationCenter";
import { GroupsPage } from "./groups/GroupsPage";
import { MessagingPage } from "./messaging/MessagingPage";
import { ModuleWorkspace } from "./components/ModuleWorkspace";
import {
  Activity, BriefcaseBusiness, CalendarDays, Command, Compass, FolderKanban, Lightbulb,
  LayoutDashboard, LogOut, Menu, MessageCircle, Moon, Search, Settings,
  ShieldCheck, Sun, TrendingUp, Users, Wallet, X, ArrowLeft, Store, FileText, FileSignature, UserSearch,
  CheckCircle2, CircleUserRound, Smartphone, MapPin, Mail,
} from "lucide-react";

type Section = "overview" | "ideas" | "messages" | "groups" | "projects" | "finance" | "calendar" | "team" | "security" | "settings" | "experts" | "marketplace" | "documents" | "agreements" | "network";
const groups: { title: string; items: { id: Section; label: string; icon: typeof LayoutDashboard }[] }[] = [
  { title: "فضای اصلی", items: [
    { id: "overview", label: "نمای کلی", icon: LayoutDashboard },
    { id: "ideas", label: "ایده‌ها و فرصت‌ها", icon: Lightbulb },
    { id: "messages", label: "گفت‌وگوها", icon: MessageCircle },
    { id: "groups", label: "گروه‌ها", icon: Users },
    { id: "network", label: "شبکه اجتماعی", icon: Activity },
    { id: "experts", label: "متخصصان و خدمات", icon: UserSearch },
    { id: "marketplace", label: "بازار و فروشگاه‌ها", icon: Store },
  ]},
  { title: "مدیریت و کسب‌وکار", items: [
    { id: "projects", label: "پروژه‌ها و وظایف", icon: FolderKanban },
    { id: "finance", label: "مالی و سرمایه‌گذاری", icon: Wallet },
    { id: "calendar", label: "تقویم و جلسات", icon: CalendarDays },
    { id: "team", label: "تیم و کارکنان", icon: BriefcaseBusiness },
    { id: "documents", label: "اسناد و فایل‌ها", icon: FileText },
    { id: "agreements", label: "توافق‌نامه‌ها", icon: FileSignature },
  ]},
  { title: "مدیریت سیستم", items: [{ id: "security", label: "امنیت و دسترسی", icon: ShieldCheck }] },
];
const titles: Record<Section, string> = {
  overview: "نمای کلی", ideas: "ایده‌ها و فرصت‌ها", messages: "گفت‌وگوها",
  groups: "گروه‌ها", projects: "پروژه‌ها و وظایف", finance: "مالی و سرمایه‌گذاری",
  calendar: "تقویم و جلسات", team: "تیم و کارکنان", security: "امنیت و دسترسی", settings: "تنظیمات حساب",
  experts: "متخصصان و خدمات", marketplace: "بازار و فروشگاه‌ها", documents: "اسناد و فایل‌ها", agreements: "توافق‌نامه‌ها", network: "شبکه اجتماعی",
};

export default function App() {
  const user = useAuthStore(state => state.user);
  const [active, setActive] = useState<Section>("overview");
  const [dark, setDark] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [query, setQuery] = useState("");
  const initials = (user?.display_name || user?.username || "م").trim().slice(0, 1);
  const uiPreview = import.meta.env.DEV && new URLSearchParams(window.location.search).get("ui-preview") === "1";
  const normalizedQuery = query.trim().toLocaleLowerCase("fa");
  const visibleGroups = normalizedQuery
    ? groups.map(group => ({ ...group, items: group.items.filter(item => item.label.toLocaleLowerCase("fa").includes(normalizedQuery)) })).filter(group => group.items.length > 0)
    : groups;
  const navigate = (section: Section) => { setActive(section); setSidebarOpen(false); };
  return <div className={dark ? "app-shell theme-dark" : "app-shell"}>
    <aside className={sidebarOpen ? "sidebar sidebar-open" : "sidebar"}>
      <div className="brand"><div className="brand-mark"><Command size={21}/></div><div><strong>ایران‌وب</strong><span>فضای رشد و همکاری</span></div><button className="icon-button mobile-close" aria-label="بستن منو" onClick={()=>setSidebarOpen(false)}><X size={19}/></button></div>
      <div className="workspace-switch"><div className="workspace-avatar">ا</div><div className="workspace-copy"><strong>فضای کاری من</strong><span>حساب شخصی</span></div></div>
      <nav className="side-nav" aria-label="ناوبری اصلی">{visibleGroups.length ? visibleGroups.map(group=><div className="nav-group" key={group.title}><p className="nav-heading">{group.title}</p>{group.items.map(({id,label,icon:Icon})=><button key={id} className={active===id?"nav-link active":"nav-link"} aria-current={active===id?"page":undefined} onClick={()=>navigate(id)}><Icon size={18} strokeWidth={1.8}/><span>{label}</span></button>)}</div>) : <p className="nav-empty">بخشی با این نام پیدا نشد.</p>}</nav>
      <div className="sidebar-bottom">
        <button className={active==="settings"?"nav-link active":"nav-link"} onClick={()=>navigate("settings")}><Settings size={18}/><span>تنظیمات حساب</span></button>
        <div className="profile-mini"><div className="profile-avatar">{initials}</div><div className="profile-copy"><strong>{user?.display_name || user?.username || "حساب کاربری"}</strong><span>{user?.phone_verified ? "شماره تأییدشده" : "شماره تأییدنشده"}</span></div><button className="icon-button" aria-label="خروج" title="خروج از حساب" onClick={()=>void logoutCurrentSession()}><LogOut size={17}/></button></div>
      </div>
    </aside>
    {sidebarOpen&&<button className="sidebar-scrim" aria-label="بستن منو" onClick={()=>setSidebarOpen(false)}/>}
    <main className="main-area">
      <header className="topbar app-topbar" aria-label="سربرگ برنامه">
        <button className="icon-button mobile-menu" aria-label="باز کردن منو" onClick={()=>setSidebarOpen(true)}><Menu size={21}/></button>
        <div className="breadcrumbs"><span>فضای کاری</span><span className="crumb-separator">/</span><strong>{titles[active]}</strong></div>
        <div className="topbar-actions"><label className="global-search"><Search size={17}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجوی بخش‌ها..."/><kbd>⌘ K</kbd></label><button className="icon-button" aria-label="تغییر پوسته" onClick={()=>setDark(!dark)}>{dark?<Sun size={19}/>:<Moon size={19}/>}</button><NotificationCenter previewMode={uiPreview}/><div className="top-avatar">{initials}</div></div>
      </header>
      <div className="page-content">
        {uiPreview && <div className="ui-preview-banner"><ShieldCheck size={16}/><span><strong>پیش‌نمایش طراحی</strong> — این حالت فقط در محیط توسعه فعال است؛ داده ساختگی نمایش داده نمی‌شود و هیچ عملیات تغییردهنده‌ای انجام نمی‌شود.</span></div>}
        <section className="page-intro"><div className="page-intro__copy"><span className="page-intro__eyebrow"><span/> فضای کاری شما</span><h1>{active==="overview"?"از ایده تا اجرا، در یک فضای منظم":titles[active]}</h1><p>{active==="overview"?"ایده‌ها، همکاری‌ها و مسیر پیشرفت خود را از یک نقطه مدیریت کنید.":"ابزارهای موردنیاز این بخش در یک فضای یکپارچه و امن گردآوری شده‌اند."}</p></div>{active==="overview"&&<div className="page-intro__actions"><span className="page-intro__date">ایران‌وب <b>·</b> فضای همکاری</span><button className="primary-button" onClick={()=>navigate("ideas")}><Lightbulb size={17}/> کشف فرصت‌ها</button></div>}</section>
        {active==="overview"?<>
          <section className="quick-grid" aria-label="خلاصه وضعیت">
            <Metric icon={<FolderKanban size={18}/>} label="پروژه‌های فعال" note="پس از اتصال سرویس نمایش داده می‌شود" tone="blue"/>
            <Metric icon={<MessageCircle size={18}/>} label="گفت‌وگوهای جدید" note="داده زنده هنوز متصل نیست" tone="violet"/>
            <Metric icon={<Activity size={18}/>} label="وظایف در جریان" note="پس از اتصال سرویس نمایش داده می‌شود" tone="amber"/>
            <Metric icon={<TrendingUp size={18}/>} label="وضعیت مالی" note="تا فعال‌شدن دفتر سهام قفل است" tone="green"/>
          </section>
          <section className="content-grid">
            <article className="panel"><div className="panel-heading"><div><h2>شروع سریع</h2><p>برای ادامه کار یکی از بخش‌ها را انتخاب کنید.</p></div><Compass size={20}/></div><div className="action-list">
              <Action icon={<Lightbulb size={19}/>} tone="violet" title="بررسی ایده‌ها" subtitle="ثبت و ارزیابی فرصت‌های تازه" onClick={()=>navigate("ideas")}/>
              <Action icon={<MessageCircle size={19}/>} tone="blue" title="رفتن به گفت‌وگوها" subtitle="فضای خصوصی ارتباط با اعضا" onClick={()=>navigate("messages")}/>
              <Action icon={<FolderKanban size={19}/>} tone="green" title="مدیریت پروژه‌ها" subtitle="پیگیری کارها و مسئولیت‌ها" onClick={()=>navigate("projects")}/>
              <Action icon={<BriefcaseBusiness size={19}/>} tone="amber" title="درخواست‌های کارکنان" subtitle="مرکز تیم و رسیدگی مدیران" onClick={()=>navigate("team")}/>
              <Action icon={<Users size={19}/>} tone="blue" title="گروه‌های تخصصی" subtitle="عضویت و مدیریت گروه‌ها" onClick={()=>navigate("groups")}/>
              <Action icon={<UserSearch size={19}/>} tone="green" title="متخصصان و خدمات" subtitle="کشف مهارت‌ها و خدمات حرفه‌ای" onClick={()=>navigate("experts")}/>
              <Action icon={<Store size={19}/>} tone="amber" title="بازار و فروشگاه‌ها" subtitle="محصولات، سفارش‌ها و فروشگاه‌ها" onClick={()=>navigate("marketplace")}/>
              <Action icon={<FileText size={19}/>} tone="violet" title="اسناد و فایل‌ها" subtitle="کتابخانه امن اسناد" onClick={()=>navigate("documents")}/>
              <Action icon={<FileSignature size={19}/>} tone="blue" title="توافق‌نامه‌ها" subtitle="قالب‌ها و پاسخ طرفین" onClick={()=>navigate("agreements")}/>
              <Action icon={<Activity size={19}/>} tone="green" title="شبکه اجتماعی" subtitle="فضای عمومی ارتباط اعضا" onClick={()=>navigate("network")}/>
            </div></article>
            <article className="panel"><div className="panel-heading"><div><h2>خلاصه فعالیت‌ها</h2><p>مرور رویدادهای مرتبط با حساب شما</p></div><Activity size={20}/></div><div className="empty-state"><div className="empty-illustration"><LayoutDashboard size={27}/></div><strong>هنوز فعالیتی برای نمایش نیست</strong><p>پس از شروع فعالیت در پلتفرم، رویدادهای مجاز و مرتبط در این قسمت نمایش داده می‌شوند.</p></div></article>
          </section>
          <div className="privacy-note"><ShieldCheck size={18}/><span>گفت‌وگوها، اسناد و اطلاعات مالی فقط بر اساس سطح دسترسی شما نمایش داده خواهند شد.</span></div>
        </>:active==="security"?<SecuritySessions previewMode={uiPreview}/>:active==="groups"?<GroupsPage previewMode={uiPreview}/>:active==="messages"?<MessagingPage/>:active==="settings"?<AccountSettings onSecurity={()=>navigate("security")}/>:<ModuleWorkspace section={active} title={titles[active]} onBack={()=>navigate("overview")}/>}
        <footer className="page-footer"><span>ایران‌وب · نسخه توسعه</span><span>طراحی‌شده برای وب و موبایل</span></footer>
      </div>
    </main>
  </div>;
}
function Metric({icon,label,note,tone}:{icon:ReactNode;label:string;note:string;tone:string}){return <article className="metric-card"><div className="metric-top"><span>{label}</span><span className={"metric-icon "+tone}>{icon}</span></div><strong>—</strong><small>{note}</small></article>}
function Action({icon,tone,title,subtitle,onClick}:{icon:ReactNode;tone:string;title:string;subtitle:string;onClick:()=>void}){return <button className="action-row" onClick={onClick}><span className={"action-icon "+tone}>{icon}</span><span className="action-copy"><strong>{title}</strong><small>{subtitle}</small></span><span className="action-arrow">←</span></button>}

function AccountSettings({onSecurity}:{onSecurity:()=>void}) {
  const user = useAuthStore(state=>state.user);
  const rows = [
    {icon:<CircleUserRound size={17}/>,label:"نام نمایشی",value:user?.display_name||"ثبت نشده"},
    {icon:<CircleUserRound size={17}/>,label:"نام کاربری",value:user?.username||"ثبت نشده"},
    {icon:<Mail size={17}/>,label:"ایمیل",value:user?.email||"ثبت نشده"},
    {icon:<Smartphone size={17}/>,label:"شماره موبایل",value:user?.phone_number||"ثبت نشده"},
    {icon:<MapPin size={17}/>,label:"شهر",value:user?.city||"ثبت نشده"},
  ];
  return <section className="account-settings" dir="rtl">
    <div className="account-settings__heading"><div><span className="module-eyebrow">حساب و امنیت</span><h2>تنظیمات حساب</h2><p>اطلاعات فعلی حساب و وضعیت امنیتی خود را بررسی کنید.</p></div><span className={user?.phone_verified?"account-settings__verified":"account-settings__unverified"}><CheckCircle2 size={15}/>{user?.phone_verified?"شماره تأیید شده":"شماره تأیید نشده"}</span></div>
    <div className="account-settings__grid"><article className="panel account-settings__profile"><div className="account-settings__avatar">{(user?.display_name||user?.username||"م").slice(0,1)}</div><div><strong>{user?.display_name||"کاربر ایران‌وب"}</strong><span>@{user?.username||"—"}</span></div><p>{user?.is_profile_complete?"پروفایل شما تکمیل شده است.":"برای تکمیل تجربه کاربری، اطلاعات پروفایل خود را تکمیل کنید."}</p></article>
    <article className="panel account-settings__details"><div className="panel-heading"><div><h2>اطلاعات حساب</h2><p>اطلاعات ثبت‌شده برای حساب فعلی</p></div><CircleUserRound size={19}/></div>{rows.map(row=><div className="account-settings__row" key={row.label}><span>{row.icon}{row.label}</span><strong>{row.value}</strong></div>)}</article>
    <article className="panel account-settings__security"><div className="panel-heading"><div><h2>امنیت و نشست‌ها</h2><p>دستگاه‌های واردشده به حساب را مدیریت کنید.</p></div><ShieldCheck size={19}/></div><button className="secondary-button" onClick={onSecurity}>مشاهده نشست‌های فعال <ArrowLeft size={15}/></button></article></div>
  </section>;
}
