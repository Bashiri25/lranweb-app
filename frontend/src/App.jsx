import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useState } from 'react';
import {
  Activity, ArrowLeft, Bell, Bookmark, BriefcaseBusiness, Building2, CalendarDays,
  ChevronLeft, CircleHelp, Compass, GraduationCap, LayoutDashboard, Lightbulb,
  MessageCircle, Search, Settings2, ShieldCheck, ShoppingBag, Sparkles, Users,
  WalletCards, X
} from 'lucide-react';

const primary = [
  ['home','نمای کلی',LayoutDashboard],['ideas','کشف ایده‌ها',Lightbulb],
  ['community','جامعه و شبکه‌سازی',Users],['experts','متخصصان و خدمات',BriefcaseBusiness],
  ['market','بازار محصولات',ShoppingBag],['investment','سرمایه‌گذاری',WalletCards],
  ['learning','مرکز آموزش',GraduationCap],['events','رویدادها و وبینارها',CalendarDays]
];
const personal = [
  ['workspace','فضای پروژه‌ها',Building2],['messages','گپ‌ها',MessageCircle],
  ['team','پیدا کردن هم‌تیمی',Users],['saved','ذخیره‌شده‌ها',Bookmark],
  ['notifications','اعلان‌ها',Bell],['profile','پروفایل من',Activity]
];
const pageInfo = {
  home:['نمای کلی','نمایی یکپارچه از فعالیت‌ها و فرصت‌های پیش روی شما.'],
  ideas:['کشف ایده‌ها','ایده‌های تازه را ببینید، بررسی کنید و در شکل‌گیری آن‌ها مشارکت کنید.'],
  community:['جامعه و شبکه‌سازی','با اعضا ارتباط بگیرید و گفت‌وگوهای تخصصی را دنبال کنید.'],
  experts:['متخصصان و خدمات','متخصصان و خدمات متناسب با نیاز پروژه‌تان را پیدا کنید.'],
  market:['بازار محصولات','محصولات و عرضه‌های فروشگاه‌های مختلف را بررسی و مقایسه کنید.'],
  investment:['سرمایه‌گذاری','فرصت‌ها، شرایط و گزارش‌های سرمایه‌گذاری را بررسی کنید.'],
  learning:['مرکز آموزش','مسیرهای یادگیری و محتوای آموزشی را دنبال کنید.'],
  events:['رویدادها و وبینارها','رویدادهای پیش رو و برنامه‌های تخصصی را کشف کنید.'],
  workspace:['فضای پروژه‌ها','پروژه‌ها، وظایف و همکاری‌های خود را مدیریت کنید.'],
  messages:['گپ‌ها','گفت‌وگوهای در دسترس حساب شما در این بخش نمایش داده می‌شوند.'],
  team:['پیدا کردن هم‌تیمی','برای همکاری، افراد و مهارت‌های مکمل را پیدا کنید.'],
  saved:['ذخیره‌شده‌ها','محتوا و فرصت‌های ذخیره‌شده خود را یکجا ببینید.'],
  notifications:['اعلان‌ها','به‌روزرسانی‌ها و هشدارهای مرتبط با حساب شما.'],
  profile:['پروفایل من','اطلاعات و تنظیمات حساب خود را مدیریت کنید.']
};
function Sidebar(){
 const [mobileOpen,setMobileOpen]=useState(false);
 const renderLinks=(items)=><nav>{items.map(([id,label,Icon])=><NavLink key={id} to={'/'+id} onClick={()=>setMobileOpen(false)} className={({isActive})=>'nav-link'+(isActive?' active':'')}><Icon size={17} strokeWidth={1.8}/><span>{label}</span>{id==='notifications'&&<i className="nav-dot"/>}</NavLink>)}</nav>;
 return <>
  <button className="mobile-menu-toggle" onClick={()=>setMobileOpen(!mobileOpen)} aria-label={mobileOpen?'بستن منو':'باز کردن منو'}>{mobileOpen?<X size={20}/>:<LayoutDashboard size={20}/>}</button>
  {mobileOpen&&<button className="sidebar-backdrop" onClick={()=>setMobileOpen(false)} aria-label="بستن منو"/>}
  <aside className={'sidebar'+(mobileOpen?' sidebar-open':'')}>
   <NavLink to="/home" className="brand" onClick={()=>setMobileOpen(false)}><span className="brand-mark"><Lightbulb size={22} strokeWidth={1.8}/></span><span><b>ایده‌آفرین</b><small>فضای خلق، همکاری و رشد</small></span></NavLink>
   <div className="nav-caption">فضای کاری</div>{renderLinks(primary)}
   <div className="nav-caption personal-caption">فضای شخصی</div>{renderLinks(personal)}
   <div className="sidebar-bottom">
    <div className="help-card"><span className="help-icon"><CircleHelp size={17}/></span><b>به راهنمایی نیاز داری؟</b><p>پاسخ پرسش‌ها و راهنمای استفاده از پلتفرم را پیدا کن.</p><button className="help-link">مرکز راهنما <ArrowLeft size={13}/></button></div>
    <div className="profile-mini"><span className="avatar">م</span><span><b>حساب کاربری</b><small>پنل یکپارچه اعضا</small></span><button className="more-button" aria-label="تنظیمات حساب"><Settings2 size={17}/></button></div>
   </div>
  </aside>
 </>;
}
function Header({title}){
 const [query,setQuery]=useState('');
 return <header className="topbar"><div className="crumb">فضای کار <ChevronLeft size={13}/><b>{title}</b></div><div className="top-actions"><label className="search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در پلتفرم..." /></label><button className="icon-button" aria-label="اعلان‌ها"><Bell size={18}/><i/></button><button className="avatar avatar-button" aria-label="پروفایل">م</button></div></header>;
}
function Home(){
 const stats=[['ایده‌های دنبال‌شده','۱۲',Lightbulb],['پروژه‌های فعال','۳',BriefcaseBusiness],['دوره‌های در حال یادگیری','۲',GraduationCap],['ارتباطات جدید','۸',Users]];
 return <>
  <section className="welcome"><div><span className="eyebrow">داشبورد شخصی</span><h1>خوش آمدی، به فضای ایده‌آفرین</h1><p>همه فعالیت‌ها و فرصت‌های مهمت را از یک نقطه دنبال کن.</p></div><NavLink to="/ideas" className="primary-button"><Lightbulb size={16}/> ثبت ایده جدید</NavLink></section>
  <section className="hero"><div className="hero-copy"><span className="hero-label"><span/> فضای رشد و همکاری</span><h2>ایده‌ها را به<br/><strong>اتفاق‌های واقعی</strong> تبدیل کن.</h2><p>اینجا می‌توانی ایده‌ها را توسعه بدهی، هم‌تیمی پیدا کنی و فرصت‌های تازه را دنبال کنی.</p><div className="hero-actions"><NavLink to="/ideas" className="primary-button">مشاهده ایده‌ها <ArrowLeft size={15}/></NavLink><NavLink to="/community" className="text-button">آشنایی با جامعه</NavLink></div></div><div className="hero-side"><div className="hero-side-top"><span className="hero-side-icon"><Compass size={21}/></span><span>مسیر بعدی تو</span></div><b>یک فرصت تازه پیدا کن</b><p>ایده‌ها و پروژه‌های در حال رشد را بررسی کن و جای خودت را در آن‌ها پیدا کن.</p><NavLink to="/investment" className="hero-side-link">دیدن فرصت‌ها <ArrowLeft size={14}/></NavLink><div className="hero-side-rule"/></div></section>
  <section className="stats">{stats.map(([label,value,Icon])=><article className="stat-card" key={label}><span className="stat-icon"><Icon size={18} strokeWidth={1.8}/></span><div><small>{label}</small><strong>{value}</strong></div><span className="stat-trend">+{value==='۱۲'?'۲':'۱'} این ماه</span></article>)}</section>
  <section className="section-title"><div><h2>دسترسی سریع</h2><p>برای ادامه فعالیت، یکی از بخش‌ها را انتخاب کن.</p></div><span className="section-note"><ShieldCheck size={14}/> فضای یکپارچه و امن</span></section>
  <section className="quick-grid">{primary.slice(1).map(([id,label,Icon])=><NavLink to={'/'+id} className="quick-card" key={id}><span className="quick-icon"><Icon size={19} strokeWidth={1.8}/></span><span className="quick-card-copy"><b>{label}</b><small>مشاهده بخش</small></span><ArrowLeft className="quick-arrow" size={16}/></NavLink>)}</section>
 </>;
}
function GenericPage({page}){
 const [filter,setFilter]=useState('همه');
 return <><section className="page-intro"><span className="eyebrow">فضای یکپارچه اعضا</span><h1>{page[0]}</h1><p>{page[1]}</p></section><section className="content-toolbar"><div className="filter-pills">{['همه','جدیدترین','دنبال‌شده‌ها'].map(x=><button key={x} onClick={()=>setFilter(x)} className={filter===x?'selected':''}>{x}</button>)}</div><button className="secondary-button"><Settings2 size={15}/> تنظیم نمایش</button></section><section className="empty-state"><span className="empty-icon"><Sparkles size={22}/></span><h2>این بخش در حال آماده‌سازی است</h2><p>ساختار رابط این بخش آماده شده است. امکانات عملیاتی و اتصال امن به بک‌اند در مرحله انتقال همین بخش تکمیل می‌شود.</p></section></>;
}
function App(){
 const location=useLocation();
 const key=location.pathname.replace('/','')||'home';
 const page=pageInfo[key]||pageInfo.home;
 return <div className="app-shell"><Sidebar/><main className="main"><Header title={page[0]}/><div className="page-content"><Routes><Route path="/" element={<Navigate to="/home" replace/>}/><Route path="/home" element={<Home/>}/>{Object.entries(pageInfo).filter(([id])=>id!=='home').map(([id,info])=><Route key={id} path={'/'+id} element={<GenericPage page={info}/>}/>) }<Route path="*" element={<Navigate to="/home" replace/>}/></Routes></div><footer><span>© ایده‌آفرین</span><span>ساخته‌شده برای خلق فرصت‌های بهتر</span></footer></main></div>;
}
export default App;
