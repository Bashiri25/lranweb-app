from pathlib import Path
from datetime import timedelta
from decouple import config, Csv

BASE_DIR = Path(__file__).resolve().parent.parent
# Fail closed: development must opt in to DEBUG via its local environment.
DEBUG = config("DJANGO_DEBUG", default=False, cast=bool)
SECRET_KEY = config("DJANGO_SECRET_KEY", default="")
if not SECRET_KEY:
    raise RuntimeError("Set DJANGO_SECRET_KEY in the environment.")
if not DEBUG and len(SECRET_KEY) < 50:
    raise RuntimeError("DJANGO_SECRET_KEY must contain at least 50 characters when DEBUG=False.")
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="127.0.0.1,localhost", cast=Csv())
if not DEBUG and (not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS):
    raise RuntimeError("Set explicit DJANGO_ALLOWED_HOSTS values when DEBUG=False.")
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles", "django.contrib.humanize",
    "corsheaders", "rest_framework", "rest_framework_simplejwt.token_blacklist",
    "apps.core", "apps.accounts", "apps.ideas", "apps.teams", "apps.experts",
    "apps.marketplace", "apps.workspace", "apps.notifications", "apps.documents",
    "apps.messaging", "apps.ai_gateway", "apps.investments", "apps.legal", "apps.calendar", "apps.organization.apps.OrganizationConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "whitenoise.middleware.WhiteNoiseMiddleware", "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware", "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware", "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request", "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
if config("DB_ENGINE", default="sqlite").lower() == "postgres":
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.postgresql", "NAME": config("DB_NAME", default="ideafarin"),
        "USER": config("DB_USER", default="ideafarin"), "PASSWORD": config("DB_PASSWORD", default=""),
        "HOST": config("DB_HOST", default="127.0.0.1"), "PORT": config("DB_PORT", default="5432"),
        "CONN_MAX_AGE": 60,
    }}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CORS_ALLOWED_ORIGINS = config("DJANGO_CORS_ALLOWED_ORIGINS", default="", cast=Csv())
CSRF_TRUSTED_ORIGINS = config("DJANGO_CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
TRUSTED_PROXY_IPS = tuple(
    item.strip() for item in config("TRUSTED_PROXY_IPS", default="").split(",") if item.strip()
)

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.SessionBoundJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute",
        "user": "120/minute",
        "ai_request": "5/minute", "registration": "3/hour", "password_reset": "5/hour",
        "phone_send": "5/hour", "phone_verify": "10/hour",
        "login_otp_request": "5/hour", "login_otp_verify": "10/hour",
        "session_management": "30/minute",
        "platform_admin_login_request": "3/minute", "platform_admin_login_verify": "5/minute",
        "payment_intent": "5/minute", "payment_callback": "60/minute",
        "calendar_event_create": "10/hour",
        "calendar_event_invite": "30/hour",
        "calendar_event_response": "30/hour",
        "calendar_minutes_write": "20/hour",
        "calendar_resource_write": "30/hour",
        "global_search": "30/minute",
        "message_attachment_upload": "20/hour",
        "platform_admin_message": "60/minute",
    },
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=20), "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True, "BLACKLIST_AFTER_ROTATION": True,
    "CHECK_REVOKE_TOKEN": True,
}
EMAIL_BACKEND = config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@ideafarin.local")
PASSWORD_RESET_FRONTEND_URL = config("PASSWORD_RESET_FRONTEND_URL", default="http://localhost:3000/reset-password")
AI_PROVIDER_KEYS = {
    "openai": config("AI_OPENAI_API_KEY", default=""),
    "compatible": config("AI_COMPATIBLE_API_KEY", default=""),
}
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_DOCUMENT_ROOT = config("PRIVATE_DOCUMENT_ROOT", default=str(BASE_DIR / "private_documents"))
SECURE_MESSAGE_ATTACHMENT_ROOT = config(
    "PRIVATE_MESSAGE_ATTACHMENT_ROOT", default=str(BASE_DIR / "private_message_attachments")
)
CLAMSCAN_BINARY = config("CLAMSCAN_BINARY", default="clamscan")
MESSAGE_ATTACHMENT_SCAN_TIMEOUT = config("MESSAGE_ATTACHMENT_SCAN_TIMEOUT", default=15, cast=int)
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
# Trust the forwarded scheme only because the production backend is reachable through the private Caddy network.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = config("DJANGO_SECURE_SSL_REDIRECT", default=not DEBUG, cast=bool)
SESSION_COOKIE_SECURE = config("DJANGO_SESSION_COOKIE_SECURE", default=not DEBUG, cast=bool)
CSRF_COOKIE_SECURE = config("DJANGO_CSRF_COOKIE_SECURE", default=not DEBUG, cast=bool)
SECURE_HSTS_SECONDS = config("DJANGO_SECURE_HSTS_SECONDS", default=31536000 if not DEBUG else 0, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = config("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=False, cast=bool)
SECURE_HSTS_PRELOAD = config("DJANGO_SECURE_HSTS_PRELOAD", default=False, cast=bool)
if not DEBUG:
    if SECURE_SSL_REDIRECT and not CSRF_TRUSTED_ORIGINS:
        raise RuntimeError("Set DJANGO_CSRF_TRUSTED_ORIGINS to HTTPS origins when SSL redirect is enabled.")
    if SECURE_HSTS_PRELOAD and (
        SECURE_HSTS_SECONDS < 31536000 or not SECURE_HSTS_INCLUDE_SUBDOMAINS
    ):
        raise RuntimeError("HSTS preload requires at least one year and includeSubDomains.")
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# فایل‌های اسناد محرمانه خارج از MEDIA_ROOT نگهداری می‌شوند.


# Zarinpal v4: keep merchant credentials in environment variables, never in source control.
ZARINPAL_MERCHANT_ID = config("ZARINPAL_MERCHANT_ID", default="")
ZARINPAL_CALLBACK_URL = config("ZARINPAL_CALLBACK_URL", default="")
ZARINPAL_SANDBOX = config("ZARINPAL_SANDBOX", default=False, cast=bool)


# سقف اندازه فایل اسناد خصوصی (پیش‌فرض ۲۵ مگابایت).
PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES = config(
    "PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES", default=25 * 1024 * 1024, cast=int
)
if PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES <= 0:
    raise RuntimeError("PRIVATE_DOCUMENT_MAX_UPLOAD_BYTES must be greater than zero.")
