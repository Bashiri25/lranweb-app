import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useState } from 'react';
import {
  Activity, ArrowLeft, Bell, Bookmark, BriefcaseBusiness, Building2, CalendarDays,
  ChevronLeft, CircleHelp, Compass, GraduationCap, LayoutDashboard, Lightbulb,
  MessageCircle, Search, Settings2, ShieldCheck, ShoppingBag, Sparkles, Users,
  WalletCards, X, Filter, Grid2X2, List, ArrowUpDown, Store, PackageSearch, BadgeCheck, CircleDollarSign, FileText, Info, ChevronDown, Plus, UsersRound, KeyRound, Boxes, ClipboardList, UserPlus, LockKeyhole, ArrowLeftRight, Building,
  Send, Paperclip, Smile, Mic, MoreVertical, Phone, Video, CheckCheck, Check, Pin, MessageSquarePlus, Image as ImageIcon, SearchX, PanelRightClose, PanelRightOpen, Users2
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
  ['notifications','اعلان‌ها',Bell],['my-stores','فروشگاه‌های من',Store],['profile','پروفایل من',Activity]
];
const pageInfo = {
  home:['نمای کلی','نمایی یکپارچه از فعالیت‌ها و فرصت‌های پیش روی شما.'],
  ideas:['کشف ایده‌ها','ایده‌های تازه را ببینید، بررسی کنید و در شکل‌گیری آن‌ها مشارکت کنید.'],
  community:['جامعه و شبکه‌سازی','با اعضا ارتباط بگیرید و گفت‌وگوهای تخصصی را دنبال کنید.'],
  experts:['متخصصان و خدمات','متخصصان و خدمات متناسب با نیاز پروژه‌تان را پیدا کنید.'],
  market:['بازار محصولات','محصولات و عرضه‌های فروشگاه‌های مختلف را بررسی و مقایسه کنید.'],
  stores:['فروشگاه‌ها','فروشگاه‌های فعال و تأییدشده پلتفرم را بررسی کنید.'],
  'my-stores':['فروشگاه‌های من','همه فروشگاه‌هایی که مالک یا مدیر مجاز آن‌ها هستید را از همین پنل مدیریت کنید.'],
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
\n
function MyStoresPage(){
 const [activeTab,setActiveTab]=useState('نمای کلی');
 const [showCreate,setShowCreate]=useState(false);
 const [storeName,setStoreName]=useState('');
 const [storeType,setStoreType]=useState('شخص حقیقی');
 const [storeSlug,setStoreSlug]=useState('');
 const [notice,setNotice]=useState('');
 const [draft,setDraft]=useState(null);
 const [memberEmail,setMemberEmail]=useState('');
 const [memberPermission,setMemberPermission]=useState('مدیریت محصولات');
 const [memberPreview,setMemberPreview]=useState(null);
 const [productName,setProductName]=useState('');
 const [productPreview,setProductPreview]=useState('');
 const [ownerTarget,setOwnerTarget]=useState('');
 const tabs=['نمای کلی','اطلاعات فروشگاه','محصولات','موجودی','اعضای فروشگاه','مجوزها','انتقال مالکیت'];
 const createDraft=(e)=>{e.preventDefault();if(!storeName.trim()||!storeSlug.trim())return;setDraft({name:storeName.trim(),slug:storeSlug.trim().toLowerCase().replace(/[^a-z0-9-]/g,'-'),type:storeType});setShowCreate(false);setNotice('پیش‌نویس محلی ساخته شد؛ هنوز در سرور ذخیره نشده است.');};
 const addMember=(e)=>{e.preventDefault();if(memberEmail.trim())setMemberPreview({email:memberEmail.trim(),permission:memberPermission});};
 return <div className="my-stores-page">
  <section className="page-intro store-manager-heading"><div><span className="eyebrow">مدیریت کسب‌وکار</span><h1>فروشگاه‌های من</h1><p>از همین پنل، فروشگاه‌ها، محصولات، موجودی و دسترسی همکارانت را مدیریت کن.</p></div><button className="primary-button" onClick={()=>{setShowCreate(!showCreate);setNotice('');}}><Plus size={16}/> ایجاد فروشگاه</button></section>
  {notice&&<div className="local-preview-notice"><Info size={15}/>{notice}</div>}
  {showCreate&&<form className="create-store-panel" onSubmit={createDraft}><div className="panel-title"><div><h2>ایجاد فروشگاه جدید</h2><p>هر عضو می‌تواند بیش از یک فروشگاه داشته باشد.</p></div><button type="button" className="icon-button" onClick={()=>setShowCreate(false)} aria-label="بستن"><X size={16}/></button></div><div className="store-form-grid"><label>نام عمومی فروشگاه<input required value={storeName} onChange={e=>setStoreName(e.target.value)} placeholder="مثلاً فروشگاه من"/></label><label>نوع مالکیت<select value={storeType} onChange={e=>setStoreType(e.target.value)}><option>شخص حقیقی</option><option>شخص حقوقی</option></select></label><label>شناسه پیشنهادی انگلیسی<input required value={storeSlug} onChange={e=>setStoreSlug(e.target.value)} placeholder="my-store" dir="ltr"/></label></div><div className="form-footnote"><ShieldCheck size={14}/> اطلاعات هویتی مالک عمومی نمی‌شود. فعال‌سازی فروشگاه منوط به تکمیل مدارک و بررسی پلتفرم است.</div><div className="form-actions"><button className="primary-button" type="submit">ساخت پیش‌نویس</button><button className="secondary-button" type="button" onClick={()=>setShowCreate(false)}>انصراف</button></div></form>}
  <section className="store-manager-summary"><article><span><Store size={17}/></span><div><small>فروشگاه‌های شما</small><b>{draft?'۱ پیش‌نویس محلی':'۰ فروشگاه متصل'}</b></div></article><article><span><PackageSearch size={17}/></span><div><small>محصولات ثبت‌شده</small><b>داده‌ای دریافت نشده</b></div></article><article><span><UsersRound size={17}/></span><div><small>اعضای دارای دسترسی</small><b>داده‌ای دریافت نشده</b></div></article></section>
  {draft&&<section className="store-draft-card"><div className="store-draft-symbol"><Store size={21}/></div><div className="store-draft-copy"><b>{draft.name}</b><span dir="ltr">/{draft.slug}</span><small>{draft.type} · پیش‌نویس محلی، ذخیره‌نشده در سرور</small></div><span className="draft-status">پیش‌نویس</span></section>}
  <section className="store-manager-layout"><aside className="store-manager-nav">{tabs.map((tab,i)=>{const icons=[LayoutDashboard,Building,PackageSearch,Boxes,UsersRound,KeyRound,ArrowLeftRight];const Icon=icons[i];return <button key={tab} onClick={()=>setActiveTab(tab)} className={activeTab===tab?'active':''}><Icon size={16}/>{tab}<ChevronLeft size={14}/></button>})}</aside>
   <div className="store-manager-content">
    {activeTab==='نمای کلی'&&<><div className="panel-title"><div><h2>مرکز مدیریت فروشگاه</h2><p>وضعیت و ابزارهای اصلی کسب‌وکار در یک نگاه.</p></div></div><div className="store-tools-grid"><button onClick={()=>setActiveTab('اطلاعات فروشگاه')}><Building size={19}/><b>اطلاعات فروشگاه</b><span>نام، شناسه، معرفی و تنظیمات عمومی</span></button><button onClick={()=>setActiveTab('محصولات')}><PackageSearch size={19}/><b>مدیریت محصولات</b><span>ثبت، ویرایش و وضعیت انتشار کالاها</span></button><button onClick={()=>setActiveTab('موجودی')}><Boxes size={19}/><b>انبار و موجودی</b><span>تنوع کالا و گردش موجودی</span></button><button onClick={()=>setActiveTab('اعضای فروشگاه')}><UserPlus size={19}/><b>اعضای فروشگاه</b><span>دعوت همکار و تعیین دسترسی</span></button><button onClick={()=>setActiveTab('مجوزها')}><KeyRound size={19}/><b>مجوزهای دسترسی</b><span>اصل حداقل دسترسی برای هر عضو</span></button><button onClick={()=>setActiveTab('انتقال مالکیت')}><ArrowLeftRight size={19}/><b>انتقال مالکیت</b><span>فرایند امن و قابل پیگیری انتقال</span></button></div><div className="manager-security-note"><LockKeyhole size={17}/><div><b>دسترسی‌ها در سمت سرور کنترل می‌شوند</b><p>مخفی‌کردن دکمه‌ها به‌تنهایی امنیت ایجاد نمی‌کند. هر عملیات باید با بررسی مالکیت و مجوز همان فروشگاه در بک‌اند تأیید شود.</p></div></div></>}
    {activeTab==='اطلاعات فروشگاه'&&<><div className="panel-title"><div><h2>اطلاعات و هویت عمومی فروشگاه</h2><p>اطلاعات نمایشی را از مدارک هویتی مالک جدا نگه می‌داریم.</p></div></div><div className="manager-info-grid"><div><small>نام و شناسه عمومی</small><b>پس از انتخاب فروشگاه</b></div><div><small>نوع مالکیت</small><b>حقیقی یا حقوقی</b></div><div><small>وضعیت بررسی</small><b>پیش‌نویس / در انتظار بررسی / فعال</b></div><div><small>نشانی عمومی</small><b>دامنه یکتای فروشگاه</b></div></div><p className="manager-muted">ویرایش اطلاعات فقط برای مالک یا عضو دارای مجوز مربوطه فعال خواهد شد.</p></>}
    {activeTab==='محصولات'&&<><div className="panel-title"><div><h2>محصولات فروشگاه</h2><p>محصول پایه از عرضه و قیمت فروشگاه جداست.</p></div></div><form className="inline-create-form" onSubmit={e=>{e.preventDefault();setProductPreview(productName.trim());}}><input value={productName} onChange={e=>setProductName(e.target.value)} placeholder="عنوان محصول برای پیش‌نویس محلی"/><button className="primary-button" type="submit"><Plus size={15}/> افزودن پیش‌نویس</button></form>{productPreview&&<div className="local-item-preview"><PackageSearch size={16}/><span>{productPreview}</span><small>پیش‌نویس محلی؛ هنوز ثبت نشده</small></div>}<div className="manager-empty"><PackageSearch size={22}/><b>فهرست محصولات از سرور دریافت نشده است</b><span>پس از اتصال API، وضعیت بررسی، تنوع، قیمت، عرضه و انتشار در این بخش مدیریت می‌شود.</span></div></>}
    {activeTab==='موجودی'&&<><div className="panel-title"><div><h2>موجودی و انبار</h2><p>موجودی هر تنوع محصول به‌صورت مستقل و تراکنشی نگهداری می‌شود.</p></div></div><div className="inventory-policy-grid"><div><b>رزرو اتمیک</b><span>جلوگیری از فروش بیش از موجودی در سفارش‌های هم‌زمان</span></div><div><b>گردش موجودی</b><span>ثبت علت، مقدار و مرجع هر افزایش یا کاهش</span></div><div><b>عدم موجودی منفی</b><span>اعتبارسنجی سمت سرور و قفل مناسب تراکنش</span></div></div><div className="manager-empty"><Boxes size={22}/><b>هنوز داده انبار متصل نیست</b><span>هیچ عدد موجودی ساختگی در این صفحه نمایش داده نمی‌شود.</span></div></>}
    {activeTab==='اعضای فروشگاه'&&<><div className="panel-title"><div><h2>اعضای فروشگاه</h2><p>همکاران فقط به همان فروشگاه و وظایف واگذارشده دسترسی خواهند داشت.</p></div></div><form className="inline-create-form" onSubmit={addMember}><input type="email" required value={memberEmail} onChange={e=>setMemberEmail(e.target.value)} placeholder="ایمیل یا شناسه حساب عضو"/><select value={memberPermission} onChange={e=>setMemberPermission(e.target.value)}><option>مدیریت محصولات</option><option>مدیریت سفارش‌ها</option><option>مدیریت موجودی</option><option>پشتیبانی مشتریان</option><option>مشاهده گزارش‌ها</option></select><button className="primary-button" type="submit"><UserPlus size={15}/> پیش‌نمایش دعوت</button></form>{memberPreview&&<div className="local-item-preview"><UsersRound size={16}/><span>{memberPreview.email}</span><small>{memberPreview.permission} · دعوت ارسال نشده</small></div>}<div className="manager-empty"><UsersRound size={22}/><b>عضوی از سرور بارگذاری نشده است</b><span>دعوت واقعی، پذیرش عضو و لغو دسترسی پس از اتصال بک‌اند فعال می‌شود.</span></div></>}
    {activeTab==='مجوزها'&&<><div className="panel-title"><div><h2>مدل مجوزهای فروشگاه</h2><p>سمت سازمانی به‌تنهایی مجوز دسترسی ایجاد نمی‌کند.</p></div></div><div className="permission-matrix"><div><b>مالک فروشگاه</b><span>مدیریت کامل همان فروشگاه، مشروط به کنترل‌های امنیتی</span></div><div><b>مدیر فروشگاه</b><span>فقط مجوزهای صریح واگذارشده</span></div><div><b>مدیر محصولات</b><span>محصول و عرضه؛ بدون دسترسی مالی</span></div><div><b>مسئول سفارش‌ها</b><span>سفارش و ارسال؛ بدون تغییر مالکیت</span></div><div><b>حسابدار</b><span>گزارش‌های مالی مجاز؛ بدون دسترسی به اسرار ورود</span></div><div><b>پشتیبان</b><span>پیگیری درخواست‌ها؛ بدون مشاهده اطلاعات حساس پرداخت</span></div></div><div className="manager-security-note"><ShieldCheck size={17}/><div><b>مجوزهای دقیق و محدود به منبع</b><p>کنترل دسترسی با RBAC و ABAC، بررسی tenant/store ID، ثبت audit غیرقابل‌دست‌کاری و بازبینی دوره‌ای اجرا می‌شود.</p></div></div></>}
    {activeTab==='انتقال مالکیت'&&<><div className="panel-title"><div><h2>درخواست انتقال مالکیت</h2><p>انتقال مالکیت عملیات حساس است و با تأیید ساده یک فرم انجام نمی‌شود.</p></div></div><form className="ownership-request" onSubmit={e=>{e.preventDefault();setNotice('اطلاعات انتقال فقط به‌صورت پیش‌نویس محلی ثبت شد؛ هیچ مالکیتی منتقل نشده است.');}}><label>شناسه حساب مالک جدید<input value={ownerTarget} onChange={e=>setOwnerTarget(e.target.value)} placeholder="شناسه حساب تأییدشده"/></label><div className="form-footnote"><LockKeyhole size={14}/> احراز هویت مجدد، بررسی حقوقی، تسویه تعهدات و تأیید مالک فعلی و پذیرش مالک جدید لازم است.</div><button className="secondary-button" type="submit" disabled={!ownerTarget.trim()}>ثبت پیش‌نویس درخواست انتقال</button></form><div className="manager-empty"><ClipboardList size={22}/><b>درخواست انتقالی ثبت نشده است</b><span>پس از اتصال بک‌اند، گردش تأیید، رد، لغو و تاریخچه انتقال فعال می‌شود.</span></div></>}
   </div>
  </section>
 </div>;
}

function InvestmentPage(){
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


const demoConversations = [
 {id:'c1',name:'تیم توسعه محصول',type:'گروه',avatar:'ت',color:'blue',online:true,unread:2,pinned:true,time:'۱۴:۳۲',preview:'نسخه جدید رابط کاربری آماده بررسی است',members:'۸ عضو',messages:[
  {id:1,from:'سارا احمدی',mine:false,text:'سلام به همه. نسخه جدید رابط کاربری آماده بررسی است.',time:'۱۴:۲۵'},
  {id:2,from:'من',mine:true,text:'عالیه، من بخش پیام‌رسان رو بررسی می‌کنم.',time:'۱۴:۲۷',read:true},
  {id:3,from:'علی رضایی',mine:false,text:'فقط لطفاً نمایش موبایل رو هم بررسی کنیم.',time:'۱۴:۳۰'},
  {id:4,from:'من',mine:true,text:'حتماً. نسخه موبایل هم در همین بازبینی بررسی می‌شه.',time:'۱۴:۳۲',read:true}
 ]},
 {id:'c2',name:'سارا احمدی',type:'خصوصی',avatar:'س',color:'rose',online:true,unread:0,pinned:true,time:'دیروز',preview:'ممنون، منتظر نتیجه بررسی هستم',members:'فعال در حال حاضر',messages:[
  {id:1,from:'سارا احمدی',mine:false,text:'سلام، فرصت کردی فایل‌ها رو ببینی؟',time:'۱۱:۰۸'},
  {id:2,from:'من',mine:true,text:'بله، دارم نکته‌ها رو جمع‌بندی می‌کنم.',time:'۱۱:۱۲',read:true},
  {id:3,from:'سارا احمدی',mine:false,text:'ممنون، منتظر نتیجه بررسی هستم.',time:'۱۱:۱۴'}
 ]},
 {id:'c3',name:'گروه کارآفرینان',type:'گروه',avatar:'ک',color:'amber',online:false,unread:0,pinned:false,time:'سه‌شنبه',preview:'برای جلسه هفته آینده هماهنگ کنیم',members:'۱۲۴ عضو',messages:[
  {id:1,from:'مهدی',mine:false,text:'برای جلسه هفته آینده هماهنگ کنیم.',time:'۱۷:۴۰'}
 ]},
 {id:'c4',name:'علی رضایی',type:'خصوصی',avatar:'ع',color:'green',online:false,unread:0,pinned:false,time:'شنبه',preview:'باشه، بررسی می‌کنم',members:'آخرین بازدید اخیراً',messages:[
  {id:1,from:'من',mine:true,text:'ممنون از پیگیریت.',time:'۰۹:۲۰',read:true},
  {id:2,from:'علی رضایی',mine:false,text:'باشه، بررسی می‌کنم.',time:'۰۹:۲۲'}
 ]}
];

function MessengerPage(){
 const [chats,setChats]=useState(demoConversations);
 const [activeId,setActiveId]=useState('c1');
 const [query,setQuery]=useState('');
 const [filter,setFilter]=useState('همه');
 const [draft,setDraft]=useState('');
 const [mobileChat,setMobileChat]=useState(false);
 const [details,setDetails]=useState(false);
 const [newChat,setNewChat]=useState(false);
 const [attachment,setAttachment]=useState(false);
 const [emojiOpen,setEmojiOpen]=useState(false);
 const active=chats.find(x=>x.id===activeId);
 const visible=chats.filter(x=>(filter==='همه'||(filter==='خوانده‌نشده'&&x.unread>0)||(filter==='گروه‌ها'&&x.type==='گروه'))&&x.name.includes(query.trim()));
 const send=()=>{
  const text=draft.trim(); if(!text||!active)return;
  setChats(prev=>prev.map(chat=>chat.id===activeId?{...chat,preview:text,time:'اکنون',messages:[...chat.messages,{id:Date.now(),from:'من',mine:true,text,time:'اکنون',read:false}]}:chat));
  setDraft('');
 };
 const chooseChat=(id)=>{setActiveId(id);setMobileChat(true);setChats(prev=>prev.map(x=>x.id===id?{...x,unread:0}:x));};
 return <div className={'messenger-shell'+(mobileChat?' mobile-chat-open':'')}>
  <aside className="messenger-list-pane">
   <div className="messenger-list-head"><div><span className="eyebrow">ارتباطات شما</span><h1>گپ‌ها</h1></div><button className="messenger-new-btn" onClick={()=>setNewChat(true)} title="گفت‌وگوی جدید"><MessageSquarePlus size={18}/></button></div>
   <label className="messenger-search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در گفتگوها..."/><kbd>⌘ K</kbd></label>
   <div className="messenger-filters">{['همه','خوانده‌نشده','گروه‌ها'].map(x=><button key={x} className={filter===x?'active':''} onClick={()=>setFilter(x)}>{x}</button>)}</div>
   <div className="messenger-chat-list">
    {visible.map(chat=><button key={chat.id} className={'messenger-chat-row'+(chat.id===activeId?' selected':'')} onClick={()=>chooseChat(chat.id)}>
     <span className={'messenger-avatar '+chat.color}>{chat.avatar}{chat.online&&<i/>}</span>
     <span className="messenger-chat-main"><span className="messenger-chat-title"><b>{chat.name}</b>{chat.pinned&&<Pin size={12}/>}</span><span className="messenger-chat-preview">{chat.type==='گروه'&&<small>{chat.messages[chat.messages.length-1]?.from==='من'?'شما':chat.messages[chat.messages.length-1]?.from+':'}</small>}{chat.preview}</span></span>
     <span className="messenger-chat-meta"><time>{chat.time}</time>{chat.unread>0&&<i>{chat.unread}</i>}</span>
    </button>)}
    {visible.length===0&&<div className="messenger-list-empty"><SearchX size={22}/><b>گفتگویی پیدا نشد</b><span>عبارت جست‌وجو یا فیلتر را تغییر بده.</span></div>}
   </div>
   <div className="messenger-list-foot"><span className="secure-dot"/> گفتگوهای خصوصی فقط برای اعضای مجاز قابل مشاهده‌اند.</div>
  </aside>
  <section className="messenger-chat-pane">
   {active?<><header className="messenger-chat-header">
    <button className="messenger-back" onClick={()=>setMobileChat(false)}><ArrowLeft size={18}/></button>
    <span className={'messenger-avatar '+active.color}>{active.avatar}{active.online&&<i/>}</span>
    <div className="messenger-chat-heading"><b>{active.name}</b><small>{active.type==='گروه'?active.members:active.online?'آنلاین':'آخرین بازدید اخیراً'}</small></div>
    <div className="messenger-header-actions"><button title="تماس صوتی"><Phone size={17}/></button><button title="تماس تصویری"><Video size={18}/></button><button title="جست‌وجو در گفتگو"><Search size={18}/></button><button title="اطلاعات گفتگو" onClick={()=>setDetails(!details)}><MoreVertical size={19}/></button></div>
   </header>
   <div className="messenger-context-strip"><LockKeyhole size={13}/> پیام‌ها و اطلاعات این گفتگو فقط برای اعضای مجاز نمایش داده می‌شود.</div>
   <div className="messenger-messages">
    <div className="messenger-day-divider"><span>امروز</span></div>
    {active.messages.map(msg=><div key={msg.id} className={'messenger-message-line'+(msg.mine?' mine':'')}>
     {!msg.mine&&active.type==='گروه'&&<span className="messenger-message-sender">{msg.from}</span>}
     <div className="messenger-bubble"><p>{msg.text}</p><span className="messenger-message-time">{msg.time}{msg.mine&&(msg.read?<CheckCheck size={14}/>:<Check size={14}/>)}</span></div>
    </div>)}
   </div>
   {attachment&&<div className="messenger-attachment-menu"><button onClick={()=>setAttachment(false)}><ImageIcon size={17}/> تصویر یا ویدئو</button><button onClick={()=>setAttachment(false)}><Paperclip size={17}/> سند و فایل</button><button onClick={()=>setAttachment(false)}><Mic size={17}/> پیام صوتی</button></div>}
   <form className="messenger-composer" onSubmit={e=>{e.preventDefault();send();}}>
    <button type="button" title="پیوست" onClick={()=>setAttachment(!attachment)}><Paperclip size={19}/></button>
    <input value={draft} onChange={e=>setDraft(e.target.value)} placeholder="پیامت را بنویس..."/>
    <button type="button" title="ایموجی" onClick={()=>setEmojiOpen(!emojiOpen)}><Smile size={19}/></button>
    {emojiOpen&&<div className="messenger-emoji-menu">{['😊','👍','❤️','🎉','🙏','🔥'].map(e=><button type="button" key={e} onClick={()=>{setDraft(x=>x+e);setEmojiOpen(false);}}>{e}</button>)}</div>}
    <button type="submit" className="messenger-send" disabled={!draft.trim()} title="ارسال پیام"><Send size={17}/></button>
   </form></>:<div className="messenger-no-chat"><MessageCircle size={34}/><b>یک گفتگو را انتخاب کن</b><span>برای شروع، یکی از گفتگوهای فهرست را باز کن.</span></div>}
  </section>
  {details&&active&&<aside className="messenger-details"><div className="messenger-details-head"><b>اطلاعات گفتگو</b><button onClick={()=>setDetails(false)}><X size={17}/></button></div><span className={'messenger-avatar large '+active.color}>{active.avatar}</span><b>{active.name}</b><small>{active.type==='گروه'?'گفتگوی گروهی':'گفتگوی خصوصی'}</small><div className="messenger-detail-stat"><Users2 size={16}/><span>{active.members}</span></div><div className="messenger-detail-option"><Pin size={15}/> پیام‌های سنجاق‌شده</div><div className="messenger-detail-option"><Search size={15}/> رسانه‌ها و فایل‌ها</div><div className="messenger-detail-option"><Bell size={15}/> تنظیم اعلان‌ها</div></aside>}
  {newChat&&<div className="messenger-modal-backdrop" onClick={()=>setNewChat(false)}><div className="messenger-new-modal" onClick={e=>e.stopPropagation()}><div><b>گفت‌وگوی جدید</b><button onClick={()=>setNewChat(false)}><X size={18}/></button></div><p>برای شروع گفت‌وگو، نام یا شناسه عضو را جست‌وجو کن.</p><label><Search size={16}/><input placeholder="جست‌وجوی اعضا..."/></label><span>فقط اعضایی نمایش داده می‌شوند که امکان شروع گفتگو با آن‌ها را داری.</span><button className="primary-button" onClick={()=>setNewChat(false)}>بستن</button></div></div>}
 </div>;
}

const sectionContent = {
 ideas:{icon:Lightbulb,tag:'ایده تا اجرا',title:'ایده‌ات را به اشتراک بگذار',body:'ایده‌ها را بررسی کن، بازخورد بگیر و افراد علاقه‌مند به همکاری را پیدا کن.',cards:[['ثبت و معرفی ایده','مسئله، راهکار و مسیر پیشنهادی خودت را روشن و ساختارمند معرفی کن.',Plus],['بازخورد و ارزیابی','نظرها و پیشنهادهای اعضا را برای بهترشدن ایده جمع‌آوری کن.',MessageCircle],['همکاری روی ایده','برای توسعه ایده، هم‌تیمی و تخصص مکمل پیدا کن.',Users ]],action:['پیدا کردن هم‌تیمی','/team']},
 community:{icon:Users,tag:'ارتباط و همکاری',title:'جامعه‌ای برای تبادل تجربه',body:'با اعضا آشنا شو، موضوعات موردعلاقه‌ات را دنبال کن و ارتباط حرفه‌ای بساز.',cards:[['گفت‌وگوهای تخصصی','در بحث‌های مرتبط با حوزه کاری و علاقه‌مندی‌ها مشارکت کن.',MessageCircle],['اعضای جامعه','افراد و تجربه‌های مرتبط را کشف کن.',Users],['ارتباط مستقیم','برای ادامه همکاری وارد گفت‌وگوی خصوصی شو.',Send]],action:['رفتن به گپ‌ها','/messages']},
 experts:{icon:BriefcaseBusiness,tag:'تخصص و خدمات',title:'تخصص مناسب را پیدا کن',body:'خدمات و مهارت‌ها را بر اساس نیاز واقعی پروژه بررسی کن؛ اطلاعات تأییدنشده به‌عنوان پیشنهاد قطعی نمایش داده نمی‌شود.',cards:[['جست‌وجوی تخصص','مهارت‌ها و حوزه‌های تخصصی موردنیاز را مشخص کن.',Search],['معرفی خدمات','خدمات و شرایط ارائه را در یک ساختار شفاف بررسی کن.',FileText],['ارتباط با متخصص','پیش از همکاری درباره محدوده کار و تعهدات گفت‌وگو کن.',MessageCircle]],action:['مشاهده بازار','/market']},
 learning:{icon:GraduationCap,tag:'یادگیری مستمر',title:'مسیر یادگیری خودت را بساز',body:'محتوای آموزشی، مهارت‌های موردنیاز و مسیر پیشرفت را در یک فضای منظم دنبال کن.',cards:[['مسیرهای آموزشی','یادگیری را بر اساس هدف و سطح فعلی سازمان‌دهی کن.',Compass],['پیشرفت یادگیری','وضعیت دوره‌ها و فعالیت‌های آموزشی را پیگیری کن.',Activity],['ارتباط با مدرس','پرسش‌ها و ابهام‌های آموزشی را در مسیر درست مطرح کن.',MessageCircle]],action:['کشف متخصصان','/experts']},
 events:{icon:CalendarDays,tag:'رویداد و تجربه',title:'در جریان رویدادهای مهم باش',body:'برنامه‌های تخصصی، نشست‌ها و وبینارها را پیدا کن و حضور خودت را مدیریت کن.',cards:[['تقویم رویدادها','برنامه‌ها و زمان‌بندی رویدادهای آینده را یکجا ببین.',CalendarDays],['ثبت‌نام و حضور','شرایط شرکت و ظرفیت هر برنامه را بررسی کن.',BadgeCheck],['پیگیری رویداد','اطلاعیه‌ها و تغییرات برنامه را دنبال کن.',Bell]],action:['مشاهده اعلان‌ها','/notifications']},
 workspace:{icon:Building2,tag:'مدیریت کار',title:'پروژه‌هایت را منظم پیش ببر',body:'کارها، اعضای همکار و مستندات پروژه را در فضای مشترک مدیریت کن.',cards:[['پروژه‌های من','پروژه‌های در دسترس و وضعیت هرکدام را مرور کن.',BriefcaseBusiness],['وظایف و پیگیری','مسئولیت‌ها، اولویت‌ها و مهلت‌ها را مشخص کن.',ClipboardList],['همکاری تیمی','اعضا و ارتباطات مرتبط با هر پروژه را سامان بده.',Users]],action:['پیدا کردن هم‌تیمی','/team']},
 team:{icon:Users,tag:'ساخت تیم',title:'هم‌تیمی مناسب خودت را پیدا کن',body:'برای هر پروژه به دنبال مهارت، تجربه و زمان همکاری متناسب باش؛ نه صرفاً یک عنوان شغلی.',cards:[['تعریف نیاز پروژه','مهارت‌ها و مسئولیت‌های موردنیاز را مشخص کن.',ClipboardList],['کشف افراد','افراد دارای مهارت‌های مکمل را پیدا کن.',Search],['شروع گفت‌وگو','برای آشنایی و هماهنگی اولیه پیام بده.',MessageCircle]],action:['شروع گفت‌وگو','/messages']},
 saved:{icon:Bookmark,tag:'دسترسی سریع',title:'چیزهای مهم را نگه دار',body:'محتوا، فرصت‌ها و صفحه‌هایی را که برایت مهم‌اند ذخیره کن تا بعداً سریع‌تر به آن‌ها برگردی.',cards:[['ایده‌های ذخیره‌شده','ایده‌های موردعلاقه را برای بررسی بعدی نگه دار.',Lightbulb],['فرصت‌های ذخیره‌شده','فرصت‌های همکاری و مشارکت را پیگیری کن.',Compass],['محصولات ذخیره‌شده','محصولات موردنظر را برای مقایسه بعدی نگه دار.',ShoppingBag]],action:['رفتن به بازار','/market']},
 notifications:{icon:Bell,tag:'به‌روزرسانی‌ها',title:'همه اعلان‌ها در یک جا',body:'پیام‌ها و تغییرات مهم حساب، پروژه‌ها و فعالیت‌ها را دنبال کن. اعلان‌های خصوصی فقط برای صاحب حساب نمایش داده می‌شوند.',cards:[['پیام‌های جدید','از پیام‌های دریافتی و پاسخ‌ها باخبر شو.',MessageCircle],['وضعیت فعالیت‌ها','تغییر وضعیت درخواست‌ها و پروژه‌ها را پیگیری کن.',Activity],['تنظیم اعلان‌ها','نوع و شیوه دریافت اعلان‌ها را مدیریت کن.',Settings2]],action:['رفتن به گپ‌ها','/messages']},
 profile:{icon:Activity,tag:'حساب کاربری',title:'پروفایل و تنظیمات حساب',body:'اطلاعات نمایشی، راه‌های ارتباطی و تنظیمات امنیت و حریم خصوصی را مدیریت کن.',cards:[['اطلاعات شخصی','اطلاعات قابل نمایش و معرفی حرفه‌ای خودت را تنظیم کن.',Users],['امنیت حساب','نشست‌ها، روش‌های ورود و تنظیمات امنیتی را بررسی کن.',ShieldCheck],['حریم خصوصی','مشخص کن چه اطلاعاتی برای دیگران قابل مشاهده باشد.',LockKeyhole]],action:['مشاهده اعلان‌ها','/notifications']}
};
function GenericPage({page,pageId}){
 const [filter,setFilter]=useState('همه');
 const content=sectionContent[pageId]||sectionContent.ideas;
 const Icon=content.icon;
 return <div className="section-page">
  <section className="section-hero">
   <div className="section-hero-copy"><span className="eyebrow">{content.tag}</span><h1>{content.title}</h1><p>{content.body}</p><div className="section-hero-actions"><NavLink to={content.action[1]} className="primary-button">{content.action[0]} <ArrowLeft size={15}/></NavLink><span><ShieldCheck size={15}/> دسترسی بر اساس مجوز حساب</span></div></div>
   <div className="section-hero-art"><span className="section-hero-orbit orbit-one"/><span className="section-hero-orbit orbit-two"/><span className="section-hero-icon"><Icon size={34} strokeWidth={1.5}/></span><small>فضای یکپارچه ایده‌آفرین</small></div>
  </section>
  <div className="section-page-heading"><div><h2>ابزارها و بخش‌های این فضا</h2><p>برای شروع، یکی از مسیرهای زیر را انتخاب کن.</p></div><span className="section-page-count">۳ مسیر کاربردی</span></div>
  <div className="section-feature-grid">{content.cards.map(([title,desc,CardIcon],index)=><article className="section-feature-card" key={title}><span className="section-feature-number">۰{index+1}</span><span className="section-feature-icon"><CardIcon size={20}/></span><h3>{title}</h3><p>{desc}</p><span className="section-feature-foot"><span/> قابل استفاده از پنل یکپارچه</span></article>)}</div>
  <section className="section-next-step"><div><span className="section-next-icon"><Icon size={19}/></span><div><b>ادامه فعالیت در {page[0]}</b><p>اطلاعات عملیاتی این بخش پس از اتصال سرویس مربوطه از داده‌های واقعی حساب نمایش داده می‌شود.</p></div></div><NavLink to={content.action[1]}>رفتن به بخش مرتبط <ArrowLeft size={14}/></NavLink></section>
 </div>;
}
function App(){
 const location=useLocation();
 const key=location.pathname.replace('/','')||'home';
 const page=pageInfo[key]||pageInfo.home;
 return <div className="app-shell"><Sidebar/><main className="main"><Header title={page[0]}/><div className="page-content"><Routes><Route path="/" element={<Navigate to="/home" replace/>}/><Route path="/home" element={<Home/>}/><Route path="/market" element={<MarketplacePage/>}/><Route path="/stores" element={<StoreDirectoryPage/>}/><Route path="/product" element={<ProductComparisonPage/>}/><Route path="/investment" element={<InvestmentPage/>}/><Route path="/my-stores" element={<MyStoresPage/>}/><Route path="/messages" element={<MessengerPage/>}/>{Object.entries(pageInfo).filter(([id])=>!["home","market","investment","stores","product","my-stores","messages"].includes(id)).map(([id,info])=><Route key={id} path={"/"+id} element={<GenericPage page={info} pageId={id}/>}/>) }<Route path="*" element={<Navigate to="/home" replace/>}/></Routes></div><footer className="app-footer"><div className="footer-brand"><span className="footer-brand-mark"><Lightbulb size={20}/></span><div><b>ایده‌آفرین</b><small>فضای خلق، همکاری و رشد</small></div></div><p>زیرساختی برای تبدیل ایده‌ها به همکاری‌ها و فرصت‌های واقعی.</p><nav className="footer-links"><NavLink to="/home">خانه</NavLink><NavLink to="/market">بازار</NavLink><NavLink to="/investment">سرمایه‌گذاری</NavLink><NavLink to="/messages">گپ‌ها</NavLink><NavLink to="/profile">حساب کاربری</NavLink></nav><div className="footer-bottom"><span>© {new Date().getFullYear()} ایده‌آفرین — تمامی حقوق محفوظ است.</span><span><i/> نسخه وب واکنش‌گرا</span></div></footer></main></div>;
}
export default App;
