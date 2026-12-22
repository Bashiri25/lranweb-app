import { useState } from "react";
import { Search, BriefcaseBusiness, Code2, Palette, Megaphone, Calculator, GraduationCap, ShieldCheck, SlidersHorizontal, RotateCcw, UserRoundSearch, FileCheck2, MessageCircle, ChevronDown } from "lucide-react";
const categories=["همه تخصص‌ها","توسعه نرم‌افزار","طراحی و تجربه کاربری","بازاریابی و محتوا","مالی و مشاوره","آموزش و منتورینگ"];
const types=["همه خدمات","پروژه‌ای","ساعتی","مشاوره‌ای"];
const categoryIcons=[Code2,Palette,Megaphone,Calculator,GraduationCap];
export default function ExpertsPage(){
 const [query,setQuery]=useState("");
 const [category,setCategory]=useState(categories[0]);
 const [type,setType]=useState(types[0]);
 const [location,setLocation]=useState("");
 const [verified,setVerified]=useState(false);
 const [notice,setNotice]=useState("");
 const reset=()=>{setQuery("");setCategory(categories[0]);setType(types[0]);setLocation("");setVerified(false);setNotice("")};
 return <div className="experts-page">
  <section className="experts-hero"><div><span className="experts-kicker"><BriefcaseBusiness size={14}/> شبکه تخصص و خدمات</span><h1>برای کار درست،<br/><em>تخصص درست را پیدا کن.</em></h1><p>متخصصان و خدمات را با توجه به حوزه، نوع همکاری و نیاز پروژه بررسی کن.</p><div className="experts-hero-trust"><ShieldCheck size={14}/> اطلاعات تأییدشده از اطلاعات معرفی‌شده جدا خواهند بود.</div></div><div className="experts-hero-art"><span><BriefcaseBusiness size={31}/></span><i/><b/></div></section>
  <section className="experts-search-card"><div className="experts-card-heading"><div><span><SlidersHorizontal size={17}/></span><div><b>جست‌وجوی متخصص و خدمت</b><small>معیارهای موردنظرت را انتخاب کن.</small></div></div><button type="button" onClick={reset}><RotateCcw size={13}/> پاک‌کردن فیلترها</button></div>
   <div className="experts-filter-grid"><label className="experts-field experts-query"><span>عبارت جست‌وجو</span><div><Search size={15}/><input aria-label="عبارت جست‌وجوی متخصص یا خدمت" value={query} onChange={e=>setQuery(e.target.value)} placeholder="عنوان خدمت، تخصص یا مهارت..."/></div></label>
    <label className="experts-field"><span>حوزه تخصص</span><select value={category} onChange={e=>setCategory(e.target.value)}>{categories.map(x=><option key={x}>{x}</option>)}</select></label>
    <label className="experts-field"><span>نوع ارائه خدمت</span><select value={type} onChange={e=>setType(e.target.value)}>{types.map(x=><option key={x}>{x}</option>)}</select></label>
    <label className="experts-field"><span>محدوده مکانی (اختیاری)</span><input aria-label="محدوده مکانی" value={location} onChange={e=>setLocation(e.target.value)} placeholder="شهر یا منطقه"/></label>
   </div>
   <div className="experts-filter-bottom"><label><input type="checkbox" checked={verified} onChange={e=>setVerified(e.target.checked)}/> فقط متخصصان تأییدشده</label><button type="button" onClick={()=>setNotice("برای جست‌وجوی متخصصان و خدمات واقعی، سرویس فهرست متخصصان باید متصل شود.")}>جست‌وجوی متخصصان <Search size={14}/></button></div>
   {notice&&<p className="experts-notice" role="status">{notice}</p>}
  </section>
  <section className="experts-categories"><div className="experts-section-head"><div><h2>حوزه‌های تخصصی</h2><p>برای محدودکردن جست‌وجو یک حوزه را انتخاب کن.</p></div><span>۵ حوزه</span></div><div className="experts-category-grid">{categories.slice(1).map((name,i)=>{const Icon=categoryIcons[i];return <button key={name} onClick={()=>setCategory(name)} className={category===name?"selected":""} aria-pressed={category===name}><span><Icon size={19}/></span><b>{name}</b><small>انتخاب این حوزه <ChevronDown size={11}/></small></button>})}</div></section>
  <section className="experts-results"><div className="experts-section-head"><div><h2>متخصصان و خدمات</h2><p>نتایج بر اساس اطلاعات قابل مشاهده و مجوز حساب نمایش داده می‌شوند.</p></div><span aria-live="polite" aria-atomic="true">۰ نتیجه</span></div><div className="experts-empty" role="status" aria-live="polite"><span><UserRoundSearch size={29}/></span><b>هنوز متخصص یا خدمت قابل نمایشی وجود ندارد</b><p>پس از اتصال سرویس متخصصان و دریافت اطلاعات مجاز، نتایج متناسب با فیلترهای شما اینجا نمایش داده می‌شوند.</p><small>هیچ نام، امتیاز، قیمت یا سابقهٔ ساختگی نمایش داده نمی‌شود.</small></div></section>
  <section className="experts-guidance"><span><FileCheck2 size={18}/></span><div><b>پیش از سفارش خدمت، محدوده همکاری را شفاف کنید</b><p>شرح خروجی، زمان تحویل، هزینه، مراحل پرداخت و شرایط اصلاح را پیش از شروع کار مکتوب کنید.</p></div><MessageCircle size={18}/></section>
 </div>;
}
