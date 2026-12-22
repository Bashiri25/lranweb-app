# راهنمای استقرار بک‌اند (Docker Compose + PostgreSQL + Caddy)

این راهنما برای اجرای staging/production اولیهٔ API است. موفقیت CI به‌تنهایی ممیزی امنیتی یا تأیید production محسوب نمی‌شود.

## پیش‌نیازها
- سرور Linux با Docker Engine و Docker Compose plugin
- دامنه‌ای که رکورد DNS آن به IP سرور اشاره کند
- دسترسی شبکه‌ای ورودی به پورت‌های 80 و 443
- فضای دیسک و سیاست پشتیبان‌گیری مناسب

## آماده‌سازی
1. مخزن را دریافت کنید.
2. فایل `.env.production.example` را به `.env` کپی کنید.
3. مقدار `DOMAIN`، ایمیل ACME و رمز قوی دیتابیس را تنظیم کنید.
4. فایل `server/.env.example` را به `server/.env` کپی کنید.
5. در `server/.env` حتماً این مقادیر را تنظیم کنید:
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY`: کلید تصادفی مستقل حداقل ۵۰ نویسه
   - `DJANGO_ALLOWED_HOSTS`: فقط نام میزبان API، بدون wildcard
   - `DJANGO_CSRF_TRUSTED_ORIGINS`: originهای HTTPS دقیق
   - `DJANGO_CORS_ALLOWED_ORIGINS`: originهای واقعی فرانت‌اند، نه دامنه‌های حدسی
   - `DJANGO_SECURE_SSL_REDIRECT=True`
   - `DJANGO_SESSION_COOKIE_SECURE=True`
   - `DJANGO_CSRF_COOKIE_SECURE=True`
   - `DB_ENGINE=postgres` و اطلاعات DB مطابق فایل ریشه
   - `PRIVATE_DOCUMENT_ROOT=/app/private_documents`
   - کلیدهای AI و درگاه پرداخت فقط در صورت نیاز و فقط از طریق محیط امن
6. هر دو فایل env را از Git خارج از کنترل نگه دارید؛ آن‌ها را در مخزن commit نکنید.

## اجرا
از ریشه مخزن:

```bash
docker compose --env-file .env -f docker-compose.production.yml config
docker compose --env-file .env -f docker-compose.production.yml up -d --build
docker compose --env-file .env -f docker-compose.production.yml ps
docker compose --env-file .env -f docker-compose.production.yml logs -f backend
```

سرویس backend قبل از شروع Gunicorn migrationها را اجرا و فایل‌های static را جمع‌آوری می‌کند. Caddy TLS خودکار را برای دامنه پیکربندی‌شده مدیریت می‌کند. دیتابیس به اینترنت publish نشده است. سرویس order-expirer سفارش‌های پرداخت‌نشده منقضی‌شده را پردازش می‌کند.

## بررسی سلامت
```bash
curl -fsS https://$DOMAIN/api/v1/health/
```

پاسخ مورد انتظار شامل `"status":"ok"` است.

## پشتیبان‌گیری و عملیات
- قبل از هر migration مهم از PostgreSQL backup بگیرید.
- بازیابی backup را به‌صورت دوره‌ای تمرین کنید؛ داشتن فایل backup به‌تنهایی کافی نیست.
- volumeهای `postgres_data`، `media_data` و `private_documents` را در برنامه backup رمزگذاری‌شده بگنجانید.
- volume خصوصی اسناد را هرگز از Caddy یا وب‌سرور به‌صورت مستقیم منتشر نکنید.
- logها را از نظر داده شخصی، OTP، token و محتوای پیام بازبینی کنید.
- نسخه‌های image و dependencyها را منظم به‌روزرسانی و آسیب‌پذیری‌ها را پایش کنید.

## محدودیت‌های فعلی
این compose فقط یک مسیر اجرایی استاندارد فراهم می‌کند و به معنی تکمیل همه قابلیت‌های کسب‌وکار نیست. پیش از پذیرش کاربر واقعی، موارد زیر باید جداگانه بررسی/تکمیل شوند:
- ممیزی مستقل کنترل دسترسی تمام endpointها و تست نفوذ
- rate limiting در لایه proxy/WAF، مانیتورینگ و هشداردهی
- سیاست retention و بازیابی backup و مدیریت کلیدها
- پرداخت و تسویه end-to-end و تطبیق مالی
- KYC و امضای الکترونیکی معتبر
- اسکن بدافزار و سیاست نگهداری فایل‌ها
- تست بار و بررسی ظرفیت PostgreSQL/Gunicorn
- بازبینی کامل چرخه‌های نشست و ابطال token و جریان‌های ورود
- فرانت‌اند هنوز در این بسته وجود ندارد و API به‌تنهایی محصول قابل استفاده نهایی برای مشتری نیست.

## عیب‌یابی
- اگر Django به دلیل secret یا host متوقف شد، مقادیر production را در `server/.env` اصلاح کنید؛ DEBUG را برای رفع مشکل روشن نکنید.
- اگر Caddy گواهی نگرفت، DNS و دسترسی پورت‌های 80/443 را بررسی کنید.
- اگر migration شکست خورد، سرویس را در loop راه‌اندازی مجدد نکنید؛ log را بررسی و backup را حفظ کنید.
