import { ShieldCheck, BadgeCheck, FileCheck2, LockKeyhole, ExternalLink, Info, ArrowUpLeft, ClipboardCheck } from "lucide-react";

const trustItems = [
  { icon: BadgeCheck, title: "نمادهای رسمی", description: "نمادهایی که مالکیت آن‌ها برای پلتفرم احراز شده و اعتبارشان از مرجع صادرکننده قابل استعلام باشد.", status: "هنوز نماد تأییدشده‌ای ثبت نشده" },
  { icon: FileCheck2, title: "مجوزها و گواهی‌ها", description: "مدارک قانونی و گواهی‌ها همراه با نام مرجع صادرکننده، شناسه مجوز و تاریخ اعتبار منتشر می‌شوند.", status: "هنوز مدرکی ثبت نشده" },
  { icon: LockKeyhole, title: "امنیت و حریم خصوصی", description: "اطلاعات مربوط به اقدامات امنیتی فقط پس از بررسی و مستندسازی دقیق منتشر خواهد شد.", status: "اطلاعات در دست تکمیل است" },
];

export default function TrustPage() {
  return (
    <main className="trust-page">
      <section className="trust-hero">
        <div className="trust-hero-copy">
          <span className="trust-eyebrow"><ShieldCheck size={14} /> شفافیت، اصالت و پاسخ‌گویی</span>
          <h1>اعتبار و نمادهای اعتماد</h1>
          <p>اینجا می‌توانی مدارک رسمی، مجوزها و راه‌های بررسی اعتبار پلتفرم را مشاهده کنی؛ بدون ادعاهای تأییدنشده و نشان‌های غیرقابل استعلام.</p>
        </div>
        <div className="trust-hero-art" aria-hidden="true">
          <div className="trust-seal"><ShieldCheck size={43} strokeWidth={1.35} /></div>
          <span className="trust-orbit trust-orbit-one" />
          <span className="trust-orbit trust-orbit-two" />
          <i className="trust-spark trust-spark-one" />
          <i className="trust-spark trust-spark-two" />
        </div>
      </section>

      <section className="trust-status">
        <span className="trust-status-icon"><Info size={20} /></span>
        <div><strong>وضعیت فعلی مدارک</strong><p>در حال حاضر مدرک یا نماد رسمی تأییدشده‌ای برای نمایش ثبت نشده است. پس از دریافت و بررسی اصالت مدارک، اطلاعات کامل و لینک استعلام آن‌ها در همین صفحه قرار می‌گیرد.</p></div>
        <span className="trust-status-label">در انتظار ثبت مدارک</span>
      </section>

      <div className="trust-section-heading"><div><span>اطلاعات قابل بررسی</span><h2>چه مواردی اینجا منتشر می‌شوند؟</h2></div><small>به‌روزرسانی پس از احراز اصالت</small></div>
      <section className="trust-grid">
        {trustItems.map(({ icon: Icon, title, description, status }, index) => (
          <article className="trust-card" key={title}>
            <div className="trust-card-top"><span className="trust-card-icon"><Icon size={21} /></span><span className="trust-card-index">۰{index + 1}</span></div>
            <h3>{title}</h3><p>{description}</p>
            <div className="trust-card-status"><span />{status}</div>
          </article>
        ))}
      </section>

      <section className="trust-verification">
        <span className="trust-verification-icon"><ClipboardCheck size={21} /></span>
        <div><h3>چطور از اعتبار یک نماد مطمئن شوی؟</h3><p>هر نماد معتبر باید به مرجع رسمی صادرکننده متصل باشد. هنگام ثبت مدارک، لینک مستقیم استعلام، شناسه و تاریخ اعتبار را نیز منتشر می‌کنیم.</p></div>
        <span className="trust-verification-mark"><ArrowUpLeft size={18} /></span>
      </section>
      <p className="trust-footnote"><ExternalLink size={13} /> تصویر یک نماد به‌تنهایی اثبات‌کننده اعتبار آن نیست؛ مرجع استعلام و اطلاعات ثبت‌شده ملاک بررسی هستند.</p>
    </main>
  );
}
