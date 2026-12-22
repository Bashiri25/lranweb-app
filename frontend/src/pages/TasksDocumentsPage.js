import { useState } from "react";
import { NavLink } from "react-router-dom";
import { ArrowLeft, CalendarDays, CheckCircle2, CircleDashed, ClipboardList, FileText, FolderKanban, LockKeyhole, Plus, Search, ShieldCheck, UploadCloud } from "lucide-react";

export function TasksPage(){
 const [filter,setFilter]=useState("همه وضعیت‌ها");
 const [query,setQuery]=useState("");
 const filters=["همه وضعیت‌ها","در حال انجام","انجام‌شده","در انتظار"];
 return <div className="work-detail-page">
  <section className="work-detail-hero"><div><span className="work-detail-kicker"><ClipboardList size={15}/> مدیریت کار و زمان</span><h1>هر کار، یک گام به جلو.</h1><p>وظایف پروژه‌های خودت را با مسئولیت روشن، اولویت مشخص و مهلت قابل پیگیری مدیریت کن.</p><div className="work-detail-actions"><NavLink to="/workspace">بازگشت به پروژه‌ها <ArrowLeft size={15}/></NavLink><span><ShieldCheck size={14}/> فقط وظایف پروژه‌های مجاز</span></div></div><span className="work-detail-hero-icon"><ClipboardList size={36}/></span></section>
  <section className="work-detail-summary"><article><span><ClipboardList size={17}/></span><b>کل وظایف</b><strong>—</strong><small>در انتظار اتصال داده‌ها</small></article><article><span><CircleDashed size={17}/></span><b>در حال انجام</b><strong>—</strong><small>اطلاعاتی دریافت نشده</small></article><article><span><CheckCircle2 size={17}/></span><b>انجام‌شده</b><strong>—</strong><small>اطلاعاتی دریافت نشده</small></article><article><span><CalendarDays size={17}/></span><b>مهلت‌های نزدیک</b><strong>—</strong><small>پس از اتصال برنامه</small></article></section>
  <section className="work-detail-panel"><div className="work-detail-panel-head"><div><span>YOUR TASKS</span><h2>فهرست وظایف</h2><p>هیچ وظیفه‌ای بدون دریافت از سرویس به‌عنوان داده واقعی نمایش داده نمی‌شود.</p></div><button type="button" disabled title="ثبت وظیفه پس از اتصال سرویس فعال می‌شود"><Plus size={15}/> وظیفه جدید</button></div>
   <div className="work-detail-toolbar"><label><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجوی عنوان وظیفه" aria-label="جست‌وجوی وظایف"/></label><div>{filters.map(x=><button type="button" key={x} className={filter===x?"active":""} aria-pressed={filter===x} onClick={()=>setFilter(x)}>{x}</button>)}</div></div>
   <div className="work-detail-empty" role="status" aria-live="polite"><span><ClipboardList size={23}/></span><b>{query?"وظیفه‌ای با این عبارت پیدا نشد":filter==="همه وضعیت‌ها"?"هنوز وظیفه‌ای برای نمایش وجود ندارد":"وظیفه‌ای در این وضعیت ثبت نشده است"}</b><p>{query?"عبارت جست‌وجو را تغییر بده.":"پس از اتصال سرویس وظایف، عنوان، مسئول، اولویت، مهلت و وضعیت هر کار در این بخش نمایش داده می‌شود."}</p><small><LockKeyhole size={13}/> اطلاعات وظایف خصوصی و محدود به اعضای مجاز پروژه است.</small></div>
  </section>
 </div>;
}

export function DocumentsPage(){
 const [kind,setKind]=useState("همه فایل‌ها");
 const [query,setQuery]=useState("");
 const kinds=["همه فایل‌ها","اسناد","تصاویر","سایر فایل‌ها"];
 return <div className="work-detail-page">
  <section className="work-detail-hero document-hero"><div><span className="work-detail-kicker"><FileText size={15}/> دانش و مستندات پروژه</span><h1>همه چیز، مرتب و در دسترس.</h1><p>فایل‌ها، تصمیم‌ها و مستندات مرتبط با پروژه را سامان بده؛ دسترسی هر سند باید به عضویت و مجوز همان پروژه محدود باشد.</p><div className="work-detail-actions"><NavLink to="/workspace">بازگشت به پروژه‌ها <ArrowLeft size={15}/></NavLink><span><ShieldCheck size={14}/> محرمانگی و کنترل دسترسی</span></div></div><span className="work-detail-hero-icon"><FileText size={36}/></span></section>
  <section className="work-detail-summary document-summary"><article><span><FileText size={17}/></span><b>اسناد</b><strong>—</strong><small>داده‌ای دریافت نشده</small></article><article><span><UploadCloud size={17}/></span><b>فایل‌های بارگذاری‌شده</b><strong>—</strong><small>داده‌ای دریافت نشده</small></article><article><span><FolderKanban size={17}/></span><b>پروژه‌های دارای فایل</b><strong>—</strong><small>داده‌ای دریافت نشده</small></article></section>
  <section className="work-detail-panel"><div className="work-detail-panel-head"><div><span>PROJECT LIBRARY</span><h2>کتابخانه اسناد</h2><p>فایل‌های قابل مشاهده پس از دریافت از سرور در این قسمت قرار می‌گیرند.</p></div><button type="button" disabled title="بارگذاری فایل پس از اتصال سرویس فعال می‌شود"><UploadCloud size={15}/> بارگذاری فایل</button></div>
   <div className="work-detail-toolbar"><label><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجوی نام فایل" aria-label="جست‌وجوی اسناد"/></label><div>{kinds.map(x=><button type="button" key={x} className={kind===x?"active":""} aria-pressed={kind===x} onClick={()=>setKind(x)}>{x}</button>)}</div></div>
   <div className="work-detail-empty" role="status" aria-live="polite"><span><FileText size={23}/></span><b>{query?"فایلی با این نام پیدا نشد":kind==="همه فایل‌ها"?"هنوز فایلی برای نمایش وجود ندارد":"هنوز "+kind+" برای نمایش وجود ندارد"}</b><p>{query?"عبارت جست‌وجو را تغییر بده.":"با اتصال سرویس مستندات، نام فایل، پروژه مرتبط، مالک، تاریخ و سطح دسترسی در این بخش نمایش داده می‌شود."}</p><small><LockKeyhole size={13}/> فایل‌ها خصوصی هستند و برای افراد خارج از پروژه قابل مشاهده نخواهند بود.</small></div>
  </section>
 </div>;
}
