# ایده‌آفرین | IdeaFarin

پایه‌ی بک‌اند پلتفرم ایده‌آفرین؛ یک Modular Monolith با Django و Django REST Framework.

## وضعیت فعلی
- زیرساخت Django و DRF
- تنظیمات SQLite برای شروع محلی و PostgreSQL برای Docker
- API بررسی سلامت در `/api/v1/health/`
- مدل اولیه کاربر با نقش‌های چندگانه
- تنظیمات محیطی و فایل نمونه متغیرها

> این نسخه اسکلت اجرایی اولیه است، نه محصول کامل. احراز هویت پیامکی، مدیریت ایده‌ها، تیم‌سازی، سرمایه‌گذاری، بازارگاه، AI Gateway و سایر ماژول‌ها در مراحل بعدی ساخته می‌شوند.

## اجرای سریع با Python
1. Python 3.11 یا جدیدتر نصب کن.
2. وارد پوشه `server` شو.
3. محیط مجازی بساز و فعال کن.
4. وابستگی‌ها را نصب کن:
   `pip install -r requirements.txt`
5. فایل `.env.example` را به `.env` کپی کن و مقدار `DJANGO_SECRET_KEY` را تغییر بده.
6. دستورهای زیر را اجرا کن:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## اجرای PostgreSQL با Docker
از ریشه مخزن:
```bash
docker compose up -d db
```
سپس در فایل `server/.env` مقدار `DB_ENGINE=postgres` را قرار بده و سرور را اجرا کن.

## API
- `GET /api/v1/health/` — وضعیت سرویس
- `/admin/` — پنل مدیریت Django

## اصول امنیتی
- فایل `.env` و کلیدهای واقعی نباید commit شوند.
- برای محیط production باید `DJANGO_DEBUG=False` و `DJANGO_SECRET_KEY` امن تنظیم شود.
- قبل از انتشار عمومی، تنظیمات HTTPS، مجازسازی میزبان‌ها، پشتیبان‌گیری و سیاست دسترسی بازبینی شوند.
