import { useMemo, useState } from "react";
import { Bell, CheckCheck, Filter, MessageCircle, FolderKanban, Users, ShieldCheck, CalendarDays, Inbox, SlidersHorizontal } from "lucide-react";
const filters=[["all","همه"],["unread","خوانده‌نشده"],["messages","پیام‌ها"],["projects","پروژه‌ها"],["account","حساب کاربری"]];
const icons={messages:MessageCircle,projects:FolderKanban,account:ShieldCheck,community:Users,events:CalendarDays};
export default function NotificationsPage(){
 const [items,setItems]=useState([]);
 const [filter,setFilter]=useState("all");
 const [selected,setSelected]=useState(null);
 const visible=useMemo(()=>items.filter(item=>(filter==="all"||filter==="unread"&&!item.read||item.type===filter)),[items,filter]);
 const unread=items.filter(item=>!item.read).length;
 const markAll=()=>setItems(list=>list.map(item=>({...item,read:true})));
 const markOne=id=>setItems(list=>list.map(item=>item.id===id?{...item,read:true}:item));
 const categories=[["messages","پیام‌ها"],["projects","پروژه‌ها"],["account","حساب کاربری"],["community","جامعه"],["events","رویدادها"]];
 return <div className="notifications-page">
  <section className="notifications-hero"><div><span className="notifications-kicker">مرکز به‌روزرسانی‌ها <i/></span><h1>چیزی از قلم نمی‌افتد.</h1><p>پیام‌ها، فعالیت پروژه‌ها و رویدادهای مرتبط با حساب را اینجا دنبال کنید.</p></div><span className="notifications-hero-icon"><Bell size={29}/></span></section>
  <div className="notifications-local-note"><ShieldCheck size={16}/> اعلان‌های این نسخه از سرویس واقعی دریافت نمی‌شوند؛ این صفحه فعلاً رابط کاربری و وضعیت محلی را فراهم می‌کند.</div>
  <div className="notifications-toolbar"><div className="notifications-summary"><b>{unread}</b><span>اعلان خوانده‌نشده</span><small>{items.length} اعلان در این صفحه</small></div><button className="notifications-mark-all" onClick={markAll} disabled={!unread}><CheckCheck size={15}/> خواندن همه</button></div>
  <div className="notifications-layout"><aside className="notifications-filters" aria-label="فیلتر اعلان‌ها"><div><Filter size={15}/><b>دسته‌بندی</b></div>{filters.map(([id,label])=><button key={id} className={filter===id?"active":""} aria-pressed={filter===id} onClick={()=>{setFilter(id);setSelected(null)}}>{label}<span>{id==="all"?items.length:id==="unread"?unread:items.filter(x=>x.type===id).length}</span></button>)}<div className="notifications-filter-hint"><SlidersHorizontal size={14}/> فیلترها بر اساس اعلان‌های دریافت‌شده اعمال می‌شوند.</div></aside>
   <main className="notifications-list-panel"><div className="notifications-list-heading"><div><h2>اعلان‌های شما</h2><p>آخرین به‌روزرسانی‌های حساب</p></div><span aria-live="polite" aria-atomic="true">{visible.length} مورد</span></div>
    {visible.length===0?<div className="notifications-empty" role="status" aria-live="polite"><span><Inbox size={27}/></span><b>{filter==="unread"?"اعلان خوانده‌نشده‌ای ندارید":"هنوز اعلانی دریافت نشده است"}</b><p>{filter==="all"?"وقتی فعالیتی مرتبط با حساب شما ثبت شود، اعلان آن در این بخش نمایش داده می‌شود.":"با دریافت اعلان در این دسته، موارد آن اینجا نمایش داده خواهند شد."}</p></div>:<div className="notifications-items">{visible.map(item=>{const Icon=icons[item.type]||Bell;return <article key={item.id} className={"notification-item"+(!item.read?" unread":"")+(selected===item.id?" selected":"")} role="button" tabIndex={0} aria-label={"خواندن اعلان: "+item.title} aria-pressed={selected===item.id} onClick={()=>{setSelected(item.id);markOne(item.id)}} onKeyDown={e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();setSelected(item.id);markOne(item.id)}}}><span className="notification-item-icon"><Icon size={17}/></span><div className="notification-item-copy"><b>{item.title}</b><p>{item.body}</p><small>{item.time}</small></div>{!item.read&&<i className="notification-unread-dot"/>}</article>})}</div>}
   </main>
  </div>
  <div className="notifications-bottom-note" role="note"><ShieldCheck size={15}/> اعلان‌های خصوصی فقط برای صاحب حساب قابل مشاهده خواهند بود؛ اعمال این محدودیت باید در سمت سرور نیز اجرا شود.</div>
 </div>;
}
