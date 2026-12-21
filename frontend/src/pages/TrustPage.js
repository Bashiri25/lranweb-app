import { ShieldCheck, BadgeCheck, FileCheck2, LockKeyhole, ExternalLink, Info } from "lucide-react";
export default function TrustPage(){
 return <div className="trust-page">
  <section className="trust-hero"><span><ShieldCheck size={22}/></span><div><small>شفافیت و اعتبار پلتفرم</small><h1>اعتبار و نمادهای اعتماد</h1><p>اطلاعات مجوزها، تأییدیه‌ها و نمادهای رسمی پلتفرم باید شفاف، قابل بررسی و قابل استعلام باشند.</p></div></section>
  <section className="trust-status"><div className="trust-status-icon"><Info size={19}/></div><div><b>نمایش نمادها پس از احراز اصالت</b><p>در حال حاضر مدرک یا نماد رسمی تأییدشده‌ای برای نمایش در این صفحه ثبت نشده است. پس از دریافت و بررسی مدارک معتبر، هر نماد همراه با مرجع صادرکننده و راه استعلام درج خواهد شد.</p></div></section>
  <section className="trust-grid">
   <article><span><BadgeCheck size={20}/></span><b>نمادهای رسمی</b><p>فقط نمادهایی نمایش داده می‌شوند که متعلق به همین کسب‌وکار باشند و اعتبار آن‌ها قابل بررسی باشد.</p><small>هنوز مورد تأییدشده‌ای ثبت نشده</small></article>
   <article><span><FileCheck2 size={20}/></span><b>مجوزها و گواهی‌ها</b><p>نام مرجع صادرکننده، شناسه یا شماره مجوز و تاریخ اعتبار باید در کنار هر مدرک درج شود.</p><small>هنوز مدرکی ثبت نشده</small></article>
   <article><span><LockKeyhole size={20}/></span><b>امنیت و حریم خصوصی</b><p>توضیحات امنیتی جایگزین گواهی رسمی نیستند؛ هر ادعای فنی باید مستند و دقیق باشد.</p><small>اطلاعات فنی پس از ارزیابی منتشر می‌شود</small></article>
  </section>
  <section className="trust-verification"><ExternalLink size={17}/><div><b>روش بررسی اعتبار</b><p>برای هر نماد رسمی، لینک استعلام مستقیم از وب‌سایت مرجع صادرکننده ارائه خواهد شد. تصویر نماد به‌تنهایی مدرک اعتبار محسوب نمی‌شود.</p></div></section>
 </div>;
}
