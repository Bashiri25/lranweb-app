import { useState } from "react";
import { Bell, ChevronLeft, Search } from "lucide-react";

function Header({title}){
 const [query,setQuery]=useState('');
 return <header className="topbar"><div className="crumb">فضای کار <ChevronLeft size={13}/><b>{title}</b></div><div className="top-actions"><label className="search"><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در پلتفرم..." /></label><button className="icon-button" aria-label="اعلان‌ها"><Bell size={18}/><i/></button><button className="avatar avatar-button" aria-label="پروفایل">م</button></div></header>;
}

export default Header;
