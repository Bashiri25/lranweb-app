import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useMemo, useState } from 'react';

const primary = [
  ['home','نمای کلی','⌂'],['ideas','کشف ایده‌ها','✳'],['community','جامعه و شبکه‌سازی','◎'],
  ['experts','متخصصان و خدمات','◇'],['market','بازار محصولات','▦'],['investment','سرمایه‌گذاری','↗'],
  ['learning','مرکز آموزش','▤'],['events','رویدادها و وبینارها','◷']
];
const personal = [
  ['workspace','فضای پروژه‌ها','▧'],['messages','گپ‌ها','◌'],['team','پیدا کردن هم‌تیمی','♧'],
  ['saved','ذخیره‌شده‌ها','♡'],['notifications','اعلان‌ها','♢'],['profile','پروفایل من','○']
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
  return <aside className="sidebar">
    <NavLink to="/home" className="brand"><span className="brand-mark">✦</span><span><b>ایده‌آفرین</b><small>فضای خلق، همکاری و رشد</small></span></NavLink>
    <div className="nav-caption">فضای کاری</div>
    <nav>{primary.map(([id,label,icon])=><NavLink key={id} to={'/'+id} className={({isActive})=>'nav-link'+(isActive?' active':'')}><span className="nav-icon">{icon}</span>{label}</NavLink>)}</nav>
    <div className="nav-caption personal-caption">فضای شخصی</div>
    <nav>{personal.map(([id,label,icon])=><NavLink key={id} to={'/'+id} className={({isActive})=>'nav-link'+(isActive?' active':'')}><span className="nav-icon">{icon}</span>{label}{id==='notifications'&&<i className="nav-dot"/>}</NavLink>)}</nav>
    <div className="sidebar-bottom"><div className="help-card"><span>✧</span><b>ایده‌ای در ذهن داری؟</b><p>آن را با جامعه به اشتراک بگذار و همکار پیدا کن.</p><NavLink to="/ideas" className="small-primary">ثبت ایده جدید</NavLink></div><div className="profile-mini"><span className="avatar">م</span><span><b>حساب کاربری</b><small>پنل یکپارچه اعضا</small></span><span className="more">•••</span></div></div>
  </aside>;
}
function Header({title}){
 const [query,setQuery]=useState('');
 return <header className="topbar"><div className="crumb">پلتفرم <span>/</span> <b>{title}</b></div><div className="top-actions"><label className="search"><span>⌕</span><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در پلتفرم..." /></label><button className="icon-button" aria-label="اعلان‌ها">♢<i/></button><button className="avatar avatar-button" aria-label="پروفایل">م</button></div></header>;
}
function Home(){
 const stats=[['ایده‌های دنبال‌شده','۱۲','✳'],['پروژه‌های فعال','۳','▧'],['دوره‌های در حال یادگیری','۲','▤'],['ارتباطات جدید','۸','◎']];
 return <><section className="welcome"><div><span className="eyebrow">فضای یکپارچه نوآوری</span><h1>به ایده‌آفرین خوش آمدی</h1><p>ایده‌ها را به همکاری، فرصت و تجربه‌های ارزشمند تبدیل کن.</p></div><NavLink to="/ideas" className="primary-button">＋ ثبت ایده جدید</NavLink></section>
 <section className="hero"><div><span className="hero-label">یک قدم تا شروع همکاری</span><h2>ایده خوب، با آدم‌های درست<br/><em>به نتیجه می‌رسد.</em></h2><p>ایده‌ها را کشف کن، تیم بساز، مهارت یاد بگیر و فرصت‌های تازه را دنبال کن.</p><div className="hero-actions"><NavLink to="/ideas" className="primary-button">کشف ایده‌ها</NavLink><NavLink to="/community" className="secondary-button">ورود به جامعه</NavLink></div></div><div className="hero-illustration"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="idea-symbol">✦</div><span className="float-chip chip-one">ایده‌پردازی</span><span className="float-chip chip-two">همکاری</span><span className="float-chip chip-three">رشد</span></div></section>
 <section className="stats">{stats.map(([label,value,icon])=><article className="stat-card" key={label}><span>{icon}</span><small>{label}</small><strong>{value}</strong></article>)}</section>
 <section className="section-title"><div><h2>از کجا شروع کنیم؟</h2><p>بخش موردنظرت را انتخاب کن و ادامه بده.</p></div></section>
 <section className="quick-grid">{primary.slice(1).map(([id,label,icon])=><NavLink to={'/'+id} className="quick-card" key={id}><span>{icon}</span><b>{label}</b><small>مشاهده و بررسی</small><i>←</i></NavLink>)}</section>
 </>;
}
function GenericPage({page}){
 const [filter,setFilter]=useState('همه');
 return <><section className="page-intro"><span className="eyebrow">فضای یکپارچه اعضا</span><h1>{page[0]}</h1><p>{page[1]}</p></section><section className="content-toolbar"><div className="filter-pills">{['همه','جدیدترین','دنبال‌شده‌ها'].map(x=><button key={x} onClick={()=>setFilter(x)} className={filter===x?'selected':''}>{x}</button>)}</div><button className="secondary-button">＋ ایجاد مورد جدید</button></section><section className="empty-state"><span>✧</span><h2>این بخش در حال آماده‌سازی است</h2><p>ساختار React این صفحه ایجاد شده؛ قابلیت‌ها و اتصال امن به بک‌اند در مرحله مهاجرت همین بخش تکمیل می‌شود.</p></section></>;
}
function App(){
 const location=useLocation();
 const key=location.pathname.replace('/','')||'home';
 const page=pageInfo[key]||pageInfo.home;
 const title=page[0];
 return <div className="app-shell"><Sidebar/><main className="main"><Header title={title}/><div className="page-content"><Routes><Route path="/" element={<Navigate to="/home" replace/>}/><Route path="/home" element={<Home/>}/>{Object.entries(pageInfo).filter(([id])=>id!=='home').map(([id,info])=><Route key={id} path={'/'+id} element={<GenericPage page={info}/>}/>) }<Route path="*" element={<Navigate to="/home" replace/>}/></Routes></div><footer>© ایده‌آفرین · فضای خلق، همکاری و رشد</footer></main></div>;
}
export default App;
