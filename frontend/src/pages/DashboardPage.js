import { NavLink } from "react-router-dom";
import {
  ArrowLeft, ArrowUpLeft, Bell, BriefcaseBusiness, CheckCircle2, Compass,
  FolderKanban, Lightbulb, MessageCircle, Plus, ShieldCheck,
  Users, WalletCards, Zap,
} from "lucide-react";

const metrics = [
  { label: "ایده‌های دنبال‌شده", icon: Lightbulb },
  { label: "پروژه‌های فعال", icon: FolderKanban },
  { label: "ارتباطات", icon: Users },
  { label: "فرصت‌های ذخیره‌شده", icon: WalletCards },
];

const journeys = [
  { title: "ایده‌ای را بررسی کن", detail: "ایده‌های تازه را ببین و فرصت‌های همکاری را کشف کن.", href: "/ideas", label: "رفتن به ایده‌ها", icon: Lightbulb, tone: "violet" },
  { title: "پروژه‌ات را پیش ببر", detail: "فضای پروژه‌ها و کارهای در دسترس را مرور کن.", href: "/workspace", label: "فضای پروژه‌ها", icon: BriefcaseBusiness, tone: "blue" },
  { title: "با جامعه ارتباط بگیر", detail: "اعضا و گفت‌وگوهای مجاز حساب خودت را دنبال کن.", href: "/messages", label: "رفتن به گپ‌ها", icon: MessageCircle, tone: "mint" },
];

const shortcuts = [
  { label: "ثبت ایده", href: "/ideas", icon: Plus },
  { label: "کشف هم‌تیمی", href: "/team", icon: Users },
  { label: "بازار", href: "/market", icon: Compass },
  { label: "سرمایه‌گذاری", href: "/investment", icon: WalletCards },
];

export default function DashboardPage() {
  return (
    <div className="dashboard-page">
      <section className="dashboard-hero">
        <div className="dashboard-hero-copy">
          <span className="dashboard-kicker"><span className="dashboard-kicker-dot" /> فضای خلق ایده</span>
          <h1>ایده‌های بزرگ،<br /><em>از همین‌جا</em> شروع می‌شوند.</h1>
          <p>از ثبت ایده تا همکاری، بازار و سرمایه‌گذاری؛ مسیر تبدیل فکر به اجرا را در یک فضای یکپارچه دنبال کن.</p>
          <div className="dashboard-hero-actions">
            <NavLink to="/ideas" className="dashboard-primary-action">کشف ایده‌ها <ArrowLeft size={16} /></NavLink>
            <NavLink to="/workspace" className="dashboard-quiet-action">فضای کاری من <ArrowUpLeft size={16} /></NavLink>
          </div>
          <div className="dashboard-trust-line"><ShieldCheck size={15} /> دسترسی‌ها بر اساس مجوز حساب کنترل می‌شوند</div>
        </div>
        <div className="dashboard-visual" aria-hidden="true">
          <div className="dashboard-visual-orbit orbit-a" />
          <div className="dashboard-visual-orbit orbit-b" />
          <div className="dashboard-visual-core"><span className="dashboard-core-mark"><Lightbulb size={39} strokeWidth={1.35} /></span><span className="dashboard-core-caption">IDEA<br />TO IMPACT</span></div>
          <div className="dashboard-float-card float-card-top"><span><Zap size={15} /></span><b>خلق ارزش</b><small>از ایده تا اجرا</small></div>
          <div className="dashboard-float-card float-card-bottom"><span><Users size={15} /></span><b>همکاری مؤثر</b><small>با افراد هم‌مسیر</small></div>
          <i className="dashboard-spark spark-one" /><i className="dashboard-spark spark-two" /><i className="dashboard-spark spark-three" />
        </div>
        <div className="dashboard-hero-index"><span>01</span><span className="index-line" /><span>فضای رشد و نوآوری</span></div>
      </section>

      <section className="dashboard-metrics" aria-label="نمای کلی فعالیت حساب">
        {metrics.map(({ label, icon: Icon }, index) => (
          <article className="dashboard-metric" key={label}>
            <span className={"dashboard-metric-icon metric-tone-" + index}><Icon size={18} strokeWidth={1.8} /></span>
            <div><small>{label}</small><strong>—</strong></div>
            <span className="dashboard-metric-note">پس از اتصال حساب</span>
          </article>
        ))}
      </section>

      <div className="dashboard-section-heading">
        <div><span className="dashboard-overline">YOUR NEXT MOVE</span><h2>از کجا شروع می‌کنی؟</h2><p>مسیر مناسب خودت را انتخاب کن و قدم بعدی را بردار.</p></div>
        <NavLink to="/ideas" className="dashboard-section-link">همه بخش‌ها <ArrowLeft size={15} /></NavLink>
      </div>

      <section className="dashboard-journey-grid">
        {journeys.map(({ title, detail, href, label, icon: Icon, tone }, index) => (
          <article className={"dashboard-journey-card journey-" + tone} key={title}>
            <div className="journey-card-top"><span className="journey-icon"><Icon size={20} /></span><span className="journey-number">۰{index + 1}</span></div>
            <h3>{title}</h3><p>{detail}</p>
            <NavLink to={href}>{label}<ArrowLeft size={15} /></NavLink>
          </article>
        ))}
      </section>

      <section className="dashboard-lower-grid">
        <article className="dashboard-activity-panel">
          <div className="dashboard-panel-heading"><div><span className="dashboard-overline">RECENT ACTIVITY</span><h2>فعالیت‌های اخیر</h2></div><span className="dashboard-panel-icon"><Bell size={17} /></span></div>
          <div className="dashboard-empty-activity"><span className="empty-activity-icon"><CheckCircle2 size={22} /></span><b>هنوز فعالیتی برای نمایش وجود ندارد</b><p>وقتی فعالیت‌های حساب و پروژه‌هایت از سرویس دریافت شوند، تازه‌ترین تغییرات را اینجا می‌بینی.</p></div>
        </article>
        <aside className="dashboard-shortcuts-panel">
          <div className="dashboard-panel-heading"><div><span className="dashboard-overline">QUICK ACCESS</span><h2>دسترسی سریع</h2></div><span className="dashboard-panel-icon"><Compass size={17} /></span></div>
          <div className="dashboard-shortcut-list">{shortcuts.map(({ label, href, icon: Icon }) => <NavLink to={href} key={label}><span><Icon size={16} /></span><b>{label}</b><ArrowLeft size={14} /></NavLink>)}</div>
          <div className="dashboard-account-note"><ShieldCheck size={15} /><span>اطلاعات خصوصی فقط در محدوده دسترسی حساب نمایش داده می‌شود.</span></div>
        </aside>
      </section>
    </div>
  );
}
