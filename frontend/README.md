# فرانت‌اند پلتفرم نوآوری

رابط کاربری فارسی، راست‌چین و واکنش‌گرا با HTML، CSS و JavaScript ساده.

## وضعیت فعلی
بیشتر صفحات هنوز در **حالت پیش‌نمایش مستقل (Demo Mode)** هستند. بخش ورود/ثبت‌نام و مرکز گپ‌ها به API واقعی بک‌اند متصل شده‌اند؛ سایر بخش‌ها همچنان داده نمونه یا ذخیره محلی دارند.

## صفحات
۱۸ صفحه شامل خانه، ایده‌ها، جزئیات ایده، متخصصان، هم‌تیمی، بازار، سرمایه‌گذاری، فضای پروژه‌ها، جامعه، گپ‌ها، پروفایل، آموزش، رویدادها، ذخیره‌شده‌ها، عضویت، انتخاب نقش و اعلان‌ها.

## اجرا
از ریشه مخزن:
```bash
cd frontend
python -m http.server 5500
```
سپس در مرورگر باز کن:
`http://localhost:5500`

## حالت نمایشی
- ناوبری، جست‌وجوی سراسری و صفحه‌ای، فیلترها و ذخیره‌سازی محلی در مرورگر قابل آزمایش‌اند.
- ثبت‌نام نمایشی، ورود/خروج نمایشی، ویرایش پروفایل، ساخت پیش‌نویس ایده و خدمت و ثبت‌نام نمایشی رویدادها در مرورگر انجام می‌شوند.
- ورود نمایشی صرفاً برای آزمایش رابط است؛ اعتبارسنجی هویت یا حساب واقعی انجام نمی‌شود.
- داده‌ها و تغییرات محلی ممکن است در مرورگر باقی بمانند، اما به سرور ارسال نمی‌شوند.
- ورود و ثبت‌نام با API حساب و JWT انجام می‌شود. مرکز گپ‌ها از API واقعی برای فهرست گفتگوهای مجاز، پیام‌ها، ساخت گروه، دعوت، درخواست عضویت و مدیریت اعضا استفاده می‌کند.
- انتخاب اعضا در شروع گفتگوی خصوصی، دعوت به گروه و انتقال مالکیت با جست‌وجوی نام نمایشی یا نام کاربری انجام می‌شود؛ جست‌وجو فقط شناسه عمومی، نام نمایشی و نام کاربری را برمی‌گرداند و اطلاعات تماس را افشا نمی‌کند.
- پنل گروه بر اساس نقش مالک تنظیم می‌شود: مالک درخواست‌های عضویت و دعوت‌های ارسال‌شده را می‌بیند و می‌تواند دعوت در انتظار را لغو کند؛ اعضای عادی فقط فهرست اعضا را می‌بینند و امکان خروج دارند.
- فهرست گپ‌های قابل عضویت از API گروه‌ها دریافت می‌شود؛ گروه‌های دعوتی برای غیرعضوها در سرور مخفی می‌مانند. کاربر می‌تواند از همین فهرست مستقیماً عضو گروه آزاد شود یا برای گروه نیازمند تأیید درخواست بفرستد.
- فراداده مجاز گروه در فهرست گفتگوها شامل نام مالک، سیاست عضویت و نوع گروه است؛ پرچم `is_owner` فقط برای تعیین کنترل‌های رابط کاربری استفاده می‌شود و مجوز نهایی همیشه در بک‌اند بررسی می‌شود.
- API جست‌وجوی کاربران: `GET /api/v1/messaging/users/search/?q=<query>`؛ ورود معتبر و حداقل دو نویسه لازم است و حداکثر ۱۵ نتیجه فعال برمی‌گردد.
- برای اتصال محلی، بک‌اند را روی `http://localhost:8000` اجرا کن؛ در صورت استفاده از نشانی دیگر، پیش از بارگذاری صفحه مقدار `window.IDEAFARIN_API_BASE` را تنظیم و مبدأ فرانت‌اند را در تنظیمات CORS بک‌اند مجاز کن.
- سایر صفحات، از جمله پرداخت، سفارش و بخش‌های اجتماعی، هنوز کاملاً به سرور متصل نیستند.
- پیش‌نویس‌ها و تغییرات محلی فقط در مرورگر فعلی ذخیره می‌شوند و بین دستگاه‌ها همگام نیستند.
- هیچ بک‌اندی برای اجرای صفحات ضروری نیست.

## یادداشت توسعه
اتصال API به‌صورت مرحله‌ای انجام می‌شود. ماژول‌های `auth-live.js` و `messaging-live.js` مستقل از Demo Mode عمومی هستند تا بخش‌های متصل‌شده بدون فعال‌کردن ناخواسته API در سایر صفحات کار کنند.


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

## معماری ماژولار فرانت‌اند
هسته ثبت ماژول در `module-registry.js` قرار دارد و با HTML/CSS/JavaScript فعلی، بدون نیاز به bundler، کار می‌کند.

- هر ماژول شناسه یکتا، نسخه، مسیرها، مجوزهای لازم و feature flag دارد.
- مسیر و پیوند منو از قرارداد ماژول ساخته می‌شود؛ محل منو با `data-module-nav` تعیین می‌شود.
- ماژول می‌تواند از صفحه موجود استفاده کند یا با تابع `render` صفحه مستقل بسازد.
- تابع `mount` فقط بار اول اجرا می‌شود و `onEnter` در هر ورود اجرا می‌شود.
- `setContext` برای تزریق مجوزها و feature flagهای نشست معتبر است. کنترل مجوز رابط کاربری جایگزین مجوزسنجی بک‌اند نیست.
- `setFeatureFlag` امکان روشن/خاموش کردن قابلیت‌ها را فراهم می‌کند.
- ثبت ماژول در مرورگر به معنی اعتماد به کد یا مجوز اجرای افزونه ناشناس نیست.

### نمونه ثبت ماژول جدید
```javascript
window.IdeafarinModules.register({
  id: "analytics",
  title: "تحلیل‌گر",
  version: "1.0.0",
  featureFlag: "analytics.enabled",
  routes: [{
    id: "analytics-page",
    title: "گزارش‌های تحلیلی",
    nav: { group: "primary", label: "تحلیل‌گر" },
    render: ({ element }) => {
      const heading = document.createElement("h1");
      heading.textContent = "گزارش‌های تحلیلی";
      element.append(heading);
    }
  }]
});
```
