import { useState } from "react";
import { NavLink } from "react-router-dom";
import { ArrowLeft, CircleHelp, Lightbulb, Settings2, Store, PackageSearch, ShieldCheck, MoreHorizontal, X } from "lucide-react";
import { primary, personal } from "../config/navigation.js";

function Sidebar(){
 const [moreOpen,setMoreOpen]=useState(false);
 const renderLinks=(items)=><nav>{items.map(([id,label,Icon])=><NavLink key={id} to={"/"+id} onClick={()=>setMoreOpen(false)} className={({isActive})=>"nav-link"+(isActive?" active":"")}><Icon size={17} strokeWidth={1.8}/><span>{label}</span>{id==="notifications"&&<i className="nav-dot"/>}</NavLink>)}</nav>;
 const mobileMain=[["home","خانه",Lightbulb],["ideas","ایده‌ها",primary.find(x=>x[0]==="ideas")?.[2]||Lightbulb],["market","بازار",Store],["messages","گپ‌ها",personal.find(x=>x[0]==="messages")?.[2]||Store],["profile","پروفایل",personal.find(x=>x[0]==="profile")?.[2]||Settings2]];
 const allLinks=[...primary,...personal,["stores","فروشگاه‌ها",Store],["product","مقایسه محصول",PackageSearch],["trust","اعتبار و نمادها",ShieldCheck]];
 const mobileMore=allLinks.filter((item,index,array)=>array.findIndex(x=>x[0]===item[0])===index&&!mobileMain.some(x=>x[0]===item[0]));
 return <>
  <aside className="sidebar">
   <NavLink to="/home" className="brand"><span className="brand-mark"><Lightbulb size={22} strokeWidth={1.8}/></span><span><b>خلق ایده</b><small>از جرقه تا اجرا</small></span></NavLink>
   <div className="nav-caption">فضای کاری</div>{renderLinks(primary)}
   <div className="nav-caption personal-caption">فضای شخصی</div>{renderLinks(personal)}
   <div className="sidebar-bottom">
    <div className="help-card"><span className="help-icon"><CircleHelp size={17}/></span><b>به راهنمایی نیاز داری؟</b><p>پاسخ پرسش‌ها و راهنمای استفاده از پلتفرم را پیدا کن.</p><button className="help-link" type="button" disabled title="مرکز راهنما هنوز آماده نشده است">مرکز راهنما <ArrowLeft size={13}/></button></div>
    <div className="profile-mini"><span className="avatar">م</span><span><b>حساب کاربری</b><small>پنل یکپارچه اعضا</small></span><NavLink to="/settings" className="more-button" aria-label="تنظیمات حساب"><Settings2 size={17}/></NavLink></div>
   </div>
  </aside>
  {moreOpen&&<div className="mobile-more-backdrop" onClick={()=>setMoreOpen(false)}><section className="mobile-more-panel" role="dialog" aria-modal="true" aria-label="همه بخش‌ها" onClick={e=>e.stopPropagation()}><div className="mobile-more-head"><b>همه بخش‌ها</b><button type="button" aria-label="بستن فهرست" onClick={()=>setMoreOpen(false)}><X size={18}/></button></div><div className="mobile-more-grid">{mobileMore.map(([id,label,Icon])=><NavLink key={id} to={"/"+id} onClick={()=>setMoreOpen(false)}><Icon size={17}/><span>{label}</span><ArrowLeft size={13}/></NavLink>)}</div></section></div>}
  <nav className="mobile-bottom-nav" aria-label="پیمایش صفحات">
   {mobileMain.map(([id,label,Icon])=><NavLink key={id} to={"/"+id} className={({isActive})=>"mobile-bottom-link"+(isActive?" active":"")}><Icon size={19} strokeWidth={1.8}/><span>{label}</span></NavLink>)}
   <button type="button" className={"mobile-bottom-link mobile-more-trigger"+(moreOpen?" active":"")} onClick={()=>setMoreOpen(v=>!v)} aria-expanded={moreOpen}><MoreHorizontal size={20}/><span>بیشتر</span></button>
  </nav>
 </>;
}
export default Sidebar;
