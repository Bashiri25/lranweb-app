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
python manage.py makemigrations accounts ideas teams experts marketplace workspace notifications documents messaging ai_gateway investments legal
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS از `cp .env.example .env` استفاده کن.

## اجرای Docker (PostgreSQL)
در ریشه مخزن، `server/.env.example` را به `server/.env` کپی کن و `docker compose up --build` را اجرا کن.

## API
- `/api/v1/health/` سلامت سرویس
- `/api/v1/auth/token/` و `/api/v1/auth/token/refresh/` ورود JWT
- `/api/v1/accounts/` حساب کاربری
- `/api/v1/ideas/` ایده‌ها و انتشار
- `/api/v1/teams/` تیم‌ها و دعوت‌نامه‌ها
- `/api/v1/experts/` متخصصان و خدمات
- `/api/v1/marketplace/` فروشنده، محصولات و سفارش‌های اولیه
- `/api/v1/workspace/` فضای کاری، وظایف و نقاط عطف
- `/api/v1/notifications/` اعلان‌ها
- `/api/v1/documents/` اسناد و دسترسی‌ها
- `/api/v1/messaging/` پیام‌رسان خصوصی مستقل
- `/api/v1/ai/` درگاه هوش مصنوعی (نیازمند پیکربندی ارائه‌دهنده)
- `/api/v1/investments/` پیشنهاد سرمایه‌گذاری و ثبت داخلی سهام
- `/api/v1/agreements/` توافق‌نامه‌ها و گردش پاسخ

## هشدارهای مهم
ماژول سهام فقط دفتر ثبت داخلی است و مالکیت حقوقی ایجاد نمی‌کند. توافق‌نامه‌ها فعلاً گردش تأیید داخل پلتفرم‌اند، نه امضای دیجیتال معتبر. پردازش ابری محتوای محرمانه در AI مسدود است؛ اطلاعات حساس هم بدون رضایت صریح ارسال نمی‌شود. پرداخت واقعی، تسویه، احراز هویت حقوقی، ذخیره‌سازی خصوصی فایل و امضای الکترونیکی معتبر هنوز نیازمند پیاده‌سازی و بررسی تخصصی‌اند. شبکه اجتماعی موجود دست‌نخورده باقی می‌ماند. همه ماژول‌ها پیش از انتشار نیازمند migrationهای نسخه‌بندی‌شده، تست خودکار و بازبینی امنیتی هستند. هرگز `.env` یا کلیدهای واقعی را در Git ثبت نکن.
