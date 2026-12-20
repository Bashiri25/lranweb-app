# ایده‌آفرین | IdeaFarin

بک‌اند پلتفرم ایده‌آفرین با Django REST Framework و معماری Modular Monolith.

## اجرای محلی با SQLite
از پوشه `server`:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations accounts ideas teams experts marketplace workspace notifications documents messaging ai_gateway investments legal
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS به‌جای copy از `cp .env.example .env` استفاده کن.

## اجرای توسعه با Docker و PostgreSQL
1. فایل `server/.env.example` را به `server/.env` کپی کن.
2. از ریشه مخزن اجرا کن: `docker compose up --build`.
3. API روی `http://localhost:8000` در دسترس است.
این Compose مخصوص توسعه محلی است؛ برای سرور عمومی باید DEBUG خاموش، رمزهای قوی، HTTPS، سرور WSGI/ASGI مناسب، storage خصوصی و تنظیمات production اضافه شود. در اجرای اولیه Compose، migrationها ساخته و اعمال می‌شوند؛ پس از تثبیت مدل‌ها باید migrationهای نسخه‌بندی‌شده در Git نگهداری شوند.

## محدودسازی درخواست AI
درگاه AI فعلاً به ۵ درخواست در دقیقه برای هر کاربر محدود شده است. این محدودیت جایگزین سقف هزینه، بودجه ماهانه یا کنترل توکن نیست؛ آن‌ها هنوز باید پیاده‌سازی شوند.

## API
- `/api/v1/health/` سلامت سرویس
- `/api/v1/auth/token/` و `/api/v1/auth/token/refresh/` ورود JWT
- `/api/v1/accounts/` حساب کاربری، پروفایل حرفه‌ای، حریم خصوصی پروفایل و درخواست‌های ارتباط
- `/api/v1/ideas/` ایده‌ها و انتشار
- `/api/v1/teams/` تیم‌ها و دعوت‌نامه‌ها
- `/api/v1/experts/` متخصصان و خدمات
- `/api/v1/marketplace/` فروشنده، محصولات و سفارش‌های اولیه
- `/api/v1/workspace/` فضای کاری، وظایف و نقاط عطف
- `/api/v1/notifications/` اعلان‌ها
- `/api/v1/documents/` اسناد و دسترسی‌ها
- `/api/v1/messaging/` پیام‌رسان خصوصی مستقل
- `/api/v1/ai/` درگاه هوش مصنوعی
- `/api/v1/investments/` پیشنهاد سرمایه‌گذاری و ثبت داخلی سهام
- `/api/v1/agreements/` توافق‌نامه‌ها و گردش پاسخ

## ورود گوگل و محدودیت حساب
- ورود با نام کاربری/رمز عبور و کد یک‌بارمصرف همچنان فعال است.
- برای فعال‌کردن ورود گوگل، مقدار `GOOGLE_OAUTH_CLIENT_ID` را در محیط سرور با شناسه Web Client از Google Cloud تنظیم کن؛ مقدار محرمانه‌ای در فرانت قرار نده.
- `POST /api/v1/accounts/login/google/` توکن شناسه گوگل (`id_token`) را در سمت سرور اعتبارسنجی می‌کند و JWT صادر می‌کند.
- `POST /api/v1/accounts/login/google/link/` برای اتصال گوگل به حسابی است که کاربر قبلاً با روش فعلی وارد آن شده و ایمیل تأییدشده‌اش با ایمیل گوگل یکسان است.
- اگر ایمیل گوگل از قبل متعلق به حساب رمزعبوری باشد، اتصال خودکار انجام نمی‌شود؛ کاربر باید ابتدا وارد همان حساب شود و سپس آن را متصل کند.
- پس از تأیید مجازات، اعلان داخل برنامه شامل دلیل و زمان پایان محدودیت ارسال می‌شود. حساب محدودشده فقط به مرکز اعتراض و صندوق اعلان‌های خودش دسترسی دارد؛ ورود با رمز عبور یا گوگل به معنی برداشته‌شدن مجازات نیست.

## هشدارهای مهم
ماژول سهام فقط دفتر ثبت داخلی است و مالکیت حقوقی ایجاد نمی‌کند. توافق‌نامه‌ها فعلاً گردش تأیید داخل پلتفرم‌اند، نه امضای دیجیتال معتبر. پردازش ابری محتوای محرمانه در AI مسدود است؛ اطلاعات حساس هم بدون رضایت صریح ارسال نمی‌شود. پرداخت واقعی، تسویه، احراز هویت حقوقی، ذخیره‌سازی خصوصی فایل و امضای الکترونیکی معتبر هنوز نیازمند پیاده‌سازی و بررسی تخصصی‌اند. قابلیت‌های پروفایل و ارتباط کاربران به‌صورت مرحله‌ای در حال توسعه‌اند؛ دنبال‌کردن یک‌طرفه، مسدودسازی کامل و ابزارهای مدیریت حریم خصوصی پیشرفته هنوز تکمیل نشده‌اند. ماژول‌ها پیش از انتشار عمومی نیازمند migrationهای نسخه‌بندی‌شده، تست خودکار و بازبینی امنیتی هستند. هرگز `.env` یا کلیدهای واقعی را در Git ثبت نکن.


## پروفایل و ارتباط کاربران
- `PATCH /api/v1/accounts/me/` ویرایش اطلاعات حرفه‌ای و سطح نمایش پروفایل
- `GET /api/v1/accounts/profiles/<public_id>/` مشاهده پروفایل با رعایت سطح دسترسی
- `GET|POST /api/v1/accounts/connections/` فهرست ارتباط‌ها و ارسال درخواست ارتباط
- `POST /api/v1/accounts/connections/<public_id>/respond/` پذیرش یا رد درخواست دریافتی
- `DELETE /api/v1/accounts/connections/<public_id>/` لغو درخواست ارسالی یا قطع ارتباط پذیرفته‌شده

پروفایل‌های خصوصی برای دیگران مخفی‌اند؛ پروفایل‌های محدود به ارتباط، فقط برای ارتباط‌های پذیرفته‌شده نمایش داده می‌شوند. جست‌وجوی کاربران فقط اطلاعات عمومی حساب را برمی‌گرداند و ایمیل و شماره تلفن را افشا نمی‌کند.


## اعتبار و امتیاز کاربران
- `GET /api/v1/accounts/profiles/<public_id>/ratings/` خلاصه امتیاز و نظرهای قابل نمایش را برمی‌گرداند.
- `POST /api/v1/accounts/profiles/<public_id>/ratings/` ثبت امتیاز ۱ تا ۵ همراه دلیل ۲۰ تا ۱۰۰۰ نویسه است.
- فقط دو کاربر دارای ارتباط پذیرفته‌شده می‌توانند برای یکدیگر تجربه ثبت کنند؛ هر نویسنده برای هر شخص فقط یک امتیاز دارد.
- امتیاز عمومی پس از حداقل سه نظر معتبر منتشر می‌شود.
- صاحب پروفایل می‌تواند یک‌بار به هر نظر پاسخ بدهد: `POST /api/v1/accounts/ratings/<rating_public_id>/reply/`.
- حذف ارتباطی که سابقه امتیاز دارد ممنوع است تا سابقه ارزیابی حفظ شود. نظرهای نامناسب از طریق مدیریت سامانه قابل مخفی‌سازی‌اند.


## گزارش حساب‌های کاربری و بررسی نشانه‌های ریسک
- `POST /api/v1/support/reports/users/` با `target_user_id`، `category` و `reason` گزارش محرمانه یک حساب را ثبت می‌کند. دسته‌ها شامل جعل هویت، کلاهبرداری، هرزنامه، آزار و اطلاعات هویتی جعلی هستند.
- هر کاربر برای هر حساب فقط یک گزارش ثبت می‌کند؛ ثبت گزارش تکراری با محدودیت نرخ `support_report` کنترل می‌شود.
- `GET /api/v1/support/reports/users/mine/` فقط شناسه گزارش، دسته‌بندی و وضعیت رسیدگی گزارش‌های ثبت‌شده توسط همان کاربر را نشان می‌دهد و اطلاعات خصوصی پروفایل را افشا نمی‌کند.
- صف مدیران: `GET /api/v1/support/moderation/user-reports/`؛ بررسی: `PATCH /api/v1/support/moderation/user-reports/<report_public_id>/review/` با `outcome=confirmed|dismissed|duplicate` و توضیح تصمیم.
- مدیران در صف بررسی نشانه‌هایی مانند تأیید تلفن، کامل‌بودن پروفایل، سن حساب، ارتباط‌های پذیرفته‌شده، نظرهای معتبر و گزارش‌های قبلی را می‌بینند. این شاخص‌ها فقط سرنخ‌اند و به‌تنهایی اثبات جعل هویت یا تخلف نیستند.
- تأیید گزارش به‌تنهایی حساب را مسدود نمی‌کند. در صورت وجود شواهد کافی، مدیر یا کارمند رسیدگی مجاز می‌تواند هنگام ثبت درخواست محدودیت در `/api/v1/support/moderation/sanctions/`، شناسه گزارش تأییدشده را با `source_report_id` پیوند دهد؛ گزارش باید متعلق به همان حساب باشد. تأیید نهایی محدودیت همچنان طبق گردش مستقل مدیران انجام می‌شود.
- گزارش‌دهنده از نتیجه رسیدگی اعلان دریافت می‌کند؛ هویت گزارش‌دهنده به صاحب حساب گزارش‌شده افشا نمی‌شود. تمام تصمیم‌ها در لاگ ممیزی فقط‌افزودنی ثبت می‌شوند.


## معماری دفاع چندلایه و الزامات امنیت عملیاتی

### کنترل‌هایی که در بک‌اند پیاده شده‌اند
- توکن‌های کوتاه‌عمر، چرخش و ابطال refresh token، ثبت نشست سمت سرور و امکان لغو نشست‌ها.
- محدودیت تلاش OTP، قفل موقت پس از خطاهای تکراری، محدودیت نرخ endpointهای ورود و عملیات حساس.
- اعتبارسنجی ورودی با Django REST Framework و استفاده از ORM جنگو برای queryهای عادی؛ از ساخت query SQL با الحاق رشته‌های ورودی کاربر خودداری کنید.
- هدرهای امنیتی مرورگر شامل CSP با nonce تصادفی برای اسکریپت‌های HTML، بدون `unsafe-inline`، جلوگیری از نمایش در iframe، محدودیت قابلیت‌های مرورگر و جلوگیری از MIME sniffing است. nonce به تگ‌های script در پاسخ‌های HTML افزوده می‌شود؛ پاسخ‌های streaming HTML باید جداگانه بررسی شوند. فرانت‌اند مستقل نیز باید CSP خودش را در وب‌سرور خود اعمال کند.
- در production استفاده از Redis مشترک اجباری است تا rate limit بین چند worker و چند نمونه برنامه مشترک باشد؛ cache محلی فقط برای توسعه و CI مجاز است.
- تنظیمات production برای HTTPS، کوکی امن، HSTS، SECRET_KEY یکتا و ALLOWED_HOSTS صریح کنترل می‌شوند.

### Redis و محدودیت نرخ
در production مقدار `CACHE_URL` را به Redis خصوصی و محافظت‌شده تنظیم کنید؛ Redis نباید روی اینترنت عمومی منتشر شود. نمونه:
```env
CACHE_URL=redis://redis.internal:6379/1
DJANGO_DEBUG=False
DJANGO_SECURE_SSL_REDIRECT=True
DJANGO_TRUST_X_FORWARDED_PROTO=True
DJANGO_NUM_PROXIES=1  # فقط اگر دقیقاً یک reverse proxy مورداعتماد دارید
```
در Docker Compose توسعه، سرویس Redis داخلی اضافه شده و backend از `redis://cache:6379/1` استفاده می‌کند. در استقرار واقعی، Redis باید احراز هویت/شبکه خصوصی، محدودیت دسترسی، مانیتورینگ و نسخه پشتیبان متناسب با نیاز داشته باشد.

### اجرای کانتینر
- تصویر backend اکنون با کاربر غیر root اجرا می‌شود و فرمان پیش‌فرض production آن Gunicorn است؛ Django `runserver` فقط برای توسعه محلی در Compose استفاده می‌شود.
- پورت توسعه Compose فقط روی `127.0.0.1:8000` منتشر می‌شود، فایل‌های سورس داخل کانتینر فقط‌خواندنی‌اند، filesystem ریشه فقط‌خواندنی است و دسترسی‌های Linux غیرضروری حذف می‌شوند.
- نمونه Nginx علاوه بر مسیر JWT، برای مسیرهای OTP و تأیید تلفن نیز rate limit جداگانه دارد. این محدودیت‌ها باید با نرخ واقعی استفاده و معماری CDN تنظیم شوند.
- Nginx نمونه باید پس از تعیین دامنه و گواهی TLS و تنظیم IPهای مورداعتماد CDN بازبینی شود؛ فایل نمونه به‌تنهایی یک استقرار production آماده نیست.

### DDoS و لایه شبکه
فایل نمونه `deploy/nginx/ideafarin.conf.example` محدودیت تعداد درخواست و اتصال، محدودیت سخت‌تر مسیرهای احراز هویت، timeout و TLS را نشان می‌دهد. دامنه، گواهی TLS، اندازه مجاز upload و نرخ‌ها باید با بار واقعی و نیازهای محصول بازبینی شوند.
- برای حملات حجمی و L3/L4، Nginx یا Django به‌تنهایی کافی نیستند؛ سرویس CDN/WAF و DDoS protection در لبه شبکه و نزد ارائه‌دهنده زیرساخت لازم است.
- در صورت استفاده از CDN، فقط IPهای رسمی همان CDN را در تنظیمات trusted proxy وارد کنید و دسترسی مستقیم اینترنت به origin را با firewall ببندید. به هدرهای ارسالی کاربر مانند `X-Forwarded-For` بدون proxy قابل اعتماد تکیه نکنید.
- مقدار `DJANGO_NUM_PROXIES` باید با تعداد proxyهای واقعاً مورداعتماد و زنجیره‌ای که هدر `X-Forwarded-For` را پاک‌سازی/تکمیل می‌کند هماهنگ باشد؛ مقدار اشتباه می‌تواند محدودیت IP را بی‌اثر یا باعث اشتراک IP همه کاربران کند.
- Redis، PostgreSQL و پورت داخلی backend نباید مستقیماً از اینترنت قابل دسترس باشند.

### مقابله با دسته‌های حمله
- **Brute Force و Credential Stuffing:** محدودیت نرخ IP با Redis مشترک و محدودیت لبه Nginx، به‌علاوه قفل تدریجی حساب پس از ۵ رمز اشتباه (۲، ۵، ۱۵ و ۳۰ دقیقه) پیاده شده است. در دوره قفل، رمز اشتباه رد می‌شود اما رمز صحیح اجازه ورود دارد تا مهاجم نتواند با قفل‌کردن حساب، دسترسی صاحب حساب را از بین ببرد. OTP نیز قفل و cooldown مستقل دارد. رویدادهای ورود ناموفق ثبت می‌شوند و نشست‌ها قابلیت ابطال دارند. این کنترل‌ها جایگزین MFA مقاوم در برابر phishing، تشخیص ناهنجاری و پایش عملیاتی نیستند.
- **SQL Injection:** استفاده از Django ORM و پارامترهای bind شده؛ هر استفاده از `raw()`، `RawSQL` یا query دستی باید بازبینی امنیتی و تست داشته باشد. محدودیت دسترسی DB و حساب کاربری با کمترین مجوز ضروری است.
- **XSS:** خروجی API به‌خودی‌خود جایگزین escaping در کلاینت نیست. کلاینت باید متن کاربر را به‌صورت متن عادی render کند، از `innerHTML` و HTML ناامن دوری کند و در صورت نیاز HTML را با sanitizer معتبر پاک‌سازی کند. CSP لایه دفاعی اضافه است، نه جایگزین این قواعد.
- **Man-in-the-Middle:** فقط HTTPS با TLS 1.2/1.3، redirect، HSTS و کوکی Secure در production؛ گواهی باید تمدید خودکار و پایش شود.
- **Zero-Day و بدافزار/Ransomware:** وصله امنیتی سریع، به‌روزرسانی dependencyها و سیستم‌عامل، اجرای سرویس با کاربر غیر root، حذف ابزارهای غیرضروری، محدودیت خروجی شبکه، اسکن فایل‌های بارگذاری‌شده با ClamAV، جداسازی فایل‌ها از web root، و پشتیبان‌گیری رمزگذاری‌شده و immutable خارج از سرور. بکاپ باید به‌صورت دوره‌ای بازیابی آزمایشی شود.
- **امنیت فایل و اسرار:** کلیدها فقط در secret manager/environment امن، نه در Git؛ دسترسی فایل‌ها حداقلی و لاگ‌ها بدون رمز، OTP، توکن یا داده حساس.


### اسکن فایل‌های بارگذاری‌شده با ClamAV
- در production، اسکن آنتی‌ویروس به‌صورت پیش‌فرض فعال است و نبودن `CLAMAV_HOST` مانع بالا آمدن برنامه می‌شود.
- فایل پیش از ذخیره‌سازی با پروتکل streaming به ClamAV ارسال می‌شود؛ اگر بدافزار تشخیص داده شود یا اسکنر در دسترس نباشد، فایل رد می‌شود (fail closed).
- سقف پیش‌فرض هر فایل ۲۰ مگابایت است و قابل تنظیم با `MAX_UPLOAD_BYTES` است.
- Docker Compose توسعه یک سرویس ClamAV خصوصی دارد؛ پورت آن به میزبان یا اینترنت منتشر نمی‌شود. در استقرار production، daemon باید در شبکه خصوصی قرار گیرد و به‌روزرسانی signatureهای آن پایش شود.
- اسکن آنتی‌ویروس تضمین پاک‌بودن قطعی فایل نیست؛ فایل‌های پرخطر باید در sandbox باز شوند و دسترسی فایل‌ها و سطح دسترسی فرایند وب محدود بماند.

### اسکن امنیتی خودکار
Workflow مستقل `.github/workflows/security-audit.yml` در push، pull request و هر هفته، آسیب‌پذیری dependencyها را با `pip-audit`، کد بک‌اند را با Bandit و فایل‌های مخزن/تنظیمات Docker/Compose و اسرار احتمالی را با Trivy بررسی می‌کند. نتیجه اسکن باید پیش از انتشار بررسی و رفع شود؛ اسکن ایستا جایگزین تست نفوذ و بازبینی انسانی نیست.

### مواردی که پیش از انتشار عمومی باید انجام و تأیید شوند
1. استقرار پشت CDN/WAF دارای DDoS protection و بستن مستقیم origin.
2. تصویر production در `server/Dockerfile` با Gunicorn، کاربر غیر root و image چندمرحله‌ای ساخته می‌شود؛ Compose فعلی فقط توسعه است و عمداً `runserver` را override می‌کند. در production پورت backend را عمومی نکنید و فقط Nginx/WAF به آن دسترسی داشته باشد.
3. Redis و PostgreSQL خصوصی، firewall، حداقل دسترسی و مدیریت secretها.
4. اسکن dependency و کد، تست نفوذ مجاز، بررسی فایل‌های upload، و مانیتورینگ هشدارهای امنیتی.
5. پشتیبان‌گیری رمزگذاری‌شده و immutable و تمرین بازیابی.
6. بررسی CSP در مرورگر و تست کامل endpointهای احراز هویت و rate limit در محیط staging.

این کنترل‌ها کاهش ریسک و محدودسازی اثر حمله را هدف می‌گیرند و تضمین مصونیت کامل یا جایگزین ارزیابی امنیتی مستقل نیستند.

## گزارش و اعتراض به امتیاز کاربران
- `POST /api/v1/accounts/ratings/<rating_public_id>/reports/` گزارش یک نظر با دلیل ۲۰ تا ۱۰۰۰ نویسه را ثبت می‌کند؛ هر حساب برای هر نظر فقط یک گزارش دارد.
- `GET /api/v1/accounts/ratings/reports/` صف گزارش‌های در انتظار مدیران فعال را برمی‌گرداند؛ فیلتر وضعیت با `?status=pending|upheld|dismissed` ممکن است.
- `GET /api/v1/accounts/ratings/reports/mine/` وضعیت گزارش‌هایی را که کاربر ثبت کرده یا به نظرهای مرتبط با خودش مربوط است نشان می‌دهد؛ هویت گزارش‌دهنده برای طرف‌های دیگر افشا نمی‌شود.
- برای کاهش امتیازدهی انبوه و دست‌کاری اعتبار، ثبت امتیاز به ۱۰ مورد در روز برای هر حساب محدود شده است؛ هر حساب همچنان فقط یک‌بار می‌تواند به هر شخص امتیاز بدهد و ارتباط پذیرفته‌شده لازم است.
- `PATCH /api/v1/accounts/ratings/reports/<report_public_id>/review/` فقط برای مدیر فعال است و با `outcome=upheld|dismissed` و دلیل تصمیم، گزارش را تعیین تکلیف می‌کند. گزارش تأییدشده نظر را مخفی می‌کند.
- نویسنده یا صاحب پروفایل می‌تواند تا ۱۴ روز پس از تصمیم، یک‌بار به مخفی‌سازی اعتراض کند: `POST /api/v1/accounts/ratings/reports/<report_public_id>/appeal/`.
- صف اعتراض‌ها: `GET /api/v1/accounts/ratings/report-appeals/`؛ بررسی مدیر: `PATCH /api/v1/accounts/ratings/report-appeals/<appeal_public_id>/review/` با `outcome=confirmed|overturned`.
- اگر اعتراض پذیرفته شود، گزارش مربوط نقض و نظر در صورت نداشتن گزارش تأییدشده دیگری دوباره منتشر می‌شود. تمام مراحل در گزارش ممیزی فقط‌افزودنی ثبت می‌شوند.


## راه‌اندازی پیامک
- در توسعه محلی `SMS_BACKEND=console` فقط backend توسعه است و پیامک واقعی ارسال نمی‌کند.
- برای ارسال واقعی `SMS_BACKEND=kavenegar`، مقدار `KAVENEGAR_API_KEY` و در صورت نیاز `KAVENEGAR_SENDER` را در متغیرهای محیطی سرور قرار بده.
- کلید پنل پیامکی را هرگز در Git، فرانت‌اند یا پاسخ API قرار نده. اگر کلید افشا شد، از پنل ارائه‌دهنده آن را باطل و جایگزین کن.
- کدهای پیامکی سه دقیقه اعتبار دارند؛ محدودیت تلاش و cooldown سمت سرور اعمال می‌شود.
- پس از تغییر تنظیمات، migrationهای پروژه را اجرا کن: `python manage.py migrate`.


## Investment module notes

- Investment proposal amounts currently use Iranian rial (IRR) only.
- Campaign progress counts submitted, under-review, and accepted proposals; it is a proposal commitment metric, not proof of received funds.
- The equity ledger keeps dated snapshots. The holders endpoint returns the latest snapshot per holder and idea.
- Equity records are an internal bookkeeping aid and do not establish legal ownership.
- Real-money collection, escrow, and settlement are not enabled until a licensed payment/financial partner and the required legal controls are in place.


## Frontend runtime mode

The frontend stays in local demo mode by default. In this mode, login and registration are handled locally by `app.js`; `auth-live.js` does not install API event handlers, preventing it from intercepting the demo forms. To enable the live API, define these globals **before** loading `app.js`, `auth-live.js`, and `messaging-live.js`:

```html
<script>
  window.IDEAFARIN_DEMO_MODE = false;
  window.IDEAFARIN_API_BASE = "https://YOUR-API-HOST";
</script>
```

Use the actual HTTPS origin serving the Django API in place of the example host. Configure CORS and allowed hosts on the backend for the frontend origin. Do not put credentials or secret API keys in this public configuration.
