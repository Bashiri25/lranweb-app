import { useRef, useState } from "react";
import {
  ArrowLeft, Bell, Check, CheckCheck, Image as ImageIcon, LockKeyhole,
  MessageCircle, MessageSquarePlus, Mic, MoreVertical, Paperclip, Phone,
  Pin, Search, SearchX, Send, Smile, Users2, Video, X,
} from "lucide-react";

const demoConversations = [];

export function MessengerPage(){
 const [chats,setChats]=useState(demoConversations);
 const [activeId,setActiveId]=useState(null);
 const [query,setQuery]=useState('');
 const [filter,setFilter]=useState('همه');
 const [draft,setDraft]=useState('');
 const [mobileChat,setMobileChat]=useState(false);
 const [details,setDetails]=useState(false);
 const [newChat,setNewChat]=useState(false);
 const [attachment,setAttachment]=useState(false);
 const [selectedFile,setSelectedFile]=useState(null);
 const fileInput=useRef(null);
 const [emojiOpen,setEmojiOpen]=useState(false);
 const active=chats.find(x=>x.id===activeId);
 const visible=chats.filter(x=>(filter==='همه'||(filter==='خوانده‌نشده'&&x.unread>0)||(filter==='گروه‌ها'&&x.type==='گروه'))&&x.name.toLocaleLowerCase('fa').includes(query.trim().toLocaleLowerCase('fa')));
 const send=()=>{
  const text=draft.trim(); if((!text&&!selectedFile)||!active)return;
  setChats(prev=>prev.map(chat=>chat.id===activeId?{...chat,preview:text,time:'اکنون',messages:[...chat.messages,{id:Date.now(),from:'من',mine:true,text,attachment:selectedFile?.name||null,time:'اکنون',read:false}]}:chat));
  setDraft('');
  setSelectedFile(null);
 };
 const chooseChat=(id)=>{setActiveId(id);setMobileChat(true);setChats(prev=>prev.map(x=>x.id===id?{...x,unread:0}:x));};
 return <div className={'messenger-shell'+(mobileChat?' mobile-chat-open':'')}>
  <aside className="messenger-list-pane">
   <div className="messenger-list-head"><div><span className="eyebrow">ارتباطات شما</span><h1>گپ‌ها</h1></div><button type="button" className="messenger-new-btn" onClick={()=>setNewChat(true)} aria-label="گفت‌وگوی جدید" title="گفت‌وگوی جدید"><MessageSquarePlus size={18}/></button></div>
   <label className="messenger-search"><Search size={16}/><input aria-label="جست‌وجو در گفتگوها" value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در گفتگوها..."/><kbd>⌘ K</kbd></label>
   <div className="messenger-filters">{['همه','خوانده‌نشده','گروه‌ها'].map(x=><button type="button" key={x} className={filter===x?'active':''} aria-pressed={filter===x} onClick={()=>setFilter(x)}>{x}</button>)}</div>
   <div className="messenger-chat-list">
    {visible.map(chat=><button key={chat.id} className={'messenger-chat-row'+(chat.id===activeId?' selected':'')} onClick={()=>chooseChat(chat.id)}>
     <span className={'messenger-avatar '+chat.color}>{chat.avatar}{chat.online&&<i/>}</span>
     <span className="messenger-chat-main"><span className="messenger-chat-title"><b>{chat.name}</b>{chat.pinned&&<Pin size={12}/>}</span><span className="messenger-chat-preview">{chat.type==='گروه'&&<small>{chat.messages[chat.messages.length-1]?.from==='من'?'شما':chat.messages[chat.messages.length-1]?.from+':'}</small>}{chat.preview}</span></span>
     <span className="messenger-chat-meta"><time>{chat.time}</time>{chat.unread>0&&<i>{chat.unread}</i>}</span>
    </button>)}
    {visible.length===0&&<div className="messenger-list-empty" role="status" aria-live="polite">{chats.length===0?<><MessageCircle size={22}/><b>هنوز گفت‌وگویی ندارید</b><span>گفت‌وگوهای مجاز پس از عضویت و دریافت دسترسی اینجا نمایش داده می‌شوند.</span></>:<><SearchX size={22}/><b>گفتگویی پیدا نشد</b><span>عبارت جست‌وجو یا فیلتر را تغییر بده.</span></>}</div>}
   </div>
   <div className="messenger-list-foot"><span className="secure-dot"/> گفتگوهای خصوصی فقط برای اعضای مجاز قابل مشاهده‌اند.</div>
  </aside>
  <section className="messenger-chat-pane">
   {active?<><header className="messenger-chat-header">
    <button type="button" className="messenger-back" onClick={()=>setMobileChat(false)} aria-label="بازگشت به فهرست گفتگوها"><ArrowLeft size={18}/></button>
    <span className={'messenger-avatar '+active.color}>{active.avatar}{active.online&&<i/>}</span>
    <div className="messenger-chat-heading"><b>{active.name}</b><small>{active.type==='گروه'?active.members:active.online?'آنلاین':'آخرین بازدید اخیراً'}</small></div>
    <div className="messenger-header-actions"><button type="button" title="تماس صوتی پس از اتصال سرویس تماس فعال می‌شود" disabled><Phone size={17}/></button><button type="button" title="تماس تصویری پس از اتصال سرویس تماس فعال می‌شود" disabled><Video size={18}/></button><button type="button" title="جست‌وجوی پیام‌ها هنوز پیاده‌سازی نشده است" disabled><Search size={18}/></button><button type="button" title="اطلاعات گفتگو" aria-label="اطلاعات گفتگو" onClick={()=>setDetails(!details)}><MoreVertical size={19}/></button></div>
   </header>
   <div className="messenger-context-strip"><LockKeyhole size={13}/> پیام‌ها و اطلاعات این گفتگو فقط برای اعضای مجاز نمایش داده می‌شود.</div>
   <div className="messenger-messages" aria-live="polite">
    <div className="messenger-day-divider"><span>امروز</span></div>
    {(active.messages||[]).map(msg=><div key={msg.id} className={'messenger-message-line'+(msg.mine?' mine':'')}>
     {!msg.mine&&active.type==='گروه'&&<span className="messenger-message-sender">{msg.from}</span>}
     <div className="messenger-bubble">{msg.text&&<p>{msg.text}</p>}{msg.attachment&&<div className="messenger-file-chip"><Paperclip size={14}/><span>{msg.attachment}</span></div>}<span className="messenger-message-time">{msg.time}{msg.mine&&(msg.read?<CheckCheck size={14}/>:<Check size={14}/>)}</span></div>
    </div>)}
   </div>
   {attachment&&<div className="messenger-attachment-menu"><button onClick={()=>{fileInput.current?.click();setAttachment(false);}}><ImageIcon size={17}/> انتخاب تصویر یا ویدئو</button><button onClick={()=>{fileInput.current?.click();setAttachment(false);}}><Paperclip size={17}/> انتخاب سند و فایل</button><button type="button" disabled title="ضبط پیام صوتی هنوز پیاده‌سازی نشده است"><Mic size={17}/> پیام صوتی (به‌زودی)</button></div>}
   <input ref={fileInput} type="file" hidden onChange={e=>setSelectedFile(e.target.files?.[0]||null)}/>
   <form className="messenger-composer" onSubmit={e=>{e.preventDefault();send();}}>
    <button type="button" title="پیوست" onClick={()=>setAttachment(!attachment)}><Paperclip size={19}/></button>
    <input value={draft} onChange={e=>setDraft(e.target.value)} placeholder="پیامت را بنویس..."/>{selectedFile&&<span className="messenger-selected-file" title={selectedFile.name}><Paperclip size={12}/>{selectedFile.name}<button type="button" onClick={()=>setSelectedFile(null)}><X size={12}/></button></span>}
    <button type="button" title="ایموجی" onClick={()=>setEmojiOpen(!emojiOpen)}><Smile size={19}/></button>
    {emojiOpen&&<div className="messenger-emoji-menu">{['😊','👍','❤️','🎉','🙏','🔥'].map(e=><button type="button" key={e} onClick={()=>{setDraft(x=>x+e);setEmojiOpen(false);}}>{e}</button>)}</div>}
    <button type="submit" className="messenger-send" disabled={!draft.trim()&&!selectedFile} title="ارسال پیام"><Send size={17}/></button>
   </form></>:<div className="messenger-no-chat"><MessageCircle size={34}/><b>یک گفتگو را انتخاب کن</b><span>برای شروع، یکی از گفتگوهای فهرست را باز کن.</span></div>}
  </section>
  {details&&active&&<aside className="messenger-details"><div className="messenger-details-head"><b>اطلاعات گفتگو</b><button type="button" aria-label="بستن اطلاعات گفتگو" onClick={()=>setDetails(false)}><X size={17}/></button></div><span className={'messenger-avatar large '+active.color}>{active.avatar}</span><b>{active.name}</b><small>{active.type==='گروه'?'گفتگوی گروهی':'گفتگوی خصوصی'}</small><div className="messenger-detail-stat"><Users2 size={16}/><span>{active.members}</span></div><div className="messenger-detail-option"><Pin size={15}/> پیام‌های سنجاق‌شده</div><div className="messenger-detail-option"><Search size={15}/> رسانه‌ها و فایل‌ها</div><div className="messenger-detail-option"><Bell size={15}/> تنظیم اعلان‌ها</div></aside>}
  {newChat&&<div className="messenger-modal-backdrop" role="presentation" onClick={()=>setNewChat(false)}><div className="messenger-new-modal" role="dialog" aria-modal="true" aria-labelledby="messenger-new-chat-title" onClick={e=>e.stopPropagation()}><div><b id="messenger-new-chat-title">گفت‌وگوی جدید</b><button type="button" aria-label="بستن پنجره گفت‌وگوی جدید" onClick={()=>setNewChat(false)}><X size={18}/></button></div><p>گفت‌وگوی جدید فقط پس از دریافت فهرست مجاز اعضا از سرویس حساب کاربری قابل شروع است.</p><label><Search size={16}/><input placeholder="جست‌وجوی اعضا پس از اتصال سرویس فعال می‌شود" disabled/></label><span>تا زمان اتصال API، هیچ نام یا گروه ساختگی نمایش داده نمی‌شود.</span><button className="primary-button" onClick={()=>setNewChat(false)}>متوجه شدم</button></div></div>}
 </div>;
}
