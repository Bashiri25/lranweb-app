import { NavLink } from "react-router-dom";
import { ArrowLeft, CircleHelp, Lightbulb, Settings2, Store, PackageSearch, ShieldCheck } from "lucide-react";
import { primary, personal } from "../config/navigation.js";

function Sidebar(){
 const renderLinks=(items)=><nav>{items.map(([id,label,Icon])=><NavLink key={id} to={"/"+id} className={({isActive})=>"nav-link"+(isActive?" active":"")}><Icon size={17} strokeWidth={1.8}/><span>{label}</span>{id==="notifications"&&<i className="nav-dot"/>}</NavLink>)}</nav>;
 return <>
  <aside className="sidebar">
   <NavLink to="/home" className="brand"><span className="brand-mark"><Lightbulb size={22} strokeWidth={1.8}/></span><span><b>ایده‌آفرین</b><small>فضای خلق، همکاری و رشد</small></span></NavLink>
   <div className="nav-caption">فضای کاری</div>{renderLinks(primary)}
   <div className="nav-caption personal-caption">فضای شخصی</div>{renderLinks(personal)}
   <div className="sidebar-bottom">
    <div className="help-card"><span className="help-icon"><CircleHelp size={17}/></span><b>به راهنمایی نیاز داری؟</b><p>پاسخ پرسش‌ها و راهنمای استفاده از پلتفرم را پیدا کن.</p><button className="help-link" type="button" disabled title="مرکز راهنما هنوز آماده نشده است">مرکز راهنما <ArrowLeft size={13}/></button></div>
    <div className="profile-mini"><span className="avatar">م</span><span><b>حساب کاربری</b><small>پنل یکپارچه اعضا</small></span><NavLink to="/settings" className="more-button" aria-label="تنظیمات حساب"><Settings2 size={17}/></NavLink></div>
   </div>
  </aside>
  <nav className="mobile-bottom-nav" aria-label="پیمایش صفحات">{[...primary,...personal,["stores","فروشگاه‌ها",Store],["product","مقایسه محصول",PackageSearch],["trust","اعتبار و نمادها",ShieldCheck]].map(([id,label,Icon])=><NavLink key={id} to={"/"+id} className={({isActive})=>"mobile-bottom-link"+(isActive?" active":"")}><Icon size={18} strokeWidth={1.8}/><span>{label}</span></NavLink>)}</nav>
 </>;
}
export default Sidebar;
