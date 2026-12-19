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
python manage.py makemigrations accounts ideas teams experts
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
- `POST /api/v1/ideas/{public_id}/publish/` و `POST /api/v1/ideas/{public_id}/bookmark/`
- `GET/POST /api/v1/teams/`؛ ساخت تیم برای ایده خود
- `GET/PATCH /api/v1/teams/{public_id}/`
- `GET/POST /api/v1/teams/{public_id}/invitations/`
- `POST /api/v1/teams/invitations/{public_id}/respond/`
- `GET /api/v1/experts/profiles/` و `GET/PATCH /api/v1/experts/profiles/me/`
- `GET/POST /api/v1/experts/services/`
- `GET/PATCH/DELETE /api/v1/experts/services/{public_id}/` و `POST .../{public_id}/publish/`
- `GET/POST /api/v1/experts/requests/`

این نسخه زیرساخت، حساب کاربری، ایده‌ها، همکاری تیمی و پایه متخصصان/خدمات را فراهم می‌کند؛ سرمایه‌گذاری، پرداخت و AI هنوز پیاده‌سازی نشده‌اند. کلیدها و فایل `.env` را در Git ثبت نکن.
