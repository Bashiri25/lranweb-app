import { useEffect, useMemo, useState } from "react";
import { BriefcaseBusiness, Check, Eye, EyeOff, Plus, Save, ShieldCheck, Sparkles, Trash2, UserRound, X } from "lucide-react";

const emptyExperience={title:"",organization:"",description:""};
export default function ProfilePage(){
 const [details,setDetails]=useState({name:"",headline:"",bio:"",city:""});
 const [skills,setSkills]=useState([]);
 const [skillInput,setSkillInput]=useState("");
 const [experiences,setExperiences]=useState([]);
 const [experience,setExperience]=useState(emptyExperience);
 const [showExperienceForm,setShowExperienceForm]=useState(false);
 const [visibility,setVisibility]=useState("private");
 const [contactVisible,setContactVisible]=useState(false);
 const [saved,setSaved]=useState(false);
 const [localDraftAvailable,setLocalDraftAvailable]=useState(false);
 const [storageNotice,setStorageNotice]=useState("");
 useEffect(()=>{
  try{setLocalDraftAvailable(Boolean((window.localStorage.getItem("khalghideh-profile-draft")||window.localStorage.getItem("ideafarin-profile-draft"))));}
  catch{setStorageNotice("ذخیره‌سازی محلی در این مرورگر در دسترس نیست.");}
 },[]);
 const saveToDevice=()=>{
  try{
   window.localStorage.setItem("khalghideh-profile-draft",JSON.stringify({details,skills,experiences,visibility,contactVisible,savedAt:new Date().toISOString()}));
   setLocalDraftAvailable(true);setSaved(true);setStorageNotice("پیش‌نویس فقط روی همین دستگاه ذخیره شد.");
  }catch{setStorageNotice("ذخیره‌سازی انجام نشد؛ فضای مرورگر یا مجوز ذخیره‌سازی را بررسی کنید.");}
 };
 const restoreFromDevice=()=>{
  try{
   const raw=window.localStorage.getItem("ideafarin-profile-draft");if(!raw)return;
   const draft=JSON.parse(raw);
   if(!draft||typeof draft!=="object")throw new Error("invalid draft");
   setDetails({...{name:"",headline:"",bio:"",city:""},...(draft.details||{})});
   setSkills(Array.isArray(draft.skills)?draft.skills:[]);
   setExperiences(Array.isArray(draft.experiences)?draft.experiences:[]);
   setVisibility(["private","members","public"].includes(draft.visibility)?draft.visibility:"private");
   setContactVisible(Boolean(draft.contactVisible));setSaved(true);setStorageNotice("پیش‌نویس ذخیره‌شده از همین دستگاه بازیابی شد.");
  }catch{setStorageNotice("پیش‌نویس ذخیره‌شده قابل بازیابی نیست.");}
 };
 const clearDeviceDraft=()=>{
  try{window.localStorage.removeItem("khalghideh-profile-draft");window.localStorage.removeItem("ideafarin-profile-draft");setLocalDraftAvailable(false);setStorageNotice("پیش‌نویس ذخیره‌شده از این دستگاه پاک شد.");}
  catch{setStorageNotice("پاک‌کردن پیش‌نویس انجام نشد.");}
 };
 const completed=useMemo(()=>Object.values(details).filter(v=>v.trim()).length+skills.length+(experiences.length?1:0),[details,skills,experiences]);
 const update=(key,value)=>{setDetails(v=>({...v,[key]:value}));setSaved(false)};
 const addSkill=()=>{const value=skillInput.trim();if(value&&!skills.some(s=>s.toLowerCase()===value.toLowerCase())){setSkills(v=>[...v,value]);setSkillInput("");setSaved(false)}};
 const addExperience=()=>{if(!experience.title.trim())return;setExperiences(v=>[...v,{...experience,id:Date.now()}]);setExperience(emptyExperience);setShowExperienceForm(false);setSaved(false)};
 return <div className="profile-page">
  <section className="profile-hero"><div className="profile-hero-main"><div className="profile-avatar"><UserRound size={34}/></div><div><span className="profile-kicker">حساب کاربری <i/></span><h1>{details.name.trim()||"نام شما"}</h1><p>{details.headline.trim()||"عنوان حرفه‌ای یا حوزهٔ فعالیت شما"}</p><span className="profile-state"><span/> پروفایل شخصی</span></div></div><div className="profile-hero-side"><span className="profile-draft-icon"><Sparkles size={19}/></span><b>پیش‌نویس پروفایل</b><small>برای نگهداری تغییرات، پیش‌نویس را روی همین دستگاه ذخیره کنید.</small></div></section>
  <div className="profile-local-warning"><ShieldCheck size={17}/><span><b>ذخیره‌سازی محلی</b> اطلاعات این فرم به سرور ارسال نمی‌شود. فقط با انتخاب «ذخیره روی این دستگاه» نگهداری می‌شود و می‌توانید بعداً آن را بازیابی کنید.</span></div>
  <div className="profile-layout"><main className="profile-main-column">
   <section className="profile-card"><div className="profile-card-heading"><span className="profile-card-icon"><UserRound size={18}/></span><div><h2>اطلاعات پایه</h2><p>اطلاعاتی که برای معرفی شما استفاده می‌شود.</p></div></div><div className="profile-form-grid"><label className="profile-field"><span>نام نمایشی</span><input value={details.name} onChange={e=>update("name",e.target.value)} placeholder="نامی که دیگران ببینند"/></label><label className="profile-field"><span>عنوان یا حوزهٔ فعالیت</span><input value={details.headline} onChange={e=>update("headline",e.target.value)} placeholder="مثلاً توسعه‌دهندهٔ وب"/></label><label className="profile-field profile-field-wide"><span>معرفی کوتاه</span><textarea rows="4" value={details.bio} onChange={e=>update("bio",e.target.value)} placeholder="دربارهٔ علاقه‌مندی‌ها، تجربه و زمینهٔ همکاری خود بنویسید."/></label><label className="profile-field"><span>شهر <small>اختیاری</small></span><input value={details.city} onChange={e=>update("city",e.target.value)} placeholder="شهر محل فعالیت"/></label></div></section>
   <section className="profile-card"><div className="profile-card-heading"><span className="profile-card-icon violet"><Sparkles size={18}/></span><div><h2>مهارت‌ها</h2><p>مهارت‌هایی را که واقعاً دارید اضافه کنید.</p></div></div><form className="profile-skill-form" onSubmit={e=>{e.preventDefault();addSkill()}}><input value={skillInput} onChange={e=>setSkillInput(e.target.value)} placeholder="نام مهارت را وارد کنید"/><button type="submit" disabled={!skillInput.trim()}><Plus size={16}/> افزودن مهارت</button></form>{skills.length?<div className="profile-skill-list">{skills.map(skill=><span key={skill}>{skill}<button aria-label={"حذف "+skill} onClick={()=>{setSkills(v=>v.filter(s=>s!==skill));setSaved(false)}}><X size={13}/></button></span>)}</div>:<div className="profile-inline-empty">هنوز مهارتی اضافه نشده است.</div>}</section>
   <section className="profile-card"><div className="profile-card-heading"><span className="profile-card-icon blue"><BriefcaseBusiness size={18}/></span><div><h2>سوابق و تجربه‌ها</h2><p>سوابق تحصیلی، شغلی یا پروژه‌های مرتبط را وارد کنید.</p></div><button className="profile-add-button" onClick={()=>setShowExperienceForm(v=>!v)}><Plus size={15}/> افزودن سابقه</button></div>
    {showExperienceForm&&<div className="profile-experience-form"><label className="profile-field"><span>عنوان سابقه *</span><input value={experience.title} onChange={e=>setExperience(v=>({...v,title:e.target.value}))} placeholder="عنوان نقش یا تجربه"/></label><label className="profile-field"><span>مجموعه یا محل فعالیت</span><input value={experience.organization} onChange={e=>setExperience(v=>({...v,organization:e.target.value}))} placeholder="نام مجموعه (اختیاری)"/></label><label className="profile-field profile-field-wide"><span>توضیحات</span><textarea rows="3" value={experience.description} onChange={e=>setExperience(v=>({...v,description:e.target.value}))} placeholder="شرح کوتاه مسئولیت‌ها یا دستاوردها"/></label><div className="profile-form-actions"><button onClick={addExperience} disabled={!experience.title.trim()}><Check size={15}/> افزودن</button><button className="cancel" onClick={()=>{setShowExperienceForm(false);setExperience(emptyExperience)}}>انصراف</button></div></div>}
    {experiences.length?<div className="profile-experience-list">{experiences.map(item=><article key={item.id}><span className="profile-experience-mark"><BriefcaseBusiness size={16}/></span><div><b>{item.title}</b><small>{item.organization||"محل فعالیت مشخص نشده"}</small>{item.description&&<p>{item.description}</p>}</div><button aria-label="حذف سابقه" onClick={()=>{setExperiences(v=>v.filter(x=>x.id!==item.id));setSaved(false)}}><Trash2 size={15}/></button></article>)}</div>:<div className="profile-inline-empty">هنوز سابقه‌ای ثبت نشده است.</div>}
   </section>
  </main><aside className="profile-side-column"><section className="profile-card profile-status-card"><div className="profile-card-heading"><span className="profile-card-icon"><ShieldCheck size={18}/></span><div><h2>وضعیت تکمیل اطلاعات</h2><p>بر اساس فیلدهای همین پیش‌نویس</p></div></div><div className="profile-status-number">{completed}<small> مورد دارای اطلاعات</small></div><div className="profile-status-track"><i style={{width:Math.min(100,completed/7*100)+"%"}}/></div><small className="profile-status-caption">این شاخص فقط وضعیت فرم فعلی را نشان می‌دهد و وضعیت حساب ثبت‌شده نیست.</small></section>
   <section className="profile-card"><div className="profile-card-heading"><span className="profile-card-icon violet"><Eye size={18}/></span><div><h2>حریم خصوصی</h2><p>تنظیمات نمایشی محلی</p></div></div><label className="profile-setting-row"><span><b>نمایش پروفایل</b><small>وضعیت انتخابی در این پیش‌نمایش</small></span><select value={visibility} onChange={e=>{setVisibility(e.target.value);setSaved(false)}}><option value="private">خصوصی</option><option value="members">فقط اعضا</option><option value="public">عمومی</option></select></label><label className="profile-setting-row"><span><b>نمایش راه تماس</b><small>اطلاعات تماس در این صفحه دریافت نمی‌شود.</small></span><input type="checkbox" checked={contactVisible} onChange={e=>{setContactVisible(e.target.checked);setSaved(false)}}/></label><div className="profile-privacy-note"><EyeOff size={15}/> این گزینه‌ها هنوز روی دسترسی واقعی سایر کاربران اثری ندارند.</div></section>
   <section className="profile-save-card"><div><Save size={17}/><b>پیش‌نویس شما</b></div><p>{saved?"وضعیت پیش‌نویس به‌روز است.":"اطلاعات را در حافظهٔ همین دستگاه نگه دارید تا بعداً بازیابی کنید."}</p><button onClick={saveToDevice}><Save size={15}/> ذخیره روی این دستگاه</button>{localDraftAvailable&&<><button className="profile-restore-button" onClick={restoreFromDevice}><Check size={15}/> بازیابی پیش‌نویس ذخیره‌شده</button><button className="profile-clear-button" onClick={clearDeviceDraft}><Trash2 size={14}/> حذف پیش‌نویس دستگاه</button></>}{storageNotice&&<small className="profile-storage-notice" role="status">{storageNotice}</small>}</section>
  </aside></div>
 </div>;
}
