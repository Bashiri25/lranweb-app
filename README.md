# ایده‌آفرین | IdeaFarin

بک‌اند پلتفرم ایده‌آفرین با Django REST Framework و معماری Modular Monolith.

## اجرای محلی
از پوشه server:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations accounts
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
در Linux/macOS از `cp .env.example .env` استفاده کن. اجرای اولیه با SQLite است.

## API
- GET `/api/v1/health/`
- POST `/api/v1/auth/token/`
- POST `/api/v1/auth/token/refresh/`
- GET/PATCH `/api/v1/accounts/me/`

این نسخه زیرساخت و حساب کاربری پایه است؛ سایر ماژول‌ها هنوز توسعه نیافته‌اند. کلیدها و فایل `.env` را در Git ثبت نکن.
