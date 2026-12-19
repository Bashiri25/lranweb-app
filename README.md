# ایده‌آفرین | IdeaFarin

بک‌اند پلتفرم ایده‌آفرین با Django REST Framework و معماری Modular Monolith.

## اجرای محلی (SQLite)
از پوشه `server`:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations accounts ideas teams experts marketplace workspace notifications documents messaging
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS از `cp .env.example .env` استفاده کن.

## اجرای Docker (PostgreSQL)
در ریشه مخزن، `server/.env.example` را به `server/.env` کپی کن و `docker compose up --build` را اجرا کن. مقادیر پیش‌فرض DB فقط برای توسعه محلی‌اند.

## API
- `/api/v1/health/` سلامت سرویس
- `/api/v1/auth/token/` و `/api/v1/auth/token/refresh/` توکن ورود
- `/api/v1/accounts/` حساب کاربری
- `/api/v1/ideas/` ایده‌ها، انتشار و ذخیره
- `/api/v1/teams/` تیم‌ها و دعوت‌نامه‌ها
- `/api/v1/experts/` پروفایل متخصصان، خدمات و درخواست‌ها
- `/api/v1/marketplace/` فروشنده، محصولات و سفارش‌های اولیه
- `/api/v1/workspace/` فضای کاری، وظایف و نقاط عطف
- `/api/v1/notifications/` مرکز اعلان‌ها
- `/api/v1/documents/` اسناد و دسترسی‌های محدود
- `/api/v1/messaging/` پیام‌رسان خصوصی مستقل

## نکات امنیتی و وضعیت
ماژول پیام‌رسان مستقل است و به ساختار شبکه اجتماعی موجود دست نمی‌زند. اسناد از طریق API کنترل دسترسی می‌شوند؛ برای انتشار واقعی باید ذخیره‌سازی خصوصی و دانلود کنترل‌شده سمت سرور تنظیم شود. فعلاً امضای دیجیتال معتبر NDA، رمزنگاری سرتاسری پیام‌ها، پرداخت واقعی، تسویه فروشندگان، سرمایه‌گذاری و AI Gateway پیاده‌سازی نشده‌اند. همه بخش‌ها قبل از انتشار نیازمند migrationهای نسخه‌بندی‌شده، تست خودکار و بازبینی امنیتی هستند. هرگز `.env` یا کلیدهای واقعی را در Git ثبت نکن.
