import { useState } from "react";
import { NavLink } from "react-router-dom";
import {
  ArrowLeft, CircleHelp, LayoutDashboard, Lightbulb, Settings2, X,
} from "lucide-react";
import { primary, personal } from "../config/navigation.js";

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

export default Sidebar;
