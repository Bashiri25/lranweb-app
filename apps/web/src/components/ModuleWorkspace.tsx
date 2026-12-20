import { ArrowLeft, CalendarDays, CheckCircle2, CircleDashed, FolderKanban, Lightbulb, ShieldCheck, Users, Wallet } from "lucide-react";
import type { ReactNode } from "react";
import "./module-workspace.css";

type ModuleSection = "ideas" | "projects" | "finance" | "calendar" | "team";
const moduleDetails: Record<ModuleSection, { icon: typeof Lightbulb; eyebrow: string; description: string; points: string[] }> = {
  ideas: { icon: Lightbulb, eyebrow: "فضای نوآوری", description: "محیطی برای ثبت، بررسی و پرورش ایده‌ها و فرصت‌های همکاری. داده یا پیشنهاد آزمایشی در این صفحه نمایش داده نمی‌شود.", points: ["ثبت و دسته‌بندی ایده‌ها", "بررسی و پیگیری وضعیت ایده", "همکاری اعضا روی ایده‌ها"] },
  projects: { icon: FolderKanban, eyebrow: "مدیریت اجرا", description: "مرکز برنامه‌ریزی پروژه‌ها، تقسیم مسئولیت‌ها و پیگیری پیشرفت کارها؛ گردش‌کارهای اجرایی این بخش هنوز در حال توسعه‌اند.", points: ["ساختاردهی پروژه و وظایف", "تعیین مسئولیت و مهلت", "پیگیری وضعیت و فعالیت‌ها"] },
  finance: { icon: Wallet, eyebrow: "شفافیت مالی", description: "فضای مدیریت اطلاعات مالی و سرمایه‌گذاری. تا زمان تکمیل و تأیید تنظیمات سهام، هیچ سهم یا عدد مالی فرضی نمایش داده نمی‌شود.", points: ["ساختار سهام و سرمایه‌گذاری", "ثبت و پیگیری درخواست‌ها", "گزارش‌های مالی با دسترسی مجاز"] },
  calendar: { icon: CalendarDays, eyebrow: "هماهنگی تیم", description: "محیط برنامه‌ریزی جلسات، رویدادهای کاری و زمان‌بندی فعالیت‌ها؛ هنوز به تقویم و سرویس زمان‌بندی متصل نشده است.", points: ["برنامه‌ریزی جلسه‌ها", "هماهنگی زمان اعضا", "یادآوری و پیگیری برنامه‌ها"] },
  team: { icon: Users, eyebrow: "همکاری سازمانی", description: "مرکز مدیریت اعضا، نقش‌ها و درخواست‌های کارکنان. اطلاعات اعضا فقط پس از اتصال سرویس و مطابق سطح دسترسی نمایش داده خواهد شد.", points: ["مدیریت اعضا و نقش‌ها", "رسیدگی به درخواست کارکنان", "کنترل دسترسی و مسئولیت‌ها"] },
};
function FeatureRow({ children }: { children: ReactNode }) {
  return <li className="module-workspace__feature"><CheckCircle2 size={17}/><span>{children}</span></li>;
}
export function ModuleWorkspace({ section, title, onBack }: { section: ModuleSection; title: string; onBack: () => void }) {
  const details = moduleDetails[section];
  const Icon = details.icon;
  return <section className="module-workspace" dir="rtl" aria-labelledby="module-workspace-title">
    <div className="module-workspace__hero">
      <div className="module-workspace__hero-copy">
        <span className="module-workspace__eyebrow"><Icon size={15}/>{details.eyebrow}</span>
        <h2 id="module-workspace-title">{title}</h2>
        <p>{details.description}</p>
        <div className="module-workspace__status"><CircleDashed size={15}/> در حال آماده‌سازی و اتصال سرویس‌ها</div>
      </div>
      <div className="module-workspace__art" aria-hidden="true"><div className="module-workspace__art-orbit orbit-one"/><div className="module-workspace__art-orbit orbit-two"/><span><Icon size={42}/></span></div>
    </div>
    <div className="module-workspace__lower">
      <article className="module-workspace__card">
        <div className="module-workspace__card-heading"><div><span>ساختار این بخش</span><h3>چه امکاناتی در نظر گرفته شده؟</h3></div><ShieldCheck size={19}/></div>
        <ul>{details.points.map(point => <FeatureRow key={point}>{point}</FeatureRow>)}</ul>
      </article>
      <aside className="module-workspace__notice">
        <span className="module-workspace__notice-icon"><ShieldCheck size={20}/></span>
        <strong>حفظ صحت اطلاعات</strong>
        <p>تا زمان آماده‌شدن سرویس واقعی، داده آزمایشی، موجودی ساختگی یا عملیات نمایشی در این بخش قرار نمی‌گیرد.</p>
        <button type="button" onClick={onBack}>بازگشت به نمای کلی <ArrowLeft size={15}/></button>
      </aside>
    </div>
  </section>;
}
