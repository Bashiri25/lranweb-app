import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useState } from 'react';
import {
  Activity, ArrowLeft, Bell, Bookmark, BriefcaseBusiness, Building2, CalendarDays,
  ChevronLeft, CircleHelp, Compass, GraduationCap, LayoutDashboard, Lightbulb,
  MessageCircle, Search, Settings2, ShieldCheck, ShoppingBag, Sparkles, Users,
  WalletCards, X, Filter, Grid2X2, List, ArrowUpDown, Store, PackageSearch, BadgeCheck, CircleDollarSign, FileText, Info, ChevronDown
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
  stores:['فروشگاه‌ها','فروشگاه‌های فعال و تأییدشده پلتفرم را بررسی کنید.'],
  product:['مقایسه محصول','مشخصات محصول و عرضه‌های فروشندگان را در یک صفحه بررسی کنید.'],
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

function MarketplacePage(){
 const [section,setSection]=useState('محصولات');
 const [category,setCategory]=useState('همه دسته‌ها');
 const [query,setQuery]=useState('');
 const [sort,setSort]=useState('مرتبط‌ترین');
 const [filtersOpen,setFiltersOpen]=useState(false);
 const [view,setView]=useState('grid');
 const categories=['همه دسته‌ها','کالای دیجیتال','خانه و زندگی','مد و پوشاک','ابزار و تجهیزات','هنر و صنایع‌دستی'];
 return <div className="market-page">
  <section className="page-intro market-heading"><div><span className="eyebrow">بازار یکپارچه</span><h1>بازار محصولات و خدمات</h1><p>محصولات، فروشگاه‌ها و خدمات را در یک فضای قابل مقایسه پیدا کن.</p></div><div className="market-trust"><ShieldCheck size={17}/><span>عرضه‌کنندگان پس از بررسی فعال می‌شوند</span></div></section>
  <div className="market-tabs">{['محصولات','فروشگاه‌ها','خدمات'].map(item=><button key={item} className={section===item?'active':''} onClick={()=>setSection(item)}>{item==='محصولات'?<PackageSearch size={16}/>:item==='فروشگاه‌ها'?<Store size={16}/>:<BriefcaseBusiness size={16}/>} {item}</button>)}</div>
  <div className="market-shortcuts"><NavLink to="/stores"><Store size={14}/> مشاهده فهرست فروشگاه‌ها</NavLink><NavLink to="/product"><PackageSearch size={14}/> نمونه ساختار مقایسه محصول</NavLink></div>
  <section className="market-search-panel"><label className="market-search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder={section==='محصولات'?'نام محصول، برند یا مدل را جست‌وجو کن':section==='فروشگاه‌ها'?'نام فروشگاه را جست‌وجو کن':'نام خدمت یا تخصص را جست‌وجو کن'}/>{query&&<button onClick={()=>setQuery('')} aria-label="پاک کردن جست‌وجو"><X size={15}/></button>}</label><button className={'secondary-button filter-trigger'+(filtersOpen?' is-open':'')} onClick={()=>setFiltersOpen(!filtersOpen)}><Filter size={15}/> فیلترها <ChevronDown size={14}/></button></section>
  <section className="market-controls"><div className="category-pills">{categories.map(item=><button key={item} onClick={()=>setCategory(item)} className={category===item?'selected':''}>{item}</button>)}</div><div className="market-view-controls"><label className="sort-control"><ArrowUpDown size={14}/><select value={sort} onChange={e=>setSort(e.target.value)}><option>مرتبط‌ترین</option><option>جدیدترین</option><option>ارزان‌ترین</option><option>گران‌ترین</option></select></label><div className="view-switch"><button aria-label="نمای شبکه‌ای" className={view==='grid'?'active':''} onClick={()=>setView('grid')}><Grid2X2 size={15}/></button><button aria-label="نمای فهرستی" className={view==='list'?'active':''} onClick={()=>setView('list')}><List size={16}/></button></div></div></section>
  {filtersOpen&&<section className="market-filter-panel"><div><b>محدوده قیمت</b><span>پس از اتصال داده‌های بازار قابل اعمال خواهد بود.</span></div><div><b>ویژگی‌های عرضه</b><span>موجود، دارای ضمانت، امکان ارسال و فروش عمده</span></div><div><b>اعتبار فروشگاه</b><span>فقط فروشگاه‌های تأییدشده یا دارای سابقه معتبر</span></div></section>}
  <section className="market-empty"><span className="market-empty-icon">{section==='محصولات'?<PackageSearch size={25}/>:section==='فروشگاه‌ها'?<Store size={25}/>:<BriefcaseBusiness size={25}/>}</span><h2>{query?'نتیجه‌ای برای نمایش وجود ندارد':'آماده‌سازی فهرست '+section}</h2><p>{query?'جست‌وجو و فیلترها پس از اتصال به سرویس بازار روی داده‌های واقعی اعمال می‌شوند.':'برای جلوگیری از نمایش اطلاعات ساختگی، تا اتصال API هیچ محصول، فروشگاه یا قیمت نمونه‌ای نمایش داده نمی‌شود.'}</p><div className="market-empty-note"><Info size={15}/> اطلاعات قیمت، موجودی و اعتبار فقط از داده‌های تأییدشده نمایش داده خواهند شد.</div></section>
 </div>;
}

function StoreDirectoryPage(){
 const [term,setTerm]=useState('');
 const [status,setStatus]=useState('همه فروشگاه‌ها');
 const [sort,setSort]=useState('پیشنهادی');
 return <div className="store-directory">
  <section className="page-intro market-heading"><div><span className="eyebrow">بازار فروشندگان</span><h1>فروشگاه‌ها</h1><p>فروشگاه‌ها را بر اساس نام، دسته فعالیت و وضعیت تأیید بررسی کن.</p></div><span className="investment-heading-icon"><Store size={23}/></span></section>
  <div className="store-tools"><label className="market-search"><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="جست‌وجوی نام یا شناسه فروشگاه"/></label><label className="sort-control"><ArrowUpDown size={14}/><select value={sort} onChange={e=>setSort(e.target.value)}><option>پیشنهادی</option><option>تازه‌ترین</option><option>بالاترین اعتبار</option></select></label></div>
  <div className="store-status-tabs">{['همه فروشگاه‌ها','تأییدشده‌ها','فروشگاه‌های جدید'].map(x=><button key={x} className={status===x?'selected':''} onClick={()=>setStatus(x)}>{x}</button>)}</div>
  <section className="store-empty"><span className="store-empty-icon"><Store size={26}/></span><h2>{term?'فروشگاهی با این مشخصات پیدا نشد':'هنوز فروشگاه فعالی برای نمایش وجود ندارد'}</h2><p>فهرست فروشگاه‌ها پس از اتصال سرویس بازار و تأیید وضعیت انتشار از اطلاعات واقعی پُر می‌شود. اطلاعات هویتی مالک فروشگاه عمومی نخواهد بود.</p><div className="store-privacy"><ShieldCheck size={15}/> فقط نام عمومی، شناسه و اطلاعاتی که فروشگاه مجاز کرده نمایش داده می‌شود.</div><NavLink to="/market" className="secondary-button"><ShoppingBag size={15}/> بازگشت به بازار محصولات</NavLink></section>
 </div>;
}
function ProductComparisonPage(){
 const [offerSort,setOfferSort]=useState('قیمت نهایی');
 const [tab,setTab]=useState('عرضه‌های فروشندگان');
 return <div className="product-detail-page">
  <div className="product-breadcrumb"><NavLink to="/market">بازار محصولات</NavLink><ChevronLeft size={13}/><span>صفحه محصول</span></div>
  <section className="product-detail-top">
   <div className="product-gallery-empty"><span><PackageSearch size={32}/></span><b>تصاویر محصول پس از ثبت کالا نمایش داده می‌شوند</b></div>
   <div className="product-summary"><span className="eyebrow">جزئیات محصول</span><h1>صفحه مقایسه و بررسی محصول</h1><p>در این صفحه مشخصات یک محصول اصلی از عرضه‌های فروشندگان جدا نگهداری می‌شود؛ هر فروشگاه قیمت، موجودی، ضمانت و شرایط ارسال مستقل دارد.</p><div className="product-facts"><div><small>شناسه محصول</small><b>پس از انتخاب محصول</b></div><div><small>وضعیت موجودی</small><b>نیازمند داده معتبر</b></div><div><small>امتیاز محصول</small><b>پس از ثبت نظر خریداران</b></div></div><div className="product-actions"><button className="secondary-button"><Bookmark size={15}/> ذخیره محصول</button><button className="secondary-button"><ShieldCheck size={15}/> گزارش مشکل</button></div></div>
  </section>
  <section className="product-tabs">{['عرضه‌های فروشندگان','مشخصات فنی','نظرات خریداران','پرسش و پاسخ'].map(x=><button key={x} className={tab===x?'active':''} onClick={()=>setTab(x)}>{x}</button>)}</section>
  <section className="seller-offers">
   <div className="seller-offers-head"><div><h2>{tab}</h2><p>قیمت و شرایط هر عرضه جداگانه بررسی می‌شود.</p></div><label className="sort-control"><ArrowUpDown size={14}/><select value={offerSort} onChange={e=>setOfferSort(e.target.value)}><option>قیمت نهایی</option><option>قیمت کالا</option><option>اعتبار فروشگاه</option><option>زمان ارسال</option></select></label></div>
   <div className="offer-empty"><Store size={23}/><b>عرضه معتبری برای مقایسه ثبت نشده است</b><span>پس از ثبت و تأیید عرضه فروشندگان، قیمت کالا، هزینه ارسال، موجودی، ضمانت و اعتبار فروشگاه در این جدول قابل مقایسه خواهد بود.</span></div>
  </section>
  <section className="comparison-rules"><div><ShieldCheck size={17}/><b>مقایسه منصفانه</b><p>قیمت نهایی با هزینه ارسال قابل محاسبه نمایش داده می‌شود. عرضه ناموجود یا تعلیق‌شده در پیشنهاد خرید قرار نمی‌گیرد.</p></div><div><BadgeCheck size={17}/><b>نظر خریدار واقعی</b><p>ثبت نظر خرید فقط برای سفارش معتبر و تحویل‌شده فعال می‌شود؛ امتیاز فروشگاه از امتیاز محصول جداست.</p></div></section>
 </div>;
}
\nfunction InvestmentPage(){
 const [kind,setKind]=useState('همه روش‌ها');
 const methods=[
  {name:'سرمایه‌گذاری خرد',desc:'مشارکت با مبالغ پایین‌تر، در چارچوب حداقل و حداکثر مجاز هر فرصت.',icon:CircleDollarSign},
  {name:'سرمایه‌گذاری عمده',desc:'بررسی فرصت‌های بزرگ‌تر با ارزیابی دقیق‌تر، مدارک و شرایط قراردادی.',icon:BriefcaseBusiness},
  {name:'مشارکت در سود',desc:'دریافت سهم قراردادی از سود واقعی و قابل تقسیم؛ نه سود تضمین‌شده.',icon:Activity},
  {name:'تأمین مالی',desc:'تأمین منابع برای یک پروژه با تعهدات بازپرداخت و شرایط مشخص.',icon:WalletCards}
 ];
 const visible=kind==='همه روش‌ها'?methods:methods.filter(m=>m.name===kind);
 return <div className="investment-page">
  <section className="page-intro investment-heading"><div><span className="eyebrow">مرکز فرصت‌ها</span><h1>سرمایه‌گذاری و مشارکت</h1><p>روش‌ها و شرایط مشارکت را بشناس و پیش از هر تصمیم، اسناد و ریسک‌ها را بررسی کن.</p></div><span className="investment-heading-icon"><WalletCards size={24}/></span></section>
  <section className="investment-notice"><Info size={18}/><div><b>شفافیت پیش از سرمایه‌گذاری</b><p>هیچ فرصت یا مبلغی در این صفحه به‌عنوان پیشنهاد فعال نمایش داده نمی‌شود. دریافت سرمایه تنها پس از بررسی، احراز شرایط و اخذ مجوزهای قانونی لازم امکان‌پذیر است.</p></div></section>
  <section className="section-title investment-section-title"><div><h2>روش‌های مشارکت</h2><p>هر روش، قرارداد و ریسک متفاوتی دارد.</p></div></section>
  <div className="investment-filters">{['همه روش‌ها',...methods.map(m=>m.name)].map(item=><button key={item} className={kind===item?'selected':''} onClick={()=>setKind(item)}>{item}</button>)}</div>
  <section className="investment-method-grid">{visible.map(({name,desc,icon:Icon})=><article className="investment-method-card" key={name}><span className="investment-method-icon"><Icon size={20}/></span><h3>{name}</h3><p>{desc}</p><span className="method-foot"><FileText size={14}/> نیازمند قرارداد و بررسی شرایط</span></article>)}</section>
  <section className="investment-process"><div className="section-title"><div><h2>مسیر بررسی یک فرصت</h2><p>مراحل اصلی پیش از هرگونه پرداخت یا تعهد.</p></div></div><div className="process-steps"><div><i>۱</i><b>بررسی پروژه</b><span>هویت، تیم، مدارک و برنامه مصرف منابع</span></div><div><i>۲</i><b>مطالعه قرارداد</b><span>حقوق، تعهدات، ریسک‌ها و شرایط خروج</span></div><div><i>۳</i><b>پرداخت مجاز</b><span>فقط از مسیر قانونی و تأییدشده</span></div><div><i>۴</i><b>گزارش و پیگیری</b><span>گزارش عملکرد و وضعیت تعهدات</span></div></div></section>
  <section className="investment-empty"><BadgeCheck size={19}/><div><b>فرصت تأییدشده‌ای برای نمایش ثبت نشده است</b><p>وقتی فرصت‌ها بررسی و مجاز شوند، جزئیات و اسناد آن‌ها در همین بخش نمایش داده می‌شود.</p></div></section>
 </div>;
}

function GenericPage({page}){
 const [filter,setFilter]=useState('همه');
 return <><section className="page-intro"><span className="eyebrow">فضای یکپارچه اعضا</span><h1>{page[0]}</h1><p>{page[1]}</p></section><section className="content-toolbar"><div className="filter-pills">{['همه','جدیدترین','دنبال‌شده‌ها'].map(x=><button key={x} onClick={()=>setFilter(x)} className={filter===x?'selected':''}>{x}</button>)}</div><button className="secondary-button"><Settings2 size={15}/> تنظیم نمایش</button></section><section className="empty-state"><span className="empty-icon"><Sparkles size={22}/></span><h2>این بخش در حال آماده‌سازی است</h2><p>ساختار رابط این بخش آماده شده است. امکانات عملیاتی و اتصال امن به بک‌اند در مرحله انتقال همین بخش تکمیل می‌شود.</p></section></>;
}
function App(){
 const location=useLocation();
 const key=location.pathname.replace('/','')||'home';
 const page=pageInfo[key]||pageInfo.home;
 return <div className="app-shell"><Sidebar/><main className="main"><Header title={page[0]}/><div className="page-content"><Routes><Route path="/" element={<Navigate to="/home" replace/>}/><Route path="/home" element={<Home/>}/><Route path="/market" element={<MarketplacePage/>}/><Route path="/stores" element={<StoreDirectoryPage/>}/><Route path="/product" element={<ProductComparisonPage/>}/><Route path="/investment" element={<InvestmentPage/>}/>{Object.entries(pageInfo).filter(([id])=>!["home","market","investment"].includes(id)).map(([id,info])=><Route key={id} path={"/"+id} element={<GenericPage page={info}/>}/>) }<Route path="*" element={<Navigate to="/home" replace/>}/></Routes></div><footer><span>© ایده‌آفرین</span><span>ساخته‌شده برای خلق فرصت‌های بهتر</span></footer></main></div>;
}
export default App;
