import { NavLink } from "react-router-dom";
import { ArrowLeft, BookOpen, Compass, GraduationCap, Search, Sparkles } from "lucide-react";

export default function LearningPage(){
 return <div className="dedicated-page learning-page" dir="rtl">
  <section className="dedicated-hero"><div className="dedicated-hero-copy"><span className="dedicated-eyebrow"><GraduationCap size={15}/> یادگیری و توسعه مهارت</span><h1>یادگیری را به یک مسیر روشن تبدیل کن</h1><p>اینجا قرار است مسیرهای آموزشی و منابع معتبر متناسب با هدف تو گردآوری شوند. تا زمان انتشار محتوای تأییدشده، دوره یا مدرس ساختگی نمایش داده نمی‌شود.</p><div className="dedicated-actions"><NavLink className="primary-button" to="/experts">آشنایی با متخصصان <ArrowLeft size={15}/></NavLink><span><BookOpen size={15}/> محتوای آموزشی به‌زودی اضافه می‌شود</span></div></div><div className="dedicated-hero-symbol"><BookOpen size={38}/><span>LEARNING</span></div></section>
  <section className="dedicated-empty"><span className="dedicated-empty-icon"><Search size={23}/></span><div><span className="dedicated-status">کتابخانه آموزشی</span><h2>هنوز محتوای آموزشی منتشر نشده است</h2><p>وقتی دوره‌ها و منابع آموزشی بررسی و منتشر شوند، از همین بخش می‌توانی آن‌ها را ببینی و مسیر یادگیری‌ات را دنبال کنی.</p><NavLink to="/events">مشاهده رویدادها و نشست‌ها <ArrowLeft size={14}/></NavLink></div></section>
  <div className="dedicated-info-grid"><article><span><Compass size={18}/></span><b>مسیرهای هدفمند</b><p>محتوا بر اساس مهارت و هدف دسته‌بندی خواهد شد.</p></article><article><span><Sparkles size={18}/></span><b>محتوای بررسی‌شده</b><p>فقط منابع منتشرشده و قابل‌بررسی در فهرست قرار می‌گیرند.</p></article><article><span><GraduationCap size={18}/></span><b>پیگیری پیشرفت</b><p>امکان ثبت پیشرفت پس از فعال‌شدن سرویس آموزشی فراهم می‌شود.</p></article></div>
 </div>;
}
