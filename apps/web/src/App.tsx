import { useState } from "react";
import { useAuthStore } from "./auth/session";
import { logoutCurrentSession } from "./auth/api";
import { SecuritySessions } from "./security/SecuritySessions";
import { NotificationCenter } from "./notifications/NotificationCenter";
import { GroupsPage } from "./groups/GroupsPage";
import { MessagingPage } from "./messaging/MessagingPage";
import { ModuleWorkspace } from "./components/ModuleWorkspace";
import { Activity, BriefcaseBusiness, CalendarDays, ChevronDown, CircleHelp, Command, Compass, FolderKanban, LayoutDashboard, LogOut, Menu, MessageCircle, Moon, Search, Settings, ShieldCheck, Sparkles, Sun, TrendingUp, Users, Wallet, X } from "lucide-react";

type Section = "overview" | "ideas" | "messages" | "groups" | "projects" | "finance" | "calendar" | "team" | "security";
const groups: { title: string; items: { id: Section; label: string; icon: typeof LayoutDashboard }[] }[] = [
  { title: "فضای اصلی", items: [
    { id: "overview", label: "نمای کلی", icon: LayoutDashboard },
    { id: "ideas", label: "ایده‌ها و فرصت‌ها", icon: Sparkles },
    { id: "messages", label: "گفت‌وگوها", icon: MessageCircle },
    { id: "groups", label: "گروه‌ها و شبکه", icon: Users },
  ]},
  { title: "مدیریت و کسب‌وکار", items: [
    { id: "projects", label: "پروژه‌ها و وظایف", icon: FolderKanban },
    { id: "finance", label: "مالی و سرمایه‌گذاری", icon: Wallet },
    { id: "calendar", label: "تقویم و جلسات", icon: CalendarDays },
    { id: "team", label: "تیم و کارکنان", icon: BriefcaseBusiness },
  ]},
  { title: "مدیریت سیستم", items: [{ id: "security", label: "امنیت و دسترسی", icon: ShieldCheck }] },
];
const titles: Record<Section, string> = { overview: "نمای کلی", ideas: "ایده‌ها و فرصت‌ها", messages: "گفت‌وگوها", groups: "گروه‌ها و شبکه", projects: "پروژه‌ها و وظایف", finance: "مالی و سرمایه‌گذاری", calendar: "تقویم و جلسات", team: "تیم و کارکنان", security: "امنیت و دسترسی" };

export default function App() {
  const user = useAuthStore(state => state.user);
  const [active, setActive] = useState<Section>("overview");
  const [dark, setDark] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [query, setQuery] = useState("");
  const normalizedQuery = query.trim().toLocaleLowerCase("fa");
  const visibleGroups = normalizedQuery
    ? groups.map(group => ({ ...group, items: group.items.filter(item => item.label.toLocaleLowerCase("fa").includes(normalizedQuery)) })).filter(group => group.items.length > 0)
    : groups;
  return <div className={dark ? "app-shell theme-dark" : "app-shell"}>
    <aside className={sidebarOpen ? "sidebar sidebar-open" : "sidebar"}>
      <div className="brand"><div className="brand-mark"><Command size={21}/></div><div><strong>ایران‌وب</strong><span>فضای رشد و همکاری</span></div><button className="icon-button mobile-close" aria-label="بستن منو" onClick={()=>setSidebarOpen(false)}><X size={19}/></button></div>
      <button className="workspace-switch"><div className="workspace-avatar">ا</div><div className="workspace-copy"><strong>فضای کاری من</strong><span>فضای شخصی</span></div><ChevronDown size={16}/></button>
      <nav className="side-nav" aria-label="ناوبری اصلی">{visibleGroups.length ? visibleGroups.map(group=><div className="nav-group" key={group.title}><p className="nav-heading">{group.title}</p>{group.items.map(({id,label,icon:Icon})=><button key={id} className={active===id?"nav-link active":"nav-link"} onClick={()=>{setActive(id);setSidebarOpen(false);}}><Icon size={18} strokeWidth={1.8}/><span>{label}</span></button>)}</div>) : <p className="nav-empty">بخشی با این نام پیدا نشد.</p>}</nav>
      <div className="sidebar-bottom"><button className="nav-link"><CircleHelp size={18}/><span>راهنما و پشتیبانی</span></button><button className="nav-link"><Settings size={18}/><span>تنظیمات</span></button><div className="profile-mini"><div className="profile-avatar">م</div><div className="profile-copy"><strong>{user?.display_name || user?.username || "حساب کاربری"}</strong><span>{user?.phone_verified ? "شماره تأییدشده" : "عضو پلتفرم"}</span></div><button className="icon-button" aria-label="خروج" title="خروج از حساب" onClick={()=>void logoutCurrentSession()}><LogOut size={17}/></button></div></div>
    </aside>
    {sidebarOpen&&<button className="sidebar-scrim" aria-label="بستن منو" onClick={()=>setSidebarOpen(false)}/>}
    <main className="main-area">
      <header className="topbar app-topbar" aria-label="سربرگ برنامه"><button className="icon-button mobile-menu" aria-label="باز کردن منو" onClick={()=>setSidebarOpen(true)}><Menu size={21}/></button><div className="breadcrumbs"><span>فضای کاری</span><span className="crumb-separator">/</span><strong>{titles[active]}</strong></div><div className="topbar-actions"><label className="global-search"><Search size={17}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجوی بخش‌ها..."/><kbd>⌘ K</kbd></label><button className="icon-button" aria-label="تغییر پوسته" onClick={()=>setDark(!dark)}>{dark?<Sun size={19}/>:<Moon size={19}/>}</button><NotificationCenter/><div className="top-avatar">م</div></div></header>
      <div className="page-content">
        <section className="page-intro"><div className="page-intro__copy"><span className="page-intro__eyebrow"><span/> فضای کاری شما</span><h1>{active==="overview"?"از ایده تا اجرا، در یک فضای منظم":titles[active]}</h1><p>{active==="overview"?"ایده‌ها، همکاری‌ها و مسیر پیشرفت خود را از یک نقطه مدیریت کنید.":"ابزارهای موردنیاز این بخش در یک فضای یکپارچه و امن گردآوری شده‌اند."}</p></div><div className="page-intro__actions"><span className="page-intro__date">ایران‌وب <b>·</b> فضای همکاری</span><button className="primary-button" onClick={()=>setActive("ideas")}><Sparkles size={17}/> کشف فرصت‌ها</button></div></section>
        {active==="overview"?<>
          <section className="quick-grid" aria-label="خلاصه وضعیت">
            <Metric icon={<FolderKanban size={18}/>} label="پروژه‌های فعال" note="پس از اتصال حساب نمایش داده می‌شود" tone="blue"/>
            <Metric icon={<MessageCircle size={18}/>} label="گفت‌وگوهای جدید" note="اطلاعات زنده هنوز متصل نیست" tone="violet"/>
            <Metric icon={<Activity size={18}/>} label="وظایف در جریان" note="پس از اتصال حساب نمایش داده می‌شود" tone="amber"/>
            <Metric icon={<TrendingUp size={18}/>} label="وضعیت مالی" note="موجودی ساختگی نمایش داده نمی‌شود" tone="green"/>
          </section>
          <section className="content-grid">
            <article className="panel"><div className="panel-heading"><div><h2>شروع سریع</h2><p>برای ادامه کار یکی از بخش‌ها را انتخاب کنید.</p></div><Compass size={20}/></div><div className="action-list">
              <Action icon={<Sparkles size={19}/>} tone="violet" title="بررسی ایده‌ها" subtitle="ایده‌های تازه و فرصت‌های همکاری" onClick={()=>setActive("ideas")}/>
              <Action icon={<MessageCircle size={19}/>} tone="blue" title="رفتن به گفت‌وگوها" subtitle="ادامه ارتباط با اعضا و تیم‌ها" onClick={()=>setActive("messages")}/>
              <Action icon={<FolderKanban size={19}/>} tone="green" title="مدیریت پروژه‌ها" subtitle="پیگیری کارها و مسئولیت‌ها" onClick={()=>setActive("projects")}/>
            </div></article>
            <article className="panel"><div className="panel-heading"><div><h2>خلاصه فعالیت‌ها</h2><p>مرور وضعیت فضای کاری شما</p></div><Sparkles size={20}/></div><div className="empty-state"><div className="empty-illustration"><LayoutDashboard size={27}/></div><strong>هنوز داده‌ای برای نمایش نیست</strong><p>با اتصال حساب و شروع فعالیت‌ها، خلاصه شخصی شما اینجا نمایش داده می‌شود.</p></div></article>
          </section>
          <div className="privacy-note"><ShieldCheck size={18}/><span>اطلاعات خصوصی، گپ‌ها و منابع مالی فقط بر اساس سطح دسترسی شما نمایش داده خواهند شد.</span></div>
        </>:active==="security"?<SecuritySessions/>:active==="groups"?<GroupsPage/>:active==="messages"?<MessagingPage/>:<ModuleWorkspace section={active} title={titles[active]} onBack={()=>setActive("overview")}/>}
        <footer className="page-footer"><span>ایران‌وب · نسخه توسعه</span><span>طراحی‌شده برای وب و موبایل</span></footer>
      </div>
    </main>
  </div>;
}
function Metric({icon,label,note,tone}:{icon:React.ReactNode;label:string;note:string;tone:string}){return <article className="metric-card"><div className="metric-top"><span>{label}</span><span className={"metric-icon "+tone}>{icon}</span></div><strong>—</strong><small>{note}</small></article>}
function Action({icon,tone,title,subtitle,onClick}:{icon:React.ReactNode;tone:string;title:string;subtitle:string;onClick:()=>void}){return <button className="action-row" onClick={onClick}><span className={"action-icon "+tone}>{icon}</span><span className="action-copy"><strong>{title}</strong><small>{subtitle}</small></span><span className="action-arrow">←</span></button>}
