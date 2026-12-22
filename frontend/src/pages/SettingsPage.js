import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { Bell, Check, Clock3, Eye, KeyRound, Laptop, LockKeyhole, LogOut, Mail, MonitorSmartphone, ShieldCheck, Smartphone, SlidersHorizontal } from "lucide-react";

const initialPreferences=[["پیام‌های جدید","هنگام دریافت پیام در گپ‌ها",true],["فعالیت پروژه‌ها","تغییر وظایف و وضعیت پروژه‌های عضو",true],["درخواست‌های همکاری","دعوت‌ها و درخواست‌های مرتبط با حساب",true],["خبرنامه و اطلاع‌رسانی","خبرها و مطالب تازهٔ پلتفرم",false]];
export default function SettingsPage(){
 const [tab,setTab]=useState("security");
 const [preferences,setPreferences]=useState(initialPreferences);
 const [twoStep,setTwoStep]=useState(false);
 const [loginAlerts,setLoginAlerts]=useState(true);
 const [sessionsExpanded,setSessionsExpanded]=useState(false);
 const [notice,setNotice]=useState("");
 const [storageReady,setStorageReady]=useState(false);
 const [preferencesSaved,setPreferencesSaved]=useState(false);
 useEffect(()=>{
  try{
   const raw=(window.localStorage.getItem("khalghideh-notification-preferences")||window.localStorage.getItem("ideafarin-notification-preferences"));
   if(raw){const stored=JSON.parse(raw);if(Array.isArray(stored)){setPreferences(initialPreferences.map(([title,desc,enabled])=>{const match=stored.find(item=>item&&item.title===title);return [title,desc,typeof match?.enabled==="boolean"?match.enabled:enabled]}));setPreferencesSaved(true);}}
  }catch{setNotice("تنظیمات ذخیره‌شده در این دستگاه قابل خواندن نیستند.");}
  setStorageReady(true);
 },[]);
 useEffect(()=>{
  if(!storageReady)return;
  try{window.localStorage.setItem("khalghideh-notification-preferences",JSON.stringify(preferences.map(([title,,enabled])=>({title,enabled}))));setPreferencesSaved(true);}
  catch{setPreferencesSaved(false);setNotice("ذخیره خودکار تنظیم اعلان‌ها در این دستگاه ممکن نشد.");}
 },[preferences,storageReady]);
 const tabs=[["security","امنیت حساب",ShieldCheck],["notifications","اعلان‌ها",Bell],["sessions","نشست‌ها",MonitorSmartphone],["privacy","حریم خصوصی",Eye]];
 const changeTab=value=>{setTab(value);setNotice("")};
 return <div className="settings-page">
  <section className="settings-hero"><div><span className="settings-kicker">تنظیمات حساب <i/></span><h1>کنترل حساب، با خیال آسوده.</h1><p>تنظیمات امنیت، اعلان‌ها و حریم خصوصی را مرور و مدیریت کنید.</p></div><span className="settings-hero-icon"><ShieldCheck size={29}/></span></section>
  <div className="settings-local-note"><LockKeyhole size={16}/><span><b>پیش‌نمایش فرانت‌اند:</b> ترجیحات اعلان‌ها روی همین دستگاه ذخیره می‌شوند؛ تنظیمات امنیتی و نشست‌ها هنوز به سرویس واقعی متصل نیستند.</span></div>
  <div className="settings-layout"><nav className="settings-tabs" aria-label="بخش‌های تنظیمات">{tabs.map(([id,label,Icon])=><button type="button" key={id} className={tab===id?"active":""} aria-pressed={tab===id} onClick={()=>changeTab(id)}><Icon size={17}/>{label}<span>‹</span></button>)}</nav>
   <main className="settings-content">
    {tab==="security"&&<section className="settings-panel"><div className="settings-panel-heading"><span className="settings-panel-icon"><KeyRound size={19}/></span><div><h2>امنیت و ورود</h2><p>روش‌های محافظت از حساب و هشدارهای ورود</p></div></div>
      <div className="settings-info-banner"><ShieldCheck size={17}/><span>وضعیت واقعی امنیت حساب پس از اتصال سرویس احراز هویت قابل بررسی خواهد بود.</span></div>
      <div className="settings-row"><div className="settings-row-icon"><LockKeyhole size={17}/></div><div className="settings-row-copy"><b>رمز عبور</b><small>تغییر رمز عبور از این نسخه امکان‌پذیر نیست.</small></div><button type="button" className="settings-outline-button" onClick={()=>setNotice("تغییر رمز عبور پس از اتصال امن به سرویس احراز هویت فعال می‌شود.")}>تغییر رمز</button></div>
      <div className="settings-row"><div className="settings-row-icon"><Smartphone size={17}/></div><div className="settings-row-copy"><b>تأیید دومرحله‌ای</b><small>لایهٔ امنیتی اضافه برای ورود به حساب</small></div><button type="button" className={"settings-switch"+(twoStep?" on":"")} role="switch" aria-label="تأیید دومرحله‌ای (نمایشی)" aria-checked={twoStep} onClick={()=>{setTwoStep(v=>!v);setNotice("این انتخاب نمایشی است و تأیید دومرحله‌ای واقعی را فعال یا غیرفعال نمی‌کند.")}}><i/></button></div>
      <div className="settings-row"><div className="settings-row-icon"><Bell size={17}/></div><div className="settings-row-copy"><b>هشدار ورود جدید</b><small>نمایش هشدار هنگام ورود از دستگاه تازه (تنظیم نمایشی)</small></div><button type="button" className={"settings-switch"+(loginAlerts?" on":"")} role="switch" aria-label="هشدار ورود جدید (نمایشی)" aria-checked={loginAlerts} onClick={()=>setLoginAlerts(v=>!v)}><i/></button></div>
      {notice&&<p className="settings-feedback" role="status" aria-live="polite"><Check size={14}/>{notice}</p>}
    </section>}
    {tab==="notifications"&&<section className="settings-panel"><div className="settings-panel-heading"><span className="settings-panel-icon violet"><Bell size={19}/></span><div><h2>تنظیم اعلان‌ها</h2><p>انتخاب کنید چه نوع رویدادهایی برای شما مهم‌اند.</p></div></div>
      {preferences.map(([title,desc,enabled],index)=><div className="settings-row" key={title}><div className="settings-row-icon"><Mail size={17}/></div><div className="settings-row-copy"><b>{title}</b><small>{desc}</small></div><button type="button" className={"settings-switch"+(enabled?" on":"")} role="switch" aria-label={title} aria-checked={enabled} onClick={()=>setPreferences(v=>v.map((item,i)=>i===index?[item[0],item[1],!item[2]]:item))}><i/></button></div>)}
      <div className="settings-info-banner"><Check size={16}/> {preferencesSaved?"ترجیحات اعلان‌ها روی همین دستگاه ذخیره شده‌اند.":"در حال آماده‌سازی ذخیره‌سازی محلی ترجیحات..."}</div>
    </section>}
    {tab==="sessions"&&<section className="settings-panel"><div className="settings-panel-heading"><span className="settings-panel-icon blue"><MonitorSmartphone size={19}/></span><div><h2>دستگاه‌ها و نشست‌ها</h2><p>مدیریت دستگاه‌هایی که به حساب شما دسترسی دارند.</p></div></div>
      <div className="settings-empty"><span><Laptop size={24}/></span><b>اطلاعات نشست‌ها در دسترس نیست</b><p>برای نمایش دستگاه‌های فعال و خروج از نشست‌های دیگر، اتصال به سرویس احراز هویت و مدیریت نشست لازم است.</p></div>
      <button type="button" className="settings-danger-button" onClick={()=>setNotice("خروج از همهٔ دستگاه‌ها تا زمان اتصال سرویس نشست‌ها در دسترس نیست.")}><LogOut size={15}/> خروج از همهٔ دستگاه‌ها</button>{notice&&<p className="settings-feedback" role="status" aria-live="polite">{notice}</p>}
    </section>}
    {tab==="privacy"&&<section className="settings-panel"><div className="settings-panel-heading"><span className="settings-panel-icon violet"><Eye size={19}/></span><div><h2>حریم خصوصی</h2><p>مروری بر کنترل اطلاعات و نمایش پروفایل</p></div></div>
      <div className="settings-row"><div className="settings-row-icon"><Eye size={17}/></div><div className="settings-row-copy"><b>نمایش اطلاعات پروفایل</b><small>تنظیمات جزئی نمایش در صفحهٔ پروفایل قرار دارد.</small></div><NavLink className="settings-outline-button" to="/profile">رفتن به پروفایل</NavLink></div>
      <div className="settings-row"><div className="settings-row-icon"><ShieldCheck size={17}/></div><div className="settings-row-copy"><b>دسترسی به گپ‌ها و پروژه‌ها</b><small>دسترسی واقعی باید در سمت سرور و بر اساس عضویت بررسی شود.</small></div><span className="settings-readonly-label">کنترل سروری</span></div>
      <div className="settings-info-banner"><LockKeyhole size={16}/> این صفحه هیچ دسترسی یا مجوز واقعی کاربران را تغییر نمی‌دهد.</div>
    </section>}
   </main>
  </div>
 </div>;
}
