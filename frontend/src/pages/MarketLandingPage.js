import { useMemo, useState } from "react";
import { NavLink } from "react-router-dom";
import {
  ArrowLeft, ArrowUpLeft, BadgeCheck, Bookmark, Check, ChevronDown,
  Filter, Grid2X2, Heart, LayoutGrid, Package, Search, ShieldCheck,
  ShoppingBag, SlidersHorizontal, Sparkles, Store, Truck, X
} from "lucide-react";

const categories = [
  { name: "همه محصولات", icon: LayoutGrid, count: "مرور بازار" },
  { name: "کالای دیجیتال", icon: Package, count: "موبایل و تجهیزات" },
  { name: "خانه و زندگی", icon: Store, count: "لوازم و دکور" },
  { name: "مد و پوشاک", icon: ShoppingBag, count: "پوشاک و اکسسوری" },
  { name: "ابزار و تجهیزات", icon: SlidersHorizontal, count: "ابزار تخصصی" },
  { name: "هنر و صنایع‌دستی", icon: Sparkles, count: "ساخته‌های هنری" }
];
const showcases = [
  { name: "هدفون و تجهیزات صوتی", category: "کالای دیجیتال", tone: "lavender", mark: "01", label: "دیجیتال" },
  { name: "لوازم خانه و دکور", category: "خانه و زندگی", tone: "mint", mark: "02", label: "خانه و زندگی" },
  { name: "پوشاک و اکسسوری", category: "مد و پوشاک", tone: "peach", mark: "03", label: "سبک زندگی" },
  { name: "ابزارهای تخصصی", category: "ابزار و تجهیزات", tone: "blue", mark: "04", label: "تجهیزات" }
];
const products = [
  { title: "هدفون بی‌سیم", category: "کالای دیجیتال", subtitle: "نمونه کارت محصول برای نمایش چیدمان بازار", tone: "lavender", symbol: "♫" },
  { title: "چراغ رومیزی مدرن", category: "خانه و زندگی", subtitle: "نمونه کارت محصول برای نمایش چیدمان بازار", tone: "peach", symbol: "◉" },
  { title: "کیف روزمره", category: "مد و پوشاک", subtitle: "نمونه کارت محصول برای نمایش چیدمان بازار", tone: "mint", symbol: "◇" },
  { title: "ابزار چندکاره", category: "ابزار و تجهیزات", subtitle: "نمونه کارت محصول برای نمایش چیدمان بازار", tone: "blue", symbol: "✳" }
];

export default function MarketLandingPage() {
  const [category, setCategory] = useState("همه محصولات");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("پیشنهادی");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [saved, setSaved] = useState([]);
  const filtered = useMemo(() => products.filter(p =>
    (category === "همه محصولات" || p.category === category) &&
    (p.title + " " + p.category).includes(query.trim())
  ), [category, query]);
  const toggleSaved = (title) => setSaved(old => old.includes(title) ? old.filter(x => x !== title) : [...old, title]);

  return <div className="market-showcase-page">
    <section className="market-showcase-hero">
      <div className="market-showcase-copy">
        <span className="market-showcase-kicker"><span/> بازار یکپارچهٔ ایده‌آفرین</span>
        <h1>انتخاب بهتر،<br/><em>با مقایسه‌ای روشن.</em></h1>
        <p>محصولات و فروشگاه‌ها را در یک فضای منظم کشف کن؛ مشخصات، اعتبار فروشنده و شرایط عرضه را کنار هم ببین.</p>
        <div className="market-showcase-actions">
          <a href="#market-products" className="market-showcase-primary">شروع جست‌وجو <ArrowLeft size={16}/></a>
          <NavLink to="/stores" className="market-showcase-secondary">مشاهده فروشگاه‌ها <ArrowUpLeft size={15}/></NavLink>
        </div>
        <div className="market-showcase-assurance"><ShieldCheck size={15}/> اطلاعات فروش و قیمت پس از تأیید عرضه‌کننده نمایش داده می‌شود.</div>
      </div>
      <div className="market-showcase-art" aria-hidden="true">
        <div className="market-art-orbit orbit-a"/><div className="market-art-orbit orbit-b"/>
        <div className="market-art-platform"><ShoppingBag size={54} strokeWidth={1.25}/></div>
        <span className="market-art-float float-a"><BadgeCheck size={16}/> فروشندهٔ معتبر</span>
        <span className="market-art-float float-b"><Truck size={16}/> شرایط ارسال شفاف</span>
        <i className="market-art-spark spark-a"/><i className="market-art-spark spark-b"/>
      </div>
      <span className="market-showcase-index">MARKETPLACE / 03</span>
    </section>

    <section className="market-showcase-benefits">
      <article><span><ShieldCheck size={19}/></span><div><b>اطلاعات قابل اعتماد</b><small>نمایش وضعیت تأیید فروشنده</small></div></article>
      <article><span><SlidersHorizontal size={19}/></span><div><b>مقایسهٔ آسان</b><small>بررسی عرضه‌ها در کنار هم</small></div></article>
      <article><span><Truck size={19}/></span><div><b>شرایط شفاف</b><small>قیمت نهایی و جزئیات ارسال</small></div></article>
    </section>

    <section className="market-showcase-section">
      <div className="market-showcase-heading"><div><span className="market-showcase-overline">EXPLORE CATEGORIES</span><h2>از کدام دسته شروع می‌کنی؟</h2><p>دستهٔ موردنظرت را انتخاب کن تا مسیر جست‌وجو کوتاه‌تر شود.</p></div><span className="market-heading-mark"><Grid2X2 size={18}/></span></div>
      <div className="market-category-grid">
        {categories.map(({name,icon:Icon,count},i)=><button key={name} onClick={()=>{setCategory(name);document.getElementById("market-products")?.scrollIntoView({behavior:"smooth"});}} className={"market-category-card"+(category===name?" selected":"")} aria-pressed={category===name}><span className={"market-category-icon category-"+i}><Icon size={20}/></span><b>{name}</b><small>{count}</small><ArrowLeft size={15}/></button>)}
      </div>
    </section>

    <section className="market-showcase-section" id="market-products">
      <div className="market-showcase-heading"><div><span className="market-showcase-overline">DISCOVER THE MARKET</span><h2>محصولات و پیشنهادها</h2><p>نمونه‌های زیر صرفاً برای نمایش طراحی کارت‌ها هستند؛ محصول و قیمت واقعی نیستند.</p></div><NavLink to="/stores" className="market-view-all">فهرست فروشگاه‌ها <ArrowLeft size={15}/></NavLink></div>
      <div className="market-showcase-toolbar">
        <label className="market-showcase-search"><Search size={18}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="نام محصول یا دسته‌بندی را جست‌وجو کن"/>{query&&<button onClick={()=>setQuery("")} aria-label="پاک کردن جست‌وجو"><X size={15}/></button>}</label>
        <button className={"market-filter-button"+(filtersOpen?" active":"")} onClick={()=>setFiltersOpen(v=>!v)}><Filter size={16}/> فیلترها <ChevronDown size={14}/></button>
        <label className="market-sort-select"><span>مرتب‌سازی:</span><select value={sort} onChange={e=>setSort(e.target.value)}><option>پیشنهادی</option><option>جدیدترین</option><option>محبوب‌ترین</option></select></label>
      </div>
      {filtersOpen&&<div className="market-filter-drawer"><div><b>وضعیت فروشنده</b><span>تأییدشده / در انتظار بررسی</span></div><div><b>محدودهٔ قیمت</b><span>پس از دریافت قیمت‌های معتبر</span></div><div><b>شرایط ارسال</b><span>ارسال، دریافت حضوری و ضمانت</span></div><span className="market-filter-note"><ShieldCheck size={14}/> فیلترها پس از اتصال به اطلاعات واقعی فعال می‌شوند.</span></div>}
      <div className="market-active-categories">{categories.slice(0,5).map(x=><button key={x.name} className={category===x.name?"active":""} aria-pressed={category===x.name} onClick={()=>setCategory(x.name)}>{x.name}</button>)}</div>
      <div className="market-product-grid">
        {filtered.map((product,i)=><article className="market-product-card" key={product.title}>
          <div className={"market-product-visual product-"+product.tone}><span className="market-demo-label">نمونهٔ طراحی</span><button onClick={()=>toggleSaved(product.title)} className={"market-save-button"+(saved.includes(product.title)?" saved":"")} aria-label="ذخیره محصول"><Heart size={17} fill={saved.includes(product.title)?"currentColor":"none"}/></button><div className="market-product-object">{product.symbol}</div><span className="market-product-number">0{i+1}</span></div>
          <div className="market-product-info"><small>{product.category}</small><h3>{product.title}</h3><p>{product.subtitle}</p><div className="market-product-bottom"><b>قیمت پس از تأیید عرضه</b><span>—</span></div><div className="market-product-actions"><button onClick={()=>toggleSaved(product.title)}><Bookmark size={14}/>{saved.includes(product.title)?"ذخیره شد":"ذخیره"}</button><span><ArrowLeft size={15}/></span></div></div>
        </article>)}
        {filtered.length===0&&<div className="market-no-results"><Package size={25}/><b>نتیجه‌ای پیدا نشد</b><span>عبارت جست‌وجو یا دسته‌بندی را تغییر بده.</span></div>}
      </div>
    </section>
    <section className="market-seller-cta"><div><span className="market-showcase-overline">FOR SELLERS</span><h2>فروشگاهت را به بازار معرفی کن</h2><p>فضای مدیریت فروشگاه، محصولات و اعضای همکارت را از پنل اختصاصی دنبال کن.</p></div><NavLink to="/my-stores">مدیریت فروشگاه من <ArrowLeft size={16}/></NavLink></section>
  </div>;
}
