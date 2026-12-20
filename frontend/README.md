# فرانت‌اند پلتفرم نوآوری

رابط اصلی پلتفرم با React 19 و Vite اجرا می‌شود؛ همه مسیرهای اصلی از ورودی `index.html` به React متصل‌اند.

## وضعیت فعلی
ورودی اصلی سایت اکنون `index.html` است و مستقیماً `src/main.jsx` را اجرا می‌کند. فایل `react-preview.html` فقط برای سازگاری پیش‌نمایش قبلی نگه داشته شده است. برخی صفحات هنوز در مرحله تکمیل رابط و اتصال API هستند؛ اطلاعات ساختگی به‌عنوان داده واقعی نمایش داده نمی‌شود. گپ‌ها نیز فعلاً پیش‌نمایش محلی است و هنوز به پیام‌رسان زنده متصل نیست.

## صفحات
۱۷ صفحه شامل خانه، ایده‌ها، جزئیات ایده، متخصصان، هم‌تیمی، بازار، سرمایه‌گذاری، فضای پروژه‌ها، جامعه، گپ‌ها، پروفایل، آموزش، رویدادها، ذخیره‌شده‌ها، عضویت، انتخاب نقش و اعلان‌ها.


## مشاهده سریع رابط کاربری در ویندوز

۱. Node.js نسخه ۲۰ یا جدیدتر را از [وب‌سایت رسمی Node.js](https://nodejs.org/) نصب کن.
۲. مخزن پروژه را از GitHub روی لپ‌تاپ دریافت و از حالت فشرده خارج کن؛ یا اگر Git نصب است آن را clone کن.
۳. وارد پوشه `frontend` شو.
۴. روی فایل `start-preview.bat` دوبار کلیک کن. اجرای نخست، وابستگی‌ها را نصب می‌کند و سپس سرور توسعه React را بالا می‌آورد.
۵. در مرورگر لپ‌تاپ این نشانی را باز کن: `http://localhost:5173/`
۶. برای بستن پیش‌نمایش، در پنجره مشکی کلیدهای `Ctrl+C` را بزن.

### مشاهده پیش‌نمایش روی گوشی

اگر لپ‌تاپ و گوشی به یک شبکه Wi-Fi وصل‌اند، در ویندوز Command Prompt را باز کن و دستور `ipconfig` را بزن. مقدار IPv4 لپ‌تاپ را پیدا کن؛ سپس در مرورگر گوشی این نشانی را باز کن:
`http://IP-ADDRESS:5173/`
به‌جای `IP-ADDRESS`، آدرس IPv4 لپ‌تاپ را قرار بده. اگر ویندوز درخواست دسترسی شبکه داد، فقط برای شبکه خصوصی مورد اعتماد اجازه بده. پورت سرور را روی اینترنت عمومی باز نکن.

> این نسخه پیش‌نمایش محلی است؛ داده‌های نمایشی و تغییرات محلی به سرور اصلی ارسال نمی‌شوند. این روش سایت را عمومی یا آنلاین نمی‌کند.

## اجرای نسخه React
از پوشه `frontend`:
```bash
npm install
npm run dev
```
سپس نشانی اصلی `http://localhost:5173/` را باز کن. برای ساخت خروجی React:
```bash
npm run build
```
خروجی در پوشه `dist` قرار می‌گیرد.

## حالت نمایشی
- ناوبری، جست‌وجوی سراسری و صفحه‌ای، فیلترها و ذخیره‌سازی محلی در مرورگر قابل آزمایش‌اند.
- ثبت‌نام نمایشی، ورود/خروج نمایشی، ویرایش پروفایل، ساخت پیش‌نویس ایده و خدمت و ثبت‌نام نمایشی رویدادها در مرورگر انجام می‌شوند.
- ورود نمایشی صرفاً برای آزمایش رابط است؛ اعتبارسنجی هویت یا حساب واقعی انجام نمی‌شود.
- داده‌ها و تغییرات محلی ممکن است در مرورگر باقی بمانند، اما به سرور ارسال نمی‌شوند.
- چت فقط پیش‌نمایش محلی است؛ ارسال پیام واقعی، پرداخت، ثبت سفارش واقعی و عملیات سرور برای حساب/پروژه وجود ندارد.
- پیش‌نویس‌ها و تغییرات محلی فقط در مرورگر فعلی ذخیره می‌شوند و بین دستگاه‌ها همگام نیستند.
- هیچ بک‌اندی برای اجرای صفحات ضروری نیست.

## یادداشت توسعه
اتصال API عمداً در این مرحله غیرفعال است. برای بازگرداندن اتصال در مرحله بعد، باید حالت Demo Mode به‌صورت آگاهانه تغییر کند و هر endpoint پیش از استفاده با قرارداد واقعی بک‌اند تطبیق داده شود.


## Image sources and usage
Decorative photography is loaded from the original hosts (not copied into this repository). The selected Unsplash photographs are marked free to use under the Unsplash License on their source pages:
- [Startup team meeting](https://unsplash.com/photos/six-colleagues-collaborating-around-a-conference-table-with-laptops-RdEFWm0N84o)
- [Two colleagues collaborating](https://unsplash.com/photos/two-colleagues-collaborating-on-a-project-at-a-laptop-tRvuRPE8cr4)
- [Four-person creative team](https://unsplash.com/photos/four-smiling-people-standing-in-a-modern-office-e6rPqzAteII)
- [Student working online](https://unsplash.com/photos/man-working-on-a-laptop-at-a-desk-l_pGKO3rVx4/)
- [Online learning workspace](https://unsplash.com/photos/laptop-displaying-a-profile-page-with-a-plant-CAAFsWZT9cY)
- [Student note-taking](https://unsplash.com/photos/a-young-woman-studying-and-writing-notes-at-a-desk-Juj-Mi2b0DA)
- [Solar farm in green field](https://unsplash.com/photos/solar-panels-in-green-field-HGBCAbRBIME)
- [Prototype electronics lab](https://geomiq.com/blog/what-is-rapid-prototyping/)

Images are used as decorative section backgrounds; the interface remains usable if a third-party image host is unavailable. Product-specific and individual expert portraits are intentionally not fabricated.


## Photo-led UI updates
- Reduced decorative Unicode icons in primary navigation, role selection, statistic cards, product cards, service/idea artwork and CTA areas.
- Added contextual photography for headphones, laptops, cameras, tablets, AI/electronics, green energy, design services, collaboration, and workspace scenes.
- Kept only functional control symbols (for example close, save, menu, and notification affordances) where a photograph would make the control less clear.
- Image delivery uses remote Unsplash image URLs; images are not bundled locally and require internet access.
- Unsplash photo pages: [headphones](https://unsplash.com/photos/black-sony-headphones-resting-on-a-surface-LIoUyojwBjs), [laptop and headphones](https://unsplash.com/photos/black-wireless-headphones-beside-macbook-pro-FnR2U1lXsBQ), [headphone photography](https://unsplash.com/s/photos/headphone).


## وضعیت تکمیل رابط
- ورودی اصلی، پوسته مشترک، مسیرها و ناوبری با React Router اجرا می‌شوند.
- فوتر مشترک و طراحی واکنش‌گرا به پوسته اصلی افزوده شده است.
- بعضی بخش‌ها هنوز رابط مرحله‌ای دارند و اتصال API و تست نهایی آن‌ها باقی مانده است.
- فایل‌های HTML/CSS/JS قدیمی هنوز در مخزن برای مرجع و سازگاری باقی مانده‌اند، اما ورودی اصلی Vite دیگر آن‌ها را اجرا نمی‌کند.
