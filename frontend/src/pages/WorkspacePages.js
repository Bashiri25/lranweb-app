import { NavLink } from "react-router-dom";
import { useState } from "react";
import {
  Activity,
  Bookmark,
  BriefcaseBusiness,
  ChevronLeft,
  LayoutDashboard,
  Search,
  ShieldCheck,
  ShoppingBag,
  WalletCards,
  X,
  Filter,
  Grid2X2,
  List,
  ArrowUpDown,
  Store,
  PackageSearch,
  BadgeCheck,
  CircleDollarSign,
  FileText,
  Info,
  ChevronDown,
  Plus,
  UsersRound,
  KeyRound,
  Boxes,
  ClipboardList,
  UserPlus,
  LockKeyhole,
  ArrowLeftRight,
  Building
} from "lucide-react";

export function MarketplacePage(){
 const [section,setSection]=useState('محصولات');
 const [category,setCategory]=useState('همه دسته‌ها');
 const [query,setQuery]=useState('');
 const [sort,setSort]=useState('مرتبط‌ترین');
 const [filtersOpen,setFiltersOpen]=useState(false);
 const [view,setView]=useState('grid');
 const categories=['همه دسته‌ها','کالای دیجیتال','خانه و زندگی','مد و پوشاک','ابزار و تجهیزات','هنر و صنایع‌دستی'];
 return <div className="market-page">
  <section className="page-intro market-heading"><div><span className="eyebrow">بازار یکپارچه</span><h1>بازار محصولات و خدمات</h1><p>محصولات، فروشگاه‌ها و خدمات را در یک فضای قابل مقایسه پیدا کن.</p></div><div className="market-trust"><ShieldCheck size={17}/><span>عرضه‌کنندگان پس از بررسی فعال می‌شوند</span></div></section>
  <div className="market-tabs">{['محصولات','فروشگاه‌ها','خدمات'].map(item=><button key={item} className={section===item?'active':''} onClick={()=>setSection(item)}>{item==='محصولات'?<PackageSearch size={16}/>:item==='فروشگاه‌ها'?<Store size={16}/>:<BriefcaseBusiness size={16}/>} {item}</button>)}</div>
  <div className="market-shortcuts"><NavLink to="/stores"><Store size={14}/> مشاهده فهرست فروشگاه‌ها</NavLink><NavLink to="/product"><PackageSearch size={14}/> نمونه ساختار مقایسه محصول</NavLink></div>
  <section className="market-search-panel"><label className="market-search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder={section==='محصولات'?'نام محصول، برند یا مدل را جست‌وجو کن':section==='فروشگاه‌ها'?'نام فروشگاه را جست‌وجو کن':'نام خدمت یا تخصص را جست‌وجو کن'}/>{query&&<button onClick={()=>setQuery('')} aria-label="پاک کردن جست‌وجو"><X size={15}/></button>}</label><button className={'secondary-button filter-trigger'+(filtersOpen?' is-open':'')} onClick={()=>setFiltersOpen(!filtersOpen)}><Filter size={15}/> فیلترها <ChevronDown size={14}/></button></section>
  <section className="market-controls"><div className="category-pills">{categories.map(item=><button key={item} onClick={()=>setCategory(item)} className={category===item?'selected':''}>{item}</button>)}</div><div className="market-view-controls"><label className="sort-control"><ArrowUpDown size={14}/><select value={sort} onChange={e=>setSort(e.target.value)}><option>مرتبط‌ترین</option><option>جدیدترین</option><option>ارزان‌ترین</option><option>گران‌ترین</option></select></label><div className="view-switch"><button aria-label="نمای شبکه‌ای" className={view==='grid'?'active':''} onClick={()=>setView('grid')}><Grid2X2 size={15}/></button><button aria-label="نمای فهرستی" className={view==='list'?'active':''} onClick={()=>setView('list')}><List size={16}/></button></div></div></section>
  {filtersOpen&&<section className="market-filter-panel"><div><b>محدوده قیمت</b><span>پس از اتصال داده‌های بازار قابل اعمال خواهد بود.</span></div><div><b>ویژگی‌های عرضه</b><span>موجود، دارای ضمانت، امکان ارسال و فروش عمده</span></div><div><b>اعتبار فروشگاه</b><span>فقط فروشگاه‌های تأییدشده یا دارای سابقه معتبر</span></div></section>}
  <section className="market-empty"><span className="market-empty-icon">{section==='محصولات'?<PackageSearch size={25}/>:section==='فروشگاه‌ها'?<Store size={25}/>:<BriefcaseBusiness size={25}/>}</span><h2>{query?'نتیجه‌ای برای نمایش وجود ندارد':'آماده‌سازی فهرست '+section}</h2><p>{query?'جست‌وجو و فیلترها پس از اتصال به سرویس بازار روی داده‌های واقعی اعمال می‌شوند.':'برای جلوگیری از نمایش اطلاعات ساختگی، تا اتصال API هیچ محصول، فروشگاه یا قیمت نمونه‌ای نمایش داده نمی‌شود.'}</p><div className="market-empty-note"><Info size={15}/> اطلاعات قیمت، موجودی و اعتبار فقط از داده‌های تأییدشده نمایش داده خواهند شد.</div></section>
 </div>;
}

export function StoreDirectoryPage(){
 const [term,setTerm]=useState('');
 const [status,setStatus]=useState('همه فروشگاه‌ها');
 const [sort,setSort]=useState('پیشنهادی');
 return <div className="store-directory">
  <section className="page-intro market-heading"><div><span className="eyebrow">بازار فروشندگان</span><h1>فروشگاه‌ها</h1><p>فروشگاه‌ها را بر اساس نام، دسته فعالیت و وضعیت تأیید بررسی کن.</p></div><span className="investment-heading-icon"><Store size={23}/></span></section>
  <div className="store-tools"><label className="market-search"><Search size={17}/><input value={term} onChange={e=>setTerm(e.target.value)} placeholder="جست‌وجوی نام یا شناسه فروشگاه"/></label><label className="sort-control"><ArrowUpDown size={14}/><select value={sort} onChange={e=>setSort(e.target.value)}><option>پیشنهادی</option><option>تازه‌ترین</option><option>بالاترین اعتبار</option></select></label></div>
  <div className="store-status-tabs">{['همه فروشگاه‌ها','تأییدشده‌ها','فروشگاه‌های جدید'].map(x=><button key={x} className={status===x?'selected':''} onClick={()=>setStatus(x)}>{x}</button>)}</div>
  <section className="store-empty"><span className="store-empty-icon"><Store size={26}/></span><h2>{term?'فروشگاهی با این مشخصات پیدا نشد':'هنوز فروشگاه فعالی برای نمایش وجود ندارد'}</h2><p>فهرست فروشگاه‌ها پس از اتصال سرویس بازار و تأیید وضعیت انتشار از اطلاعات واقعی پُر می‌شود. اطلاعات هویتی مالک فروشگاه عمومی نخواهد بود.</p><div className="store-privacy"><ShieldCheck size={15}/> فقط نام عمومی، شناسه و اطلاعاتی که فروشگاه مجاز کرده نمایش داده می‌شود.</div><NavLink to="/market" className="secondary-button"><ShoppingBag size={15}/> بازگشت به بازار محصولات</NavLink></section>
 </div>;
}
export function ProductComparisonPage(){
 const [offerSort,setOfferSort]=useState('قیمت نهایی');
 const [tab,setTab]=useState('عرضه‌های فروشندگان');
 const tabDetails={
  'عرضه‌های فروشندگان':{title:'عرضه معتبری برای مقایسه ثبت نشده است',description:'پس از ثبت و تأیید عرضه فروشندگان، قیمت کالا، هزینه ارسال، موجودی، ضمانت و اعتبار فروشگاه در این بخش قابل مقایسه خواهد بود.'},
  'مشخصات فنی':{title:'مشخصات فنی هنوز ثبت نشده است',description:'ویژگی‌های فنی فقط پس از ثبت اطلاعات معتبر محصول و بررسی آن‌ها نمایش داده می‌شوند.'},
  'نظرات خریداران':{title:'هنوز نظری از خریداران ثبت نشده است',description:'ثبت نظر فقط برای خریداران دارای سفارش معتبر و تحویل‌شده فعال خواهد شد.'},
  'پرسش و پاسخ':{title:'پرسشی برای این محصول ثبت نشده است',description:'با فعال‌شدن سرویس پرسش و پاسخ، پرسش‌ها و پاسخ‌های مرتبط با همین محصول در این بخش نمایش داده می‌شوند.'}
 };
 const activeTabDetails=tabDetails[tab];
 return <div className="product-detail-page">
  <div className="product-breadcrumb"><NavLink to="/market">بازار محصولات</NavLink><ChevronLeft size={13}/><span>صفحه محصول</span></div>
  <section className="product-detail-top">
   <div className="product-gallery-empty"><span><PackageSearch size={32}/></span><b>تصاویر محصول پس از ثبت کالا نمایش داده می‌شوند</b></div>
   <div className="product-summary"><span className="eyebrow">جزئیات محصول</span><h1>صفحه مقایسه و بررسی محصول</h1><p>در این صفحه مشخصات یک محصول اصلی از عرضه‌های فروشندگان جدا نگهداری می‌شود؛ هر فروشگاه قیمت، موجودی، ضمانت و شرایط ارسال مستقل دارد.</p><div className="product-facts"><div><small>شناسه محصول</small><b>پس از انتخاب محصول</b></div><div><small>وضعیت موجودی</small><b>نیازمند داده معتبر</b></div><div><small>امتیاز محصول</small><b>پس از ثبت نظر خریداران</b></div></div><div className="product-actions"><button className="secondary-button" type="button" disabled title="ذخیره محصول پس از اتصال حساب کاربری فعال می‌شود"><Bookmark size={15}/> ذخیره محصول</button><button className="secondary-button" type="button" disabled title="گزارش محصول پس از اتصال سرویس پشتیبانی فعال می‌شود"><ShieldCheck size={15}/> گزارش مشکل</button></div></div>
  </section>
  <section className="product-tabs" aria-label="بخش‌های اطلاعات محصول">{Object.keys(tabDetails).map(x=><button type="button" key={x} aria-pressed={tab===x} className={tab===x?'active':''} onClick={()=>setTab(x)}>{x}</button>)}</section>
  <section className="seller-offers" aria-live="polite">
   <div className="seller-offers-head"><div><h2>{tab}</h2><p>{tab==='عرضه‌های فروشندگان'?'قیمت و شرایط هر عرضه جداگانه بررسی می‌شود.':'اطلاعات این بخش پس از ثبت و تأیید داده‌های واقعی نمایش داده خواهد شد.'}</p></div>{tab==='عرضه‌های فروشندگان'&&<label className="sort-control"><ArrowUpDown size={14}/><select aria-label="مرتب‌سازی عرضه‌ها" value={offerSort} onChange={e=>setOfferSort(e.target.value)}><option>قیمت نهایی</option><option>قیمت کالا</option><option>اعتبار فروشگاه</option><option>زمان ارسال</option></select></label>}</div>
   <div className="offer-empty"><Store size={23}/><b>{activeTabDetails.title}</b><span>{activeTabDetails.description}</span></div>
  </section>
  <section className="comparison-rules"><div><ShieldCheck size={17}/><b>مقایسه منصفانه</b><p>قیمت نهایی با هزینه ارسال قابل محاسبه نمایش داده می‌شود. عرضه ناموجود یا تعلیق‌شده در پیشنهاد خرید قرار نمی‌گیرد.</p></div><div><BadgeCheck size={17}/><b>نظر خریدار واقعی</b><p>ثبت نظر خرید فقط برای سفارش معتبر و تحویل‌شده فعال می‌شود؛ امتیاز فروشگاه از امتیاز محصول جداست.</p></div></section>
 </div>;
}

export function MyStoresPage(){
 const [activeTab,setActiveTab]=useState('نمای کلی');
 const [showCreate,setShowCreate]=useState(false);
 const [storeName,setStoreName]=useState('');
 const [storeType,setStoreType]=useState('شخص حقیقی');
 const [storeSlug,setStoreSlug]=useState('');
 const [notice,setNotice]=useState('');
 const [draft,setDraft]=useState(null);
 const [memberEmail,setMemberEmail]=useState('');
 const [memberPermission,setMemberPermission]=useState('مدیریت محصولات');
 const [memberPreview,setMemberPreview]=useState(null);
 const [productName,setProductName]=useState('');
 const [productPreview,setProductPreview]=useState('');
 const [ownerTarget,setOwnerTarget]=useState('');
 const tabs=['نمای کلی','اطلاعات فروشگاه','محصولات','موجودی','اعضای فروشگاه','مجوزها','انتقال مالکیت'];
 const createDraft=(e)=>{e.preventDefault();const normalizedSlug=storeSlug.trim().toLowerCase();if(!storeName.trim()||!normalizedSlug){setNotice('نام فروشگاه و شناسهٔ پیشنهادی را وارد کن.');return;}if(!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(normalizedSlug)){setNotice('شناسه باید فقط شامل حروف انگلیسی کوچک، عدد و خط تیرهٔ میان واژه‌ها باشد.');return;}setDraft({name:storeName.trim(),slug:normalizedSlug,type:storeType});setShowCreate(false);setNotice('پیش‌نویس محلی ساخته شد؛ هنوز در سرور ذخیره نشده است.');};
 const addMember=(e)=>{e.preventDefault();if(memberEmail.trim())setMemberPreview({email:memberEmail.trim(),permission:memberPermission});};
 return <div className="my-stores-page">
  <section className="page-intro store-manager-heading"><div><span className="eyebrow">مدیریت کسب‌وکار</span><h1>فروشگاه‌های من</h1><p>از همین پنل، فروشگاه‌ها، محصولات، موجودی و دسترسی همکارانت را مدیریت کن.</p></div><button className="primary-button" onClick={()=>{setShowCreate(!showCreate);setNotice('');}}><Plus size={16}/> ایجاد فروشگاه</button></section>
  {notice&&<div className="local-preview-notice" role="status" aria-live="polite"><Info size={15}/>{notice}</div>}
  {showCreate&&<form className="create-store-panel" onSubmit={createDraft}><div className="panel-title"><div><h2>ایجاد فروشگاه جدید</h2><p>هر عضو می‌تواند بیش از یک فروشگاه داشته باشد.</p></div><button type="button" className="icon-button" onClick={()=>setShowCreate(false)} aria-label="بستن"><X size={16}/></button></div><div className="store-form-grid"><label>نام عمومی فروشگاه<input required value={storeName} onChange={e=>setStoreName(e.target.value)} placeholder="مثلاً فروشگاه من"/></label><label>نوع مالکیت<select value={storeType} onChange={e=>setStoreType(e.target.value)}><option>شخص حقیقی</option><option>شخص حقوقی</option></select></label><label>شناسه پیشنهادی انگلیسی<input required value={storeSlug} onChange={e=>setStoreSlug(e.target.value)} placeholder="my-store" dir="ltr"/></label></div><div className="form-footnote"><ShieldCheck size={14}/> اطلاعات هویتی مالک عمومی نمی‌شود. فعال‌سازی فروشگاه منوط به تکمیل مدارک و بررسی پلتفرم است.</div><div className="form-actions"><button className="primary-button" type="submit">ساخت پیش‌نویس</button><button className="secondary-button" type="button" onClick={()=>setShowCreate(false)}>انصراف</button></div></form>}
  <section className="store-manager-summary"><article><span><Store size={17}/></span><div><small>فروشگاه‌های شما</small><b>{draft?'۱ پیش‌نویس محلی':'۰ فروشگاه متصل'}</b></div></article><article><span><PackageSearch size={17}/></span><div><small>محصولات ثبت‌شده</small><b>داده‌ای دریافت نشده</b></div></article><article><span><UsersRound size={17}/></span><div><small>اعضای دارای دسترسی</small><b>داده‌ای دریافت نشده</b></div></article></section>
  {draft&&<section className="store-draft-card"><div className="store-draft-symbol"><Store size={21}/></div><div className="store-draft-copy"><b>{draft.name}</b><span dir="ltr">/{draft.slug}</span><small>{draft.type} · پیش‌نویس محلی، ذخیره‌نشده در سرور</small></div><span className="draft-status">پیش‌نویس</span></section>}
  <section className="store-manager-layout"><aside className="store-manager-nav">{tabs.map((tab,i)=>{const icons=[LayoutDashboard,Building,PackageSearch,Boxes,UsersRound,KeyRound,ArrowLeftRight];const Icon=icons[i];return <button type="button" key={tab} aria-pressed={activeTab===tab} onClick={()=>setActiveTab(tab)} className={activeTab===tab?'active':''}><Icon size={16}/>{tab}<ChevronLeft size={14}/></button>})}</aside>
   <div className="store-manager-content">
    {activeTab==='نمای کلی'&&<><div className="panel-title"><div><h2>مرکز مدیریت فروشگاه</h2><p>وضعیت و ابزارهای اصلی کسب‌وکار در یک نگاه.</p></div></div><div className="store-tools-grid"><button onClick={()=>setActiveTab('اطلاعات فروشگاه')}><Building size={19}/><b>اطلاعات فروشگاه</b><span>نام، شناسه، معرفی و تنظیمات عمومی</span></button><button onClick={()=>setActiveTab('محصولات')}><PackageSearch size={19}/><b>مدیریت محصولات</b><span>ثبت، ویرایش و وضعیت انتشار کالاها</span></button><button onClick={()=>setActiveTab('موجودی')}><Boxes size={19}/><b>انبار و موجودی</b><span>تنوع کالا و گردش موجودی</span></button><button onClick={()=>setActiveTab('اعضای فروشگاه')}><UserPlus size={19}/><b>اعضای فروشگاه</b><span>دعوت همکار و تعیین دسترسی</span></button><button onClick={()=>setActiveTab('مجوزها')}><KeyRound size={19}/><b>مجوزهای دسترسی</b><span>اصل حداقل دسترسی برای هر عضو</span></button><button onClick={()=>setActiveTab('انتقال مالکیت')}><ArrowLeftRight size={19}/><b>انتقال مالکیت</b><span>فرایند امن و قابل پیگیری انتقال</span></button></div><div className="manager-security-note"><LockKeyhole size={17}/><div><b>دسترسی‌ها در سمت سرور کنترل می‌شوند</b><p>مخفی‌کردن دکمه‌ها به‌تنهایی امنیت ایجاد نمی‌کند. هر عملیات باید با بررسی مالکیت و مجوز همان فروشگاه در بک‌اند تأیید شود.</p></div></div></>}
    {activeTab==='اطلاعات فروشگاه'&&<><div className="panel-title"><div><h2>اطلاعات و هویت عمومی فروشگاه</h2><p>اطلاعات نمایشی را از مدارک هویتی مالک جدا نگه می‌داریم.</p></div></div><div className="manager-info-grid"><div><small>نام و شناسه عمومی</small><b>پس از انتخاب فروشگاه</b></div><div><small>نوع مالکیت</small><b>حقیقی یا حقوقی</b></div><div><small>وضعیت بررسی</small><b>پیش‌نویس / در انتظار بررسی / فعال</b></div><div><small>نشانی عمومی</small><b>دامنه یکتای فروشگاه</b></div></div><p className="manager-muted">ویرایش اطلاعات فقط برای مالک یا عضو دارای مجوز مربوطه فعال خواهد شد.</p></>}
    {activeTab==='محصولات'&&<><div className="panel-title"><div><h2>محصولات فروشگاه</h2><p>محصول پایه از عرضه و قیمت فروشگاه جداست.</p></div></div><form className="inline-create-form" onSubmit={e=>{e.preventDefault();setProductPreview(productName.trim());}}><input aria-label="عنوان محصول برای پیش‌نویس محلی" required value={productName} onChange={e=>setProductName(e.target.value)} placeholder="عنوان محصول برای پیش‌نویس محلی"/><button className="primary-button" type="submit"><Plus size={15}/> افزودن پیش‌نویس</button></form>{productPreview&&<div className="local-item-preview" role="status"><PackageSearch size={16}/><span>{productPreview}</span><small>پیش‌نویس محلی همین صفحه؛ هنوز در فروشگاه یا سرور ثبت نشده</small></div>}<div className="manager-empty"><PackageSearch size={22}/><b>فهرست محصولات از سرور دریافت نشده است</b><span>پس از اتصال API، وضعیت بررسی، تنوع، قیمت، عرضه و انتشار در این بخش مدیریت می‌شود.</span></div></>}
    {activeTab==='موجودی'&&<><div className="panel-title"><div><h2>موجودی و انبار</h2><p>موجودی هر تنوع محصول به‌صورت مستقل و تراکنشی نگهداری می‌شود.</p></div></div><div className="inventory-policy-grid"><div><b>رزرو اتمیک</b><span>جلوگیری از فروش بیش از موجودی در سفارش‌های هم‌زمان</span></div><div><b>گردش موجودی</b><span>ثبت علت، مقدار و مرجع هر افزایش یا کاهش</span></div><div><b>عدم موجودی منفی</b><span>اعتبارسنجی سمت سرور و قفل مناسب تراکنش</span></div></div><div className="manager-empty"><Boxes size={22}/><b>هنوز داده انبار متصل نیست</b><span>هیچ عدد موجودی ساختگی در این صفحه نمایش داده نمی‌شود.</span></div></>}
    {activeTab==='اعضای فروشگاه'&&<><div className="panel-title"><div><h2>اعضای فروشگاه</h2><p>همکاران فقط به همان فروشگاه و وظایف واگذارشده دسترسی خواهند داشت.</p></div></div><form className="inline-create-form" onSubmit={addMember}><input aria-label="ایمیل عضو برای پیش‌نمایش دعوت" type="email" required value={memberEmail} onChange={e=>setMemberEmail(e.target.value)} placeholder="ایمیل عضو"/><select value={memberPermission} onChange={e=>setMemberPermission(e.target.value)}><option>مدیریت محصولات</option><option>مدیریت سفارش‌ها</option><option>مدیریت موجودی</option><option>پشتیبانی مشتریان</option><option>مشاهده گزارش‌ها</option></select><button className="primary-button" type="submit"><UserPlus size={15}/> پیش‌نمایش دعوت</button></form>{memberPreview&&<div className="local-item-preview" role="status"><UsersRound size={16}/><span>{memberPreview.email}</span><small>{memberPreview.permission} · فقط پیش‌نمایش محلی؛ دعوت ارسال نشده</small></div>}<div className="manager-empty"><UsersRound size={22}/><b>عضوی از سرور بارگذاری نشده است</b><span>دعوت واقعی، پذیرش عضو و لغو دسترسی پس از اتصال بک‌اند فعال می‌شود.</span></div></>}
    {activeTab==='مجوزها'&&<><div className="panel-title"><div><h2>مدل مجوزهای فروشگاه</h2><p>سمت سازمانی به‌تنهایی مجوز دسترسی ایجاد نمی‌کند.</p></div></div><div className="permission-matrix"><div><b>مالک فروشگاه</b><span>مدیریت کامل همان فروشگاه، مشروط به کنترل‌های امنیتی</span></div><div><b>مدیر فروشگاه</b><span>فقط مجوزهای صریح واگذارشده</span></div><div><b>مدیر محصولات</b><span>محصول و عرضه؛ بدون دسترسی مالی</span></div><div><b>مسئول سفارش‌ها</b><span>سفارش و ارسال؛ بدون تغییر مالکیت</span></div><div><b>حسابدار</b><span>گزارش‌های مالی مجاز؛ بدون دسترسی به اسرار ورود</span></div><div><b>پشتیبان</b><span>پیگیری درخواست‌ها؛ بدون مشاهده اطلاعات حساس پرداخت</span></div></div><div className="manager-security-note"><ShieldCheck size={17}/><div><b>مجوزهای دقیق و محدود به منبع</b><p>کنترل دسترسی با RBAC و ABAC، بررسی tenant/store ID، ثبت audit غیرقابل‌دست‌کاری و بازبینی دوره‌ای اجرا می‌شود.</p></div></div></>}
    {activeTab==='انتقال مالکیت'&&<><div className="panel-title"><div><h2>درخواست انتقال مالکیت</h2><p>انتقال مالکیت عملیات حساس است و با تأیید ساده یک فرم انجام نمی‌شود.</p></div></div><form className="ownership-request" onSubmit={e=>{e.preventDefault();setNotice('اطلاعات انتقال فقط به‌صورت پیش‌نویس محلی ثبت شد؛ هیچ مالکیتی منتقل نشده است.');}}><label>شناسه حساب مالک جدید<input aria-label="شناسه حساب مالک جدید" required value={ownerTarget} onChange={e=>setOwnerTarget(e.target.value)} placeholder="شناسه حساب تأییدشده"/></label><div className="form-footnote"><LockKeyhole size={14}/> احراز هویت مجدد، بررسی حقوقی، تسویه تعهدات و تأیید مالک فعلی و پذیرش مالک جدید لازم است.</div><button className="secondary-button" type="submit" disabled={!ownerTarget.trim()}>ثبت پیش‌نویس درخواست انتقال</button></form><div className="manager-empty"><ClipboardList size={22}/><b>درخواست انتقالی ثبت نشده است</b><span>پس از اتصال بک‌اند، گردش تأیید، رد، لغو و تاریخچه انتقال فعال می‌شود.</span></div></>}
   </div>
  </section>
 </div>;
}

export function InvestmentPage(){
 const [kind,setKind]=useState('همه مسیرها');
 const [expanded,setExpanded]=useState('سرمایه‌گذاری خرد');
 const [showGuide,setShowGuide]=useState('خرد');
 const methods=[
  {name:'سرمایه‌گذاری خرد',desc:'مناسب افرادی که می‌خواهند با مبلغ کمتر و در چارچوب حداقل و سقف تعیین‌شده در یک طرح مشارکت کنند.',detail:'در این مسیر، مبلغ ورود، سقف هر شخص، تعداد مشارکت‌کنندگان، زمان‌بندی تأمین سرمایه و حقوق هر مشارکت‌کننده باید از ابتدا روشن باشد. خرد بودن مبلغ به معنی کم‌ریسک یا تضمین‌شده بودن طرح نیست.',icon:CircleDollarSign,tone:'violet',tag:'مبالغ پایین‌تر'},
  {name:'سرمایه‌گذاری کلان',desc:'برای اشخاص یا مجموعه‌هایی که قصد بررسی تأمین مالی بزرگ‌تر، مشارکت راهبردی یا ورود به ساختار مالکیت پروژه را دارند.',detail:'بررسی موشکافانه مدل کسب‌وکار، صورت‌های مالی، ارزش‌گذاری، ساختار سهام، حاکمیت شرکتی، وثایق احتمالی، حقوق رأی و قراردادهای خروج در این مسیر اهمیت بیشتری دارد.',icon:BriefcaseBusiness,tone:'blue',tag:'مبالغ و تعهدات بزرگ‌تر'},
  {name:'مشارکت در سود',desc:'مشارکت بر اساس سهم قراردادی از سود واقعی و قابل تقسیم پروژه؛ نه سود ثابت یا تضمین‌شده.',detail:'تعریف سود خالص، هزینه‌های قابل کسر، زیان احتمالی، دوره محاسبه و گزارش‌دهی، زمان پرداخت و روش رسیدگی به اختلاف باید دقیق و مکتوب باشد.',icon:Activity,tone:'mint',tag:'وابسته به عملکرد'},
  {name:'تأمین مالی قراردادی',desc:'تأمین منابع برای اجرای پروژه با تعهدات بازپرداخت و شرایط مشخص و قابل ارزیابی.',detail:'اصل مبلغ، برنامه بازپرداخت، کارمزد یا نرخ مجاز، تضمین‌ها، اولویت طلبکاران، شرایط نکول و آثار تأخیر باید پیش از امضا بررسی شوند.',icon:WalletCards,tone:'amber',tag:'تعهدات مشخص'}
 ];
 const visible=kind==='همه مسیرها'?methods:methods.filter(m=>m.name===kind);
 const steps=[['۱','شناخت طرح','مسئله، مشتری، اندازه بازار، رقبا و مزیت راهکار را بررسی کن.'],['۲','بررسی تیم و اجرا','تجربه اعضای کلیدی، برنامه عملیاتی، زمان‌بندی و وابستگی‌ها را بسنج.'],['۳','تحلیل مالی و حقوقی','بودجه، جریان نقدی، ارزش‌گذاری، قرارداد، مجوزها و ریسک زیان را بخوان.'],['۴','تصمیم و پیگیری','فقط از مسیر قانونی و پس از رفع ابهام اقدام کن و گزارش‌ها را دوره‌ای پیگیری کن.']];
 return <div className="investment-premium-page">
  <section className="investment-premium-hero">
   <div className="investment-premium-copy"><span className="investment-premium-kicker"><span/> مرکز سرمایه‌گذاری و مشارکت</span><h1>از ایده‌های کوچک<br/><em>تا فرصت‌های بزرگ.</em></h1><p>در خلق ایده، مسیرهای مشارکت مالی برای پروژه‌ها در دو مقیاس خرد و کلان تعریف می‌شوند. هدف این بخش، ارائه اطلاعات روشن برای شناخت طرح، بررسی اسناد و تصمیم‌گیری آگاهانه است؛ نه وعده بازدهی قطعی.</p><div className="investment-hero-actions"><a href="#investment-paths">انتخاب مسیر سرمایه‌گذاری <ArrowLeft size={16}/></a><span><ShieldCheck size={15}/> بدون وعده سود تضمینی</span></div></div>
   <div className="investment-hero-visual" aria-hidden="true"><div className="investment-visual-ring ring-one"/><div className="investment-visual-ring ring-two"/><div className="investment-visual-core"><WalletCards size={48}/><span>مشارکت آگاهانه</span></div><div className="investment-visual-chip chip-top"><ShieldCheck size={15}/> شفافیت و بررسی</div><div className="investment-visual-chip chip-bottom"><FileText size={15}/> قرارداد روشن</div><i className="investment-visual-dot dot-one"/><i className="investment-visual-dot dot-two"/></div>
   <span className="investment-hero-index">KHALGH IDEH / INVEST</span>
  </section>
  <section className="investment-principles"><article><span><ShieldCheck size={19}/></span><div><b>اطلاعات قابل بررسی</b><small>ادعاها باید مستند باشند</small></div></article><article><span><FileText size={19}/></span><div><b>شرایط مکتوب</b><small>حقوق و تعهدات روشن</small></div></article><article><span><Activity size={19}/></span><div><b>شناخت ریسک</b><small>احتمال زیان را جدی بگیر</small></div></article></section>
  <section className="investment-premium-section" id="investment-paths"><div className="investment-premium-heading"><div><span className="investment-premium-overline">INVESTMENT PATHS</span><h2>دو مسیر اصلی سرمایه‌گذاری</h2><p>مقیاس مشارکت، مدارک موردنیاز و سطح بررسی هر فرصت باید متناسب با شرایط آن مشخص شود.</p></div><span className="investment-section-symbol"><WalletCards size={19}/></span></div>
   <div className="investment-path-grid">
    <article className="investment-path-card small-path"><span className="investment-path-label">برای مشارکت‌های کوچک‌تر</span><span className="investment-path-icon"><CircleDollarSign size={25}/></span><h3>سرمایه‌گذاری خرد</h3><p>مسیر مشارکت با مبالغ پایین‌تر و سقف مشخص برای هر فرد؛ مناسب طرح‌هایی که امکان تقسیم تأمین مالی میان چند مشارکت‌کننده را دارند.</p><ul><li>حداقل و حداکثر مبلغ هر مشارکت</li><li>سهم یا حق قراردادی هر فرد</li><li>زمان‌بندی تأمین و مصرف منابع</li><li>گزارش پیشرفت و ریسک‌های طرح</li></ul><button onClick={()=>{setKind('سرمایه‌گذاری خرد');setExpanded('سرمایه‌گذاری خرد');}}>جزئیات سرمایه‌گذاری خرد <ArrowLeft size={14}/></button></article>
    <article className="investment-path-card large-path"><span className="investment-path-label">برای مشارکت‌های بزرگ‌تر</span><span className="investment-path-icon"><Building size={25}/></span><h3>سرمایه‌گذاری کلان</h3><p>مسیر بررسی تأمین مالی بزرگ، مشارکت راهبردی یا ورود به ساختار مالکیت با ارزیابی عمیق‌تر مالی، حقوقی و اجرایی.</p><ul><li>ارزش‌گذاری و ساختار سهام</li><li>صورت‌های مالی و جریان نقدی</li><li>حقوق رأی و حاکمیت پروژه</li><li>قرارداد، وثایق و شرایط خروج</li></ul><button onClick={()=>{setKind('سرمایه‌گذاری کلان');setExpanded('سرمایه‌گذاری کلان');}}>جزئیات سرمایه‌گذاری کلان <ArrowLeft size={14}/></button></article>
   </div>
  </section>
  <section className="investment-guide-section"><div className="investment-premium-heading"><div><span className="investment-premium-overline">LEARN BEFORE INVEST</span><h2>راهنمای شناخت فرصت</h2><p>پیش از هر تصمیم، بدان چه اطلاعاتی باید از صاحب ایده یا مجری طرح دریافت کنی.</p></div></div>
   <div className="investment-guide-tabs"><button className={showGuide==='خرد'?'active':''} onClick={()=>setShowGuide('خرد')}>راهنمای سرمایه‌گذار خرد</button><button className={showGuide==='کلان'?'active':''} onClick={()=>setShowGuide('کلان')}>راهنمای سرمایه‌گذار کلان</button></div>
   {showGuide==='خرد'?<div className="investment-guide-panel"><h3>برای مشارکت خرد چه چیزهایی را بررسی کنم؟</h3><p>مبلغی را انتخاب کن که از دست‌دادن آن زندگی مالی‌ات را مختل نکند. کوچک بودن مبلغ، ریسک پروژه را از بین نمی‌برد.</p><div className="investment-guide-list"><span>۱. حداقل مبلغ، سقف مشارکت و کارمزدها</span><span>۲. سهم، حق قراردادی و نحوه محاسبه بازده احتمالی</span><span>۳. مدت پروژه و محدودیت انتقال یا خروج</span><span>۴. گزارش‌دهی، نحوه توزیع سود و احتمال زیان</span></div></div>:<div className="investment-guide-panel"><h3>برای مشارکت کلان چه چیزهایی را بررسی کنم؟</h3><p>در مبالغ بزرگ، بررسی مستقل حقوقی و مالی، اعتبارسنجی تیم و صحت‌سنجی داده‌های ارائه‌شده اهمیت ویژه دارد.</p><div className="investment-guide-list"><span>۱. مدل کسب‌وکار، بازار هدف و مزیت رقابتی</span><span>۲. صورت‌های مالی، بدهی‌ها، جریان نقدی و ارزش‌گذاری</span><span>۳. ساختار سهام، حقوق رأی و کنترل تصمیم‌ها</span><span>۴. وثایق، تعهدات، سناریوی شکست و راه خروج</span></div></div>}
  </section>
  <section className="investment-premium-section" id="investment-methods"><div className="investment-premium-heading"><div><span className="investment-premium-overline">PARTICIPATION MODELS</span><h2>مدل‌های قراردادی مشارکت</h2><p>این مدل‌ها جایگزین بررسی قرارداد و مقررات مربوط به هر طرح نیستند.</p></div><span className="investment-section-symbol"><FileText size={19}/></span></div>
   <div className="investment-premium-filters">{['همه مسیرها',...methods.map(m=>m.name)].map(item=><button key={item} className={kind===item?'selected':''} onClick={()=>setKind(item)}>{item}</button>)}</div>
   <div className="investment-premium-grid">{visible.map(({name,desc,detail,icon:Icon,tone,tag},i)=><article className={'investment-premium-card tone-'+tone+(expanded===name?' expanded':'')} key={name}><div className="investment-card-top"><span className="investment-card-icon"><Icon size={21}/></span><span className="investment-card-number">0{methods.findIndex(m=>m.name===name)+1}</span></div><span className="investment-card-tag">{tag}</span><h3>{name}</h3><p>{desc}</p>{expanded===name&&<div className="investment-card-detail">{detail}</div>}<button onClick={()=>setExpanded(expanded===name?'':name)}>{expanded===name?'بستن توضیحات':'جزئیات بیشتر'} <ChevronDown size={14}/></button></article>)}</div>
  </section>
  <section className="investment-journey"><div className="investment-premium-heading"><div><span className="investment-premium-overline">DUE DILIGENCE</span><h2>چهار گام بررسی پیش از مشارکت</h2><p>یک چارچوب اولیه برای جلوگیری از تصمیم عجولانه.</p></div></div><div className="investment-journey-grid">{steps.map(([n,title,desc])=><article key={n}><span>{n}</span><div><b>{title}</b><p>{desc}</p></div></article>)}</div></section>
  <section className="investment-legal-note"><span><Info size={19}/></span><div><b>هشدار ریسک و وضعیت فعلی سامانه</b><p>در حال حاضر فرصت سرمایه‌گذاری فعال و تأییدشده‌ای برای نمایش وجود ندارد. سرمایه‌گذاری ممکن است به از دست‌رفتن بخشی یا تمام سرمایه منجر شود. هیچ سودی تضمین‌شده نیست. نمایش فرصت و دریافت وجه باید تنها پس از بررسی حقوقی، احراز هویت طرفین، تعیین مجوزهای لازم و فعال‌شدن زیرساخت امن انجام شود.</p></div></section>
  <section className="investment-no-opportunities"><span><Search size={21}/></span><div><b>هنوز فرصت تأییدشده‌ای برای نمایش وجود ندارد</b><p>پس از بررسی مدارک، شرایط مشارکت و تأیید انتشار، معرفی کامل فرصت‌ها در این بخش قرار می‌گیرد.</p></div><span className="investment-no-status">۰ فرصت فعال</span></section>
 </div>;
}
