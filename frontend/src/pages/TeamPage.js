import { useState } from "react";
import { Search, Users, SlidersHorizontal, Code2, Palette, BriefcaseBusiness, BarChart3, ShieldCheck, RotateCcw, UserRoundSearch } from "lucide-react";
const fields=["همه حوزه‌ها","برنامه‌نویسی و فناوری","طراحی و تجربه کاربری","کسب‌وکار و مدیریت","بازاریابی و فروش","مالی و تحلیل داده"];
const modes=["همه شیوه‌ها","حضوری","دورکاری","ترکیبی"];
export default function TeamPage(){
 const [query,setQuery]=useState("");
 const [field,setField]=useState(fields[0]);
 const [mode,setMode]=useState(modes[0]);
 const [skill,setSkill]=useState("");
 const [notice,setNotice]=useState("");
 const reset=()=>{setQuery("");setField(fields[0]);setMode(modes[0]);setSkill("");setNotice("")};
 return <div className="team-page">
  <section className="team-hero"><div><span className="team-kicker">همکاری هدفمند <i/></span><h1>تیم مناسب، از یک ارتباط درست شروع می‌شود.</h1><p>افراد را بر اساس مهارت، حوزه فعالیت و شیوه همکاری موردنیاز پروژه پیدا کنید.</p><div className="team-hero-points"><span><ShieldCheck size={14}/> نمایش بر اساس دسترسی</span><span><Users size={14}/> ارتباط حرفه‌ای</span></div></div><span className="team-hero-art"><Users size={32}/></span></section>
  <section className="team-search-panel"><div className="team-section-title"><div><span className="team-section-icon"><SlidersHorizontal size={17}/></span><div><h2>جست‌وجوی هم‌تیمی</h2><p>معیارهای همکاری موردنظرتان را مشخص کنید.</p></div></div><button type="button" aria-label="پاک‌کردن فیلترهای هم‌تیمی" onClick={reset}><RotateCcw size={14}/> پاک‌کردن فیلترها</button></div>
   <div className="team-filter-grid"><label className="team-field team-query"><span>جست‌وجو</span><div><Search size={16}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="نام، تخصص یا مهارت موردنیاز..."/></div></label>
    <label className="team-field"><span>حوزه فعالیت</span><select value={field} onChange={e=>setField(e.target.value)}>{fields.map(x=><option key={x}>{x}</option>)}</select></label>
    <label className="team-field"><span>شیوه همکاری</span><select value={mode} onChange={e=>setMode(e.target.value)}>{modes.map(x=><option key={x}>{x}</option>)}</select></label>
    <label className="team-field"><span>مهارت مشخص</span><input value={skill} onChange={e=>setSkill(e.target.value)} placeholder="مثلاً React، UI، فروش..."/></label>
   </div>
   <div className="team-search-footer"><span>فیلترها پس از اتصال فهرست اعضا روی داده‌های مجاز اعمال می‌شوند.</span><button type="button" onClick={()=>setNotice("برای نمایش افراد و نتایج جست‌وجو، سرویس اعضای مجاز باید متصل شود.")}>اعمال فیلترها <Search size={14}/></button></div>
   {notice&&<p className="team-notice" role="status" aria-live="polite">{notice}</p>}
  </section>
  <section className="team-results"><div className="team-results-heading"><div><h2>افراد پیشنهادی</h2><p>اعضایی که امکان همکاری با آن‌ها برای حساب شما فراهم است.</p></div><span aria-live="polite" aria-atomic="true">۰ عضو</span></div>
   <div className="team-empty" role="status" aria-live="polite"><span><UserRoundSearch size={29}/></span><b>هنوز عضوی برای نمایش وجود ندارد</b><p>پس از اتصال سرویس اعضا و دریافت اطلاعات مجاز، افراد متناسب با معیارهای شما در این بخش نمایش داده می‌شوند.</p><small>هیچ پروفایل یا نتیجهٔ ساختگی در این صفحه نمایش داده نمی‌شود.</small></div>
  </section>
  <section className="team-guidance"><div className="team-guidance-icon"><BriefcaseBusiness size={19}/></div><div><b>پیش از شروع همکاری، نیاز پروژه را روشن کنید</b><p>شرح مسئولیت، مهارت‌های ضروری، زمان موردنیاز و شیوهٔ ارتباط را مشخص کنید تا انتخاب هم‌تیمی دقیق‌تر باشد.</p></div><span><Code2 size={18}/><Palette size={18}/><BarChart3 size={18}/></span></section>
 </div>;
}
