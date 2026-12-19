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
python manage.py makemigrations accounts ideas teams experts marketplace workspace
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS از `cp .env.example .env` استفاده کن.

## اجرای Docker (PostgreSQL)
در ریشه مخزن، `server/.env.example` را به `server/.env` کپی کن و `docker compose up --build` را اجرا کن. مقادیر پیش‌فرض DB فقط برای توسعه محلی‌اند.

## API پایه
- `GET /api/v1/health/`
- `POST /api/v1/auth/token/` و `POST /api/v1/auth/token/refresh/`
- `GET/PATCH /api/v1/accounts/me/`
- `/api/v1/ideas/` ایده‌ها، انتشار و ذخیره
- `/api/v1/teams/` تیم‌ها و دعوت‌نامه‌ها
- `/api/v1/experts/` پروفایل متخصصان، خدمات و درخواست‌ها
- `/api/v1/marketplace/` فروشنده، محصولات و سفارش‌های اولیه
- `/api/v1/workspace/` فضای کاری، وظایف و نقاط عطف

## وضعیت توسعه
زیرساخت، حساب کاربری، ایده‌ها، تیم‌سازی، متخصصان/خدمات، پایه بازارگاه و فضای کاری در مخزن قرار گرفته‌اند. درگاه پرداخت واقعی، تسویه فروشندگان، مدیریت ارسال کامل، پیام‌رسان، اعلان، اسناد امن، سرمایه‌گذاری و AI Gateway هنوز پیاده‌سازی نشده‌اند. همه این‌ها نیازمند تست و بازبینی امنیتی پیش از انتشار عمومی هستند. هرگز `.env` یا کلیدهای واقعی را در Git ثبت نکن.
