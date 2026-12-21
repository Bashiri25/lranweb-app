import { NavLink, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useState } from 'react';
import Sidebar from './components/Sidebar.js';
import Header from './components/Header.js';
import { primary } from './config/navigation.js';
import { MarketplacePage, StoreDirectoryPage, ProductComparisonPage, MyStoresPage, InvestmentPage } from './pages/WorkspacePages.js';
import { MessengerPage } from './pages/MessengerPage.js';
import {
  Activity, ArrowLeft, Bell, Bookmark, BriefcaseBusiness, Building2, CalendarDays,
  ChevronLeft, CircleHelp, Compass, GraduationCap, LayoutDashboard, Lightbulb,
  MessageCircle, Search, Settings2, ShieldCheck, ShoppingBag, Sparkles, Users,
  WalletCards, X, Filter, Grid2X2, List, ArrowUpDown, Store, PackageSearch, BadgeCheck, CircleDollarSign, FileText, Info, ChevronDown, Plus, UsersRound, KeyRound, Boxes, ClipboardList, UserPlus, LockKeyhole, ArrowLeftRight, Building,
  Send, Paperclip, Smile, Mic, MoreVertical, Phone, Video, CheckCheck, Check, Pin, MessageSquarePlus, Image as ImageIcon, SearchX, PanelRightClose, PanelRightOpen, Users2
} from 'lucide-react';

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
