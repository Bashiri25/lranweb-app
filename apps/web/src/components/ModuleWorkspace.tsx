import { useMemo, useState, type ReactNode } from "react";
import {
  ArrowLeft, ArrowUpRight, CalendarClock, CalendarDays, CheckCircle2,
  CircleDashed, Clock3, FileText, Filter, FolderKanban, HandCoins,
  Lightbulb, LockKeyhole, Search, ShieldCheck, Users, Wallet,
  BriefcaseBusiness, ListTodo, UserRoundPlus, ClipboardList, Plus,
} from "lucide-react";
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
  primaryLabel: string;
  searchPlaceholder: string;
  tabs: string[];
  features: { icon: typeof Lightbulb; title: string; description: string }[];
  stages: string[];
};
const moduleDetails: Record<ModuleSection, ModuleConfig> = {
  ideas: {
    icon: Lightbulb, eyebrow: "فضای نوآوری",
    description: "ایده‌ها را از یادداشت اولیه تا ارزیابی، همکاری و تبدیل‌شدن به فرصت اجرایی در یک مسیر منظم پیش ببرید.",
    status: "پیش‌نمایش رابط کاربری",
    statusDetail: "ساختار صفحه آماده مشاهده است؛ ثبت و دریافت اطلاعات پس از اتصال کامل API فعال می‌شود.",
    emptyTitle: "هنوز ایده‌ای برای نمایش وجود ندارد",
    emptyDescription: "با فعال‌شدن سرویس ایده‌ها، پرونده‌های واقعی شما همراه با وضعیت بررسی، مالک و زمان آخرین تغییر در این فهرست قرار می‌گیرند.",
    primaryLabel: "ثبت ایده جدید", searchPlaceholder: "جست‌وجو در عنوان و توضیحات ایده‌ها...",
    tabs: ["همه ایده‌ها", "پیش‌نویس‌ها", "در حال بررسی", "منتشرشده"],
    features: [
      { icon: FileText, title: "پرونده کامل ایده", description: "شرح مسئله، راه‌حل، مخاطب و مستندات هر ایده در یک صفحه." },
      { icon: CheckCircle2, title: "ارزیابی شفاف", description: "معیارهای بررسی و نتیجه تصمیم‌ها در سوابق ایده ثبت می‌شوند." },
      { icon: Users, title: "همکاری کنترل‌شده", description: "دعوت همکار و تعیین دسترسی بدون افشای محتوای خصوصی." },
    ],
    stages: ["پیش‌نویس", "بررسی اولیه", "ارزیابی", "انتشار یا اجرا"],
  },
  projects: {
    icon: FolderKanban, eyebrow: "مدیریت اجرا",
    description: "پروژه‌ها، مسئولیت‌ها و زمان‌بندی را در یک نمای واحد دنبال کنید؛ از تعریف محدوده کار تا تحویل نهایی.",
    status: "پیش‌نمایش رابط کاربری",
    statusDetail: "ساختار مدیریت پروژه آماده است؛ تا اتصال سرویس، پروژه یا وظیفه آزمایشی ساخته نمی‌شود.",
    emptyTitle: "پروژه‌ای برای نمایش وجود ندارد",
    emptyDescription: "پروژه‌های واقعی پس از اتصال سرویس، با مسئول، وضعیت، میزان پیشرفت و موعد تحویل در این بخش نمایش داده خواهند شد.",
    primaryLabel: "ایجاد پروژه", searchPlaceholder: "جست‌وجوی پروژه‌ها...",
    tabs: ["همه پروژه‌ها", "فعال", "متوقف‌شده", "تکمیل‌شده"],
    features: [
      { icon: ListTodo, title: "وظایف و چک‌لیست‌ها", description: "تقسیم کار به مراحل کوچک و قابل پیگیری." },
      { icon: UserRoundPlus, title: "مسئولیت‌ها", description: "تعیین مسئول و سطح دسترسی اعضای پروژه." },
      { icon: CalendarClock, title: "زمان‌بندی", description: "مهلت‌ها، وابستگی‌ها و نقاط تحویل پروژه." },
    ],
    stages: ["تعریف محدوده", "برنامه‌ریزی", "اجرا و پایش", "تحویل و ارزیابی"],
  },
  finance: {
    icon: Wallet, eyebrow: "شفافیت مالی",
    description: "ساختار سهام، سرمایه‌گذاری‌ها، درخواست‌های مالی و سوابق قابل حسابرسی در یک فضای دقیق مدیریت می‌شوند.",
    status: "قفل تا تکمیل تنظیمات سهام",
    statusDetail: "این بخش پس از ثبت اولیه سهام توسط مدیران و تکمیل گردش تأیید فعال می‌شود.",
    emptyTitle: "دسترسی مالی هنوز فعال نشده است",
    emptyDescription: "برای جلوگیری از نمایش ارقام نادرست، تا زمان تکمیل تنظیمات اولیه هیچ موجودی، درصد سهام یا گزارش مالی نشان داده نمی‌شود.",
    primaryLabel: "بخش غیرفعال است", searchPlaceholder: "جست‌وجو پس از فعال‌سازی...",
    tabs: ["نمای کلی", "سهام", "سرمایه‌گذاری‌ها", "سوابق"],
    features: [
      { icon: HandCoins, title: "سرمایه‌گذاری", description: "ثبت مشارکت‌ها و پیگیری وضعیت درخواست‌ها." },
      { icon: Users, title: "مالکیت و سهام", description: "نمایش سهم مالکان و گردش انتقال با تأییدهای لازم." },
      { icon: FileText, title: "گزارش و اسناد", description: "گزارش‌های مستند با سطح دسترسی و سابقه تغییرات." },
    ],
    stages: ["تنظیم اولیه سهام", "ثبت سرمایه", "درخواست‌ها", "گزارش‌ها"],
  },
  calendar: {
    icon: CalendarDays, eyebrow: "هماهنگی و زمان‌بندی",
    description: "جلسه‌ها، موعدهای پروژه و برنامه‌های تیم را در یک تقویم مشترک و قابل مدیریت سازمان‌دهی کنید.",
    status: "پیش‌نمایش رابط کاربری",
    statusDetail: "نمای تقویم آماده است؛ هیچ جلسه یا یادآوری ساختگی در تقویم قرار داده نشده است.",
    emptyTitle: "برنامه‌ای ثبت نشده است",
    emptyDescription: "جلسه‌ها و موعدهای واقعی پس از اتصال سرویس تقویم در نمای ماهانه، هفتگی و فهرستی قرار می‌گیرند.",
    primaryLabel: "ایجاد رویداد", searchPlaceholder: "جست‌وجوی جلسه‌ها و رویدادها...",
    tabs: ["ماه", "هفته", "فهرست", "موعدهای گذشته"],
    features: [
      { icon: CalendarClock, title: "جلسه‌ها", description: "زمان، شرکت‌کنندگان و دستور جلسه در یک رویداد." },
      { icon: Clock3, title: "موعدهای مهم", description: "نمایش مهلت وظایف و نقاط تحویل پروژه." },
      { icon: Users, title: "هماهنگی اعضا", description: "دعوت اعضا و مدیریت دسترسی به جلسه‌ها." },
    ],
    stages: ["امروز", "این هفته", "جلسات آینده", "موعدهای گذشته"],
  },
  team: {
    icon: BriefcaseBusiness, eyebrow: "همکاری سازمانی",
    description: "اعضای تیم، نقش‌ها، درخواست‌های کارکنان و مسئولیت‌ها را با کنترل دسترسی دقیق مدیریت کنید.",
    status: "پیش‌نمایش رابط کاربری",
    statusDetail: "این صفحه برای نمایش ساختار تیم و گردش درخواست‌های کارکنان آماده شده است؛ اطلاعات فقط از سرویس واقعی دریافت می‌شود.",
    emptyTitle: "درخواستی برای نمایش وجود ندارد",
    emptyDescription: "درخواست‌های ثبت‌شده کارکنان پس از اتصال سرویس، با فرستنده، موضوع، تاریخ و وضعیت رسیدگی در این فهرست قرار می‌گیرند.",
    primaryLabel: "دعوت عضو", searchPlaceholder: "جست‌وجوی نام عضو یا درخواست...",
    tabs: ["درخواست‌های کارکنان", "اعضای تیم", "نقش‌ها", "سوابق"],
    features: [
      { icon: Users, title: "اعضا و نقش‌ها", description: "مدیریت عضویت‌ها و مسئولیت هر فرد." },
      { icon: ClipboardList, title: "درخواست‌های کارکنان", description: "ثبت، ارجاع و پیگیری درخواست‌ها برای مدیران." },
      { icon: ShieldCheck, title: "دسترسی‌ها", description: "اعطای حداقل دسترسی لازم و ثبت تغییرات." },
    ],
    stages: ["ثبت درخواست", "ارجاع به مدیر", "رسیدگی", "پاسخ و بایگانی"],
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
  const [tab, setTab] = useState(0);
  const [query, setQuery] = useState("");
  const filteredTabs = useMemo(() => details.tabs.filter(item => item.toLocaleLowerCase("fa").includes(query.toLocaleLowerCase("fa"))), [details.tabs, query]);
  return <section className={"module-workspace module-workspace--" + section} dir="rtl" aria-labelledby="module-workspace-title">
    <header className="module-heading">
      <div className="module-heading__identity"><span className="module-heading__icon"><Icon size={22}/></span><div><span className="module-eyebrow">{details.eyebrow}</span><h2 id="module-workspace-title">{title}</h2></div></div>
      <span className={locked ? "module-status module-status--locked" : "module-status"}>{locked ? <LockKeyhole size={14}/> : <CircleDashed size={14}/>} {details.status}</span>
    </header>

    <section className="module-hero">
      <div className="module-hero__copy"><span className="module-hero__overline">فضای کاری ایران‌وب</span><h3>{details.description}</h3><p>{details.statusDetail}</p></div>
      <div className="module-hero__visual" aria-hidden="true"><div className="module-hero__visual-inner"><Icon size={35}/></div><span className="module-hero__visual-line"/></div>
    </section>

    <section className="module-workbench">
      <div className="module-workbench__top">
        <div><span className="module-eyebrow">مدیریت و پیگیری</span><h3>{section === "team" ? "مرکز تیم و درخواست‌ها" : section === "calendar" ? "برنامه‌ها و رویدادها" : section === "finance" ? "دفتر مالی پلتفرم" : section === "projects" ? "فضای پروژه‌ها" : "فهرست ایده‌ها"}</h3></div>
        <button type="button" className="module-create-button" disabled title={locked ? "پس از تکمیل تنظیمات سهام فعال می‌شود" : "پس از اتصال API فعال می‌شود"}><Plus size={16}/>{details.primaryLabel}</button>
      </div>
      <div className="module-toolbar">
        <label className="module-search"><Search size={16}/><input value={query} onChange={event => setQuery(event.target.value)} placeholder={details.searchPlaceholder}/></label>
        <button type="button" className="module-filter-button" disabled><Filter size={15}/> فیلترها</button>
      </div>
      <div className="module-tabs" role="tablist" aria-label="فیلترهای بخش">
        {details.tabs.map((item, index) => <button key={item} type="button" role="tab" aria-selected={tab === index} className={tab === index ? "is-active" : ""} onClick={() => setTab(index)}>{item}</button>)}
      </div>
      {query && <div className="module-search-feedback">جست‌وجو فقط عنوان دسته‌ها را فیلتر می‌کند؛ برای جست‌وجوی داده‌ها باید سرویس این بخش متصل شود.</div>}
      <div className="module-records" aria-live="polite">
        <div className="module-records__header"><span>{section === "team" ? "موضوع / عضو" : section === "calendar" ? "عنوان / زمان" : section === "finance" ? "شرح / شناسه" : section === "projects" ? "عنوان / مسئول" : "عنوان / مالک"}</span><span>وضعیت</span><span>آخرین تغییر</span><span>عملیات</span></div>
        <div className="module-empty"><span className="module-empty__icon">{locked ? <LockKeyhole size={23}/> : <Icon size={23}/>}</span><strong>{locked ? "این بخش فعلاً غیرفعال است" : details.emptyTitle}</strong><p>{locked ? "پس از تکمیل و تأیید تنظیمات اولیه سهام، اطلاعات مجاز این بخش نمایش داده می‌شود." : details.emptyDescription}</p><small>{filteredTabs.length ? details.tabs[tab] : "موردی مطابق جست‌وجو پیدا نشد"}</small></div>
      </div>
      <div className="module-workbench__foot"><span><ShieldCheck size={14}/> نمایش داده‌ها بر اساس سطح دسترسی حساب انجام می‌شود.</span><span>۰ مورد</span></div>
    </section>

    <div className="module-layout">
      <div className="module-main-column">
        <section className="module-panel">
          <div className="module-panel__heading"><div><span>امکانات این بخش</span><h3>ابزارهای اصلی</h3></div><ArrowUpRight size={18}/></div>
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
