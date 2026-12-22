import { useMemo, useState } from "react";
import { Search, Users, MessageCircle, Lightbulb, BriefcaseBusiness, GraduationCap, HeartHandshake, ShieldCheck, Plus, X, LockKeyhole, Compass } from "lucide-react";
const topics=["همه موضوعات","فناوری و برنامه‌نویسی","کسب‌وکار و کارآفرینی","طراحی و خلاقیت","آموزش و مهارت","همکاری و سرمایه‌گذاری"];
const topicIcons=[Lightbulb,BriefcaseBusiness,GraduationCap,HeartHandshake];
export default function CommunityPage(){
 const [query,setQuery]=useState("");
 const [topic,setTopic]=useState(topics[0]);
 const [showComposer,setShowComposer]=useState(false);
 const [title,setTitle]=useState("");
 const [body,setBody]=useState("");
 const [draft,setDraft]=useState(null);
 const [notice,setNotice]=useState("");
 const [activeTab,setActiveTab]=useState("discussions");
 const discussions=[];
 const filtered=useMemo(()=>discussions.filter(x=>(topic===topics[0]||x.topic===topic)&&(!query.trim()||(x.title+" "+x.body).toLowerCase().includes(query.trim().toLowerCase()))),[query,topic]);
 const saveDraft=e=>{e.preventDefault();if(!title.trim()||!body.trim())return;setDraft({title:title.trim(),body:body.trim()});setShowComposer(false);setNotice("پیش‌نویس این موضوع فقط در همین صفحه نگه داشته شد و منتشر نشده است.");};
 return <div className="community-page">
  <section className="community-hero"><div><span className="community-kicker"><Compass size={14}/> فضای تبادل تجربه</span><h1>ایده‌ها در گفت‌وگو،<br/><em>قوی‌تر می‌شوند.</em></h1><p>موضوعات تخصصی را دنبال کنید، تجربه‌ها را به اشتراک بگذارید و زمینهٔ همکاری‌های سازنده را پیدا کنید.</p><div className="community-hero-meta"><span><Users size={14}/> ارتباط حرفه‌ای</span><span><ShieldCheck size={14}/> دسترسی کنترل‌شده</span></div></div><div className="community-hero-art"><span><Users size={31}/></span><i/><b/></div></section>
  <div className="community-privacy"><LockKeyhole size={16}/> محتوای خصوصی و گفت‌وگوهای محدود فقط برای اعضای مجاز نمایش داده می‌شوند؛ کنترل دسترسی نهایی باید در سرور اجرا شود.</div>
  <section className="community-actions"><div><b>جامعهٔ تخصصی شما</b><p>گفت‌وگوهای مرتبط با علاقه‌مندی‌ها و حوزه فعالیتتان را کشف کنید.</p></div><button type="button" onClick={()=>{setShowComposer(true);setNotice("")}}><Plus size={16}/> نوشتن موضوع</button></section>
  <section className="community-browser"><div className="community-browser-top"><div className="community-tabs"><button type="button" className={activeTab==="discussions"?"active":""} aria-pressed={activeTab==="discussions"} onClick={()=>setActiveTab("discussions")}>گفت‌وگوها</button><button type="button" className={activeTab==="topics"?"active":""} aria-pressed={activeTab==="topics"} onClick={()=>setActiveTab("topics")}>موضوعات</button></div><label className="community-search"><Search size={16}/><input aria-label="جست‌وجو در گفت‌وگوهای جامعه" value={query} onChange={e=>setQuery(e.target.value)} placeholder="جست‌وجو در موضوعات..."/></label></div>
   {activeTab==="topics"?<div className="community-topic-grid">{topics.slice(1).map((name,i)=>{const Icon=topicIcons[i+1]||MessageCircle;return <button key={name} aria-pressed={topic===name} onClick={()=>{setTopic(name);setActiveTab("discussions")}}><span><Icon size={19}/></span><b>{name}</b><small>مشاهده گفت‌وگوهای این حوزه</small></button>})}</div>:<><div className="community-topic-filters">{topics.map(x=><button key={x} className={topic===x?"active":""} aria-pressed={topic===x} onClick={()=>setTopic(x)}>{x}</button>)}</div>{filtered.length===0?<div className="community-empty" role="status" aria-live="polite"><span><MessageCircle size={29}/></span><b>{query.trim()||topic!==topics[0]?"گفت‌وگویی با این مشخصات پیدا نشد":"هنوز گفت‌وگویی برای نمایش وجود ندارد"}</b><p>با اتصال سرویس جامعه، موضوعات و گفت‌وگوهای قابل دسترس شما در این بخش نمایش داده می‌شوند.</p><small>هیچ بحث یا فعالیت ساختگی نمایش داده نمی‌شود.</small></div>:<div className="community-discussion-list">{filtered.map(item=><article key={item.id}><b>{item.title}</b><p>{item.body}</p></article>)}</div>}</>}
  </section>
  {draft&&<div className="community-draft"><span>پیش‌نویس محلی</span><b>{draft.title}</b><p>{draft.body}</p><button onClick={()=>setDraft(null)}><X size={13}/> حذف پیش‌نویس</button></div>}
  {notice&&<p className="community-notice" role="status">{notice}</p>}
  {showComposer&&<div className="community-modal-backdrop" role="presentation" onClick={()=>setShowComposer(false)}><form className="community-composer" role="dialog" aria-modal="true" aria-labelledby="community-composer-title" onSubmit={saveDraft} onClick={e=>e.stopPropagation()}><div className="community-composer-head"><div><b id="community-composer-title">ایجاد موضوع تازه</b><small>این نسخه فقط پیش‌نویس محلی ایجاد می‌کند.</small></div><button type="button" onClick={()=>setShowComposer(false)} aria-label="بستن"><X size={18}/></button></div><label>عنوان موضوع<input value={title} onChange={e=>setTitle(e.target.value)} required maxLength={100} placeholder="موضوع گفت‌وگو را بنویسید"/></label><label>شرح موضوع<textarea value={body} onChange={e=>setBody(e.target.value)} required rows={5} maxLength={1200} placeholder="مسئله یا پرسش خود را توضیح دهید..."/></label><div className="community-composer-actions"><button type="button" onClick={()=>setShowComposer(false)}>انصراف</button><button type="submit">ذخیره پیش‌نویس</button></div></form></div>}
 </div>;
}
