import { NavLink } from "react-router-dom";
import { ArrowLeft, Bookmark, Lightbulb, Package, BriefcaseBusiness } from "lucide-react";

export default function SavedPage(){
 return <div className="dedicated-page saved-page" dir="rtl">
  <section className="dedicated-hero saved-hero"><div className="dedicated-hero-copy"><span className="dedicated-eyebrow"><Bookmark size={15}/> فضای شخصی</span><h1>موارد مهمت را یکجا نگه دار</h1><p>این بخش برای دسترسی دوباره به ایده‌ها، محصولات و فرصت‌های منتخب طراحی شده است. در حال حاضر فهرست ذخیره‌شده‌ای از حساب یا سرور دریافت نمی‌شود.</p><div className="dedicated-actions"><NavLink className="primary-button" to="/ideas">مرور ایده‌ها <ArrowLeft size={15}/></NavLink><span><Bookmark size={15}/> فهرست شخصی هنوز خالی است</span></div></div><div className="dedicated-hero-symbol"><Bookmark size={38}/><span>YOUR LIST</span></div></section>
  <section className="dedicated-empty" role="status" aria-live="polite"><span className="dedicated-empty-icon"><Bookmark size={23}/></span><div><span className="dedicated-status">فهرست ذخیره‌شده‌ها</span><h2>هنوز موردی برای نمایش وجود ندارد</h2><p>ذخیره‌سازی و همگام‌سازی موارد با حساب کاربری هنوز فعال نشده است؛ بنابراین چیزی به‌صورت نمایشی یا ساختگی در این فهرست نشان داده نمی‌شود.</p><NavLink to="/market">رفتن به بازار محصولات <ArrowLeft size={14}/></NavLink></div></section>
  <div className="saved-shortcuts"><NavLink to="/ideas"><Lightbulb size={19}/><span><b>ایده‌ها</b><small>مرور ایده‌های منتشرشده</small></span><ArrowLeft size={15}/></NavLink><NavLink to="/market"><Package size={19}/><span><b>بازار محصولات</b><small>بررسی کالاها و عرضه‌ها</small></span><ArrowLeft size={15}/></NavLink><NavLink to="/experts"><BriefcaseBusiness size={19}/><span><b>متخصصان و خدمات</b><small>پیداکردن تخصص موردنیاز</small></span><ArrowLeft size={15}/></NavLink></div>
 </div>;
}
