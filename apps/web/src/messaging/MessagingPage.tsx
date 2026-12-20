import { useMemo, useState } from "react";
import { Archive, ArrowDown, ArrowLeft, Bell, CheckCheck, CirclePlus, File, Image, MessageCircle, MoreHorizontal, Paperclip, Phone, Search, Send, Settings2, Smile, Users, Video } from "lucide-react";
import "./messaging-page.css";

type Filter = "all" | "unread" | "groups";
export function MessagingPage() {
  const [filter,setFilter]=useState<Filter>("all");
  const [query,setQuery]=useState("");
  const [draft,setDraft]=useState("");
  const [mobileChat,setMobileChat]=useState(false);
  const tabs: {id:Filter;label:string}[]=[{id:"all",label:"همه گفتگوها"},{id:"unread",label:"خوانده‌نشده"},{id:"groups",label:"گروه‌ها"}];
  const emptyTitle=useMemo(()=>query.trim()?"گفتگویی پیدا نشد":"هنوز گفتگویی ندارید",[query]);
  return <section className={"messaging-page"+(mobileChat?" is-chat-open":"")} dir="rtl">
    <aside className="messaging-sidebar">
      <div className="messaging-sidebar-head"><div><span className="messaging-kicker">ارتباطات شما</span><h1>پیام‌ها</h1></div><button className="messaging-round-btn" aria-label="گفتگوی جدید"><CirclePlus size={19}/></button></div>
      <label className="messaging-search"><Search size={17}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="جستجو در گفتگوها..."/><kbd>⌘ K</kbd></label>
      <div className="messaging-tabs" role="tablist">{tabs.map(t=><button key={t.id} role="tab" aria-selected={filter===t.id} className={filter===t.id?"is-active":""} onClick={()=>setFilter(t.id)}>{t.label}</button>)}</div>
      <div className="messaging-list-empty"><div className="messaging-empty-icon"><MessageCircle size={23}/></div><strong>{emptyTitle}</strong><p>{query.trim()?"عبارت دیگری را امتحان کنید.":"وقتی گفتگوی تازه‌ای داشته باشید، اینجا نمایش داده می‌شود."}</p></div>
      <div className="messaging-sidebar-foot"><span><span className="messaging-online-dot"/> ارتباط امن و خصوصی</span><button aria-label="تنظیمات پیام‌ها"><Settings2 size={16}/></button></div>
    </aside>
    <div className="messaging-conversation">
      <div className="messaging-chat-top"><button className="messaging-back" onClick={()=>setMobileChat(false)} aria-label="بازگشت به گفتگوها"><ArrowLeft size={19}/></button><div className="messaging-chat-placeholder-avatar"><MessageCircle size={21}/></div><div className="messaging-chat-heading"><strong>گفتگویی انتخاب نشده</strong><span>برای شروع، یک گفتگو را انتخاب کنید</span></div><div className="messaging-chat-tools"><button aria-label="تماس صوتی" disabled><Phone size={18}/></button><button aria-label="تماس تصویری" disabled><Video size={18}/></button><button aria-label="اطلاعات گفتگو" disabled><MoreHorizontal size={19}/></button></div></div>
      <div className="messaging-chat-canvas"><div className="messaging-welcome-art"><div className="messaging-orbit messaging-orbit-one"/><div className="messaging-orbit messaging-orbit-two"/><div className="messaging-welcome-icon"><MessageCircle size={34}/></div><span className="messaging-art-spark spark-one">✦</span><span className="messaging-art-spark spark-two">✧</span></div><h2>ارتباط، ساده‌تر از همیشه</h2><p>گفتگوی موردنظرتان را از فهرست انتخاب کنید یا یک گفتگوی تازه بسازید.</p><div className="messaging-feature-row"><span><CheckCheck size={15}/> ارتباط خصوصی</span><span><Image size={15}/> اشتراک‌گذاری رسانه</span><span><Users size={15}/> گفتگوهای گروهی</span></div></div>
      <div className="messaging-composer"><div className="messaging-composer-tools"><button aria-label="افزودن فایل" disabled><Paperclip size={18}/></button><button aria-label="ارسال تصویر" disabled><Image size={18}/></button><button aria-label="شکلک" disabled><Smile size={18}/></button></div><textarea value={draft} onChange={e=>setDraft(e.target.value)} placeholder="برای نوشتن پیام، ابتدا یک گفتگو انتخاب کنید..." disabled rows={1}/><button className="messaging-send" disabled={!draft.trim()} aria-label="ارسال پیام"><Send size={17}/></button></div>
      <div className="messaging-composer-note"><Archive size={12}/> پیام‌ها و فایل‌ها فقط برای اعضای مجاز گفتگو قابل مشاهده‌اند.</div>
    </div>
  </section>;
}
