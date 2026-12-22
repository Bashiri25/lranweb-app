import { NavLink } from "react-router-dom";
import { Bell, ChevronLeft, Search } from "lucide-react";

function Header({title}){
 return <header className="topbar"><div className="crumb">خلق ایده · فضای کار <ChevronLeft size={13}/><b>{title}</b></div><div className="top-actions"><label className="search"><Search size={16}/><input disabled placeholder="جست‌وجوی سراسری به‌زودی فعال می‌شود" aria-label="جست‌وجوی سراسری (غیرفعال)" /></label><NavLink to="/notifications" className="icon-button" aria-label="رفتن به اعلان‌ها" title="اعلان‌ها"><Bell size={18}/><i/></NavLink><NavLink to="/profile" className="avatar avatar-button" aria-label="رفتن به پروفایل" title="پروفایل">م</NavLink></div></header>;
}

export default Header;
