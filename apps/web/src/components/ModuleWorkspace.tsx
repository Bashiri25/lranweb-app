import { ArrowLeft, CalendarClock, CalendarDays, CheckCircle2, CircleDashed, Clock3, FileText, FolderKanban, HandCoins, Lightbulb, LockKeyhole, ShieldCheck, Sparkles, Users, Wallet, BriefcaseBusiness, ListTodo, UserRoundPlus } from "lucide-react";
import type { ReactNode } from "react";
import "./module-workspace.css";

type ModuleSection = "ideas" | "projects" | "finance" | "calendar" | "team";
type ModuleConfig = {
  icon: typeof Lightbulb;
  eyebrow: string;
  description: string;
  status: string;
  statusDetail: string;
  emptyTitle: string;
  emptyDescription: string;
  features: { icon: typeof Lightbulb; title: string; description: string }[];
  stages: string[];
};
const moduleDetails: Record<ModuleSection, ModuleConfig> = {
  ideas: {
    icon: Lightbulb, eyebrow: "فضای نوآوری",
    description: "ایده‌ها را از مرحله یادداشت اولیه تا ارزیابی، همکاری و تبدیل‌شدن به فرصت اجرایی در یک مسیر منظم مدیریت کنید.",
    status: "زیرساخت در حال آماده‌سازی", statusDetail: "ثبت و بررسی ایده‌ها پس از اتصال سرویس مربوط فعال می‌شود.",
    emptyTitle: "هنوز ایده‌ای ثبت نشده است", emptyDescription: "پس از فعال‌شدن سرویس، ایده‌های شما در این فضا دسته‌بندی و قابل پیگیری خواهند بود.",
    features: [
      { icon: FileText, title: "ثبت و مستندسازی", description: "شرح مسئله، راه‌حل و جزئیات هر ایده در یک پرونده مشخص." },
      { icon: CheckCircle2, title: "ارزیابی و اولویت‌بندی", description: "بررسی ایده‌ها با معیارهای روشن و قابل پیگیری." },
      { icon: Users, title: "همکاری اعضا", description: "گفت‌وگو و مشارکت اعضای مجاز روی ایده‌ها." },
    ],
    stages: ["پیشنویس", "در حال بررسی", "تأییدشده", "در حال اجرا"],
  },
  projects: {
    icon: FolderKanban, eyebrow: "مدیریت اجرا",
    description: "پروژه‌ها، مسئولیت‌ها و زمان‌بندی را در یک نمای واحد دنبال کنید؛ از تعریف محدوده کار تا تحویل و ارزیابی.",
    status: "فضای پروژه آماده اتصال", statusDetail: "تا زمان اتصال سرویس، پروژه یا وظیفه آزمایشی ساخته نمی‌شود.",
    emptyTitle: "پروژه‌ای برای نمایش وجود ندارد", emptyDescription: "پس از فعال‌شدن مدیریت پروژه، فهرست پروژه‌ها و وظایف واقعی اینجا نمایش داده می‌شود.",
    features: [
      { icon: ListTodo, title: "وظایف و چک‌لیست‌ها", description: "تقسیم کار به مراحل روشن و قابل پیگیری." },
      { icon: UserRoundPlus, title: "مسئولیت‌ها", description: "تخصیص مسئول و تعیین سطح دسترسی اعضا." },
      { icon: CalendarClock, title: "زمان‌بندی", description: "مهلت‌ها، وابستگی‌ها و نقاط تحویل پروژه." },
    ],
    stages: ["برنامه‌ریزی", "در حال اجرا", "در انتظار بررسی", "تکمیل‌شده"],
  },
  finance: {
    icon: Wallet, eyebrow: "شفافیت مالی",
    description: "بخش مالی برای ثبت سرمایه‌گذاری، ساختار سهام، درخواست‌ها و گزارش‌های قابل حسابرسی طراحی می‌شود.",
    status: "قفل تا تکمیل تنظیمات سهام", statusDetail: "ابتدا باید مدیران، درصد سهام و ساختار اولیه سهام برای نخستین بار در پنل مدیریت تکمیل و تأیید شود.",
    emptyTitle: "اطلاعات مالی هنوز فعال نشده است", emptyDescription: "برای جلوگیری از نمایش ارقام نادرست، تا تکمیل تنظیمات اولیه هیچ موجودی، درصد سهام یا گزارش مالی نمایش داده نمی‌شود.",
    features: [
      { icon: HandCoins, title: "سرمایه‌گذاری", description: "ثبت مشارکت‌ها و پیگیری وضعیت سرمایه‌گذاری." },
      { icon: Users, title: "مالکیت و سهام", description: "نمایش سهم مالکان و گردش انتقال با تأییدهای لازم." },
      { icon: FileText, title: "گزارش و اسناد", description: "گزارش‌های مستند با سطح دسترسی و سابقه تغییرات." },
    ],
    stages: ["تنظیم اولیه سهام", "ثبت سرمایه", "درخواست‌ها", "گزارش‌ها"],
  },
  calendar: {
    icon: CalendarDays, eyebrow: "هماهنگی و زمان‌بندی",
    description: "جلسه‌ها، موعدهای پروژه و برنامه‌های تیم را در یک تقویم مشترک و قابل مدیریت سازمان‌دهی کنید.",
    status: "اتصال تقویم در دست توسعه", statusDetail: "هیچ جلسه یا یادآوری ساختگی در تقویم قرار داده نشده است.",
    emptyTitle: "برنامه‌ای ثبت نشده است", emptyDescription: "پس از اتصال سرویس تقویم، جلسه‌ها و موعدهای واقعی شما در این نما قرار می‌گیرند.",
    features: [
      { icon: CalendarClock, title: "جلسه‌ها", description: "تنظیم زمان، شرکت‌کنندگان و دستور جلسه." },
      { icon: Clock3, title: "موعدهای مهم", description: "مشاهده مهلت وظایف و نقاط تحویل پروژه." },
      { icon: Users, title: "هماهنگی اعضا", description: "بررسی زمان‌های در دسترس و دعوت اعضای مجاز." },
    ],
    stages: ["امروز", "این هفته", "جلسات آینده", "موعدهای گذشته"],
  },
  team: {
    icon: BriefcaseBusiness, eyebrow: "همکاری سازمانی",
    description: "اعضای تیم، نقش‌ها، درخواست‌های کارکنان و مسئولیت‌ها را با کنترل دسترسی دقیق مدیریت کنید.",
    status: "مرکز تیم در حال تکمیل", statusDetail: "اطلاعات اعضا و درخواست‌ها فقط از سرویس واقعی و متناسب با سطح دسترسی دریافت می‌شود.",
    emptyTitle: "اطلاعات تیم در دسترس نیست", emptyDescription: "پس از اتصال سرویس اعضا، فهرست افراد، نقش‌ها و درخواست‌های کارکنان نمایش داده خواهد شد.",
    features: [
      { icon: Users, title: "اعضا و نقش‌ها", description: "مدیریت عضویت‌ها و مسئولیت‌های هر فرد." },
      { icon: FileText, title: "درخواست‌های کارکنان", description: "ثبت، ارجاع و پیگیری درخواست‌ها برای مدیران." },
      { icon: ShieldCheck, title: "دسترسی‌ها", description: "اعطای حداقل دسترسی لازم و ثبت تغییرات." },
    ],
    stages: ["اعضا", "درخواست‌ها", "نقش‌ها", "سوابق"],
  },
};
function FeatureCard({ icon: Icon, title, description }: { icon: typeof Lightbulb; title: string; description: string }) {
  return <article className="module-feature"><span className="module-feature__icon"><Icon size={18}/></span><div><strong>{title}</strong><p>{description}</p></div></article>;
}
function Stage({ children, index }: { children: ReactNode; index: number }) {
  return <li className="module-stage"><span>{String(index + 1).padStart(2, "0")}</span><strong>{children}</strong></li>;
}
export function ModuleWorkspace({ section, title, onBack }: { section: ModuleSection; title: string; onBack: () => void }) {
  const details = moduleDetails[section];
  const Icon = details.icon;
  const locked = section === "finance";
  return <section className={"module-workspace module-workspace--" + section} dir="rtl" aria-labelledby="module-workspace-title">
    <header className="module-heading">
      <div className="module-heading__identity"><span className="module-heading__icon"><Icon size={22}/></span><div><span className="module-eyebrow">{details.eyebrow}</span><h2 id="module-workspace-title">{title}</h2></div></div>
      <span className={locked ? "module-status module-status--locked" : "module-status"}>{locked ? <LockKeyhole size={14}/> : <CircleDashed size={14}/>} {details.status}</span>
    </header>
    <section className="module-hero">
      <div className="module-hero__copy"><span className="module-hero__overline">فضای کاری ایران‌وب</span><h3>{details.description}</h3><p>{details.statusDetail}</p></div>
      <div className="module-hero__visual" aria-hidden="true"><div className="module-hero__visual-inner"><Icon size={35}/></div><span className="module-hero__visual-line"/></div>
    </section>
    <div className="module-layout">
      <div className="module-main-column">
        <section className="module-panel">
          <div className="module-panel__heading"><div><span>نمای وضعیت</span><h3>{details.emptyTitle}</h3></div><span className="module-panel__heading-icon"><FileText size={17}/></span></div>
          <div className="module-empty"><span className="module-empty__icon">{locked ? <LockKeyhole size={23}/> : <Icon size={23}/>}</span><strong>{locked ? "این بخش فعلاً غیرفعال است" : "هنوز داده‌ای ثبت نشده است"}</strong><p>{details.emptyDescription}</p></div>
        </section>
        <section className="module-panel">
          <div className="module-panel__heading"><div><span>امکانات پیش‌بینی‌شده</span><h3>ابزارهای این بخش</h3></div><Sparkles size={18}/></div>
          <div className="module-feature-grid">{details.features.map(item => <FeatureCard key={item.title} {...item}/>)}</div>
        </section>
      </div>
      <aside className="module-side-column">
        <section className="module-panel module-roadmap">
          <div className="module-panel__heading"><div><span>گردش‌کار</span><h3>مراحل اصلی</h3></div><ListTodo size={18}/></div>
          <ol>{details.stages.map((stage, index) => <Stage key={stage} index={index}>{stage}</Stage>)}</ol>
        </section>
        <section className="module-assurance"><span><ShieldCheck size={19}/></span><strong>اطلاعات قابل اعتماد</strong><p>هیچ داده، فعالیت، عضو یا عدد مالی ساختگی نمایش داده نمی‌شود. اطلاعات پس از اتصال سرویس و بررسی مجوزها ارائه خواهد شد.</p><button type="button" onClick={onBack}>بازگشت به نمای کلی <ArrowLeft size={15}/></button></section>
      </aside>
    </div>
  </section>;
}
