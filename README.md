# ایده‌آفرین | IdeaFarin

بک‌اند پلتفرم ایده‌آفرین با Django REST Framework و معماری Modular Monolith.

## اجرای محلی
از پوشه `server`:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations accounts ideas teams
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS از `cp .env.example .env` استفاده کن. اجرای اولیه با SQLite است.

## API
- `GET /api/v1/health/`
- `POST /api/v1/auth/token/` و `POST /api/v1/auth/token/refresh/`
- `GET/PATCH /api/v1/accounts/me/`
- `GET/POST /api/v1/ideas/`؛ ساخت پیش‌نویس نیازمند ورود است
- `GET/PATCH/DELETE /api/v1/ideas/{public_id}/`
- `POST /api/v1/ideas/{public_id}/publish/`
- `POST /api/v1/ideas/{public_id}/bookmark/`؛ ذخیره/لغو ذخیره
- `GET/POST /api/v1/teams/`؛ فهرست تیم‌ها و ساخت تیم برای ایده خود
- `GET/PATCH /api/v1/teams/{public_id}/`
- `GET/POST /api/v1/teams/{public_id}/invitations/`؛ مشاهده/ارسال دعوت‌نامه
- `POST /api/v1/teams/invitations/{public_id}/respond/`؛ پذیرش یا رد دعوت

فهرست عمومی فقط ایده‌های منتشرشده و عمومی را نشان می‌دهد. مالک به پیش‌نویس‌ها و ایده‌های خصوصی خودش دسترسی دارد.

## Docker
از ریشه مخزن: `docker compose up --build` (ابتدا `server/.env` را از نمونه بساز).

این نسخه زیرساخت، حساب کاربری، ایده‌ها و همکاری تیمی پایه را فراهم می‌کند؛ سایر ماژول‌ها هنوز توسعه نیافته‌اند. کلیدها و فایل `.env` را در Git ثبت نکن.
