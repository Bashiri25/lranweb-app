from pathlib import Path
from datetime import timedelta
from decouple import config, Csv

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = config("DJANGO_DEBUG", default=False, cast=bool)
SECRET_KEY = config("DJANGO_SECRET_KEY", default="")
if not SECRET_KEY:
    if DEBUG or config("CI", default=False, cast=bool):
        SECRET_KEY = "unsafe-local-and-test-only-key-do-not-deploy"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY is required. Generate a unique secret for this environment.")
if not DEBUG and SECRET_KEY == "unsafe-local-and-test-only-key-do-not-deploy":
    raise RuntimeError("Production requires a unique DJANGO_SECRET_KEY.")
IS_CI = config("CI", default=False, cast=bool)
_default_hosts = "127.0.0.1,localhost,testserver" if IS_CI else ("127.0.0.1,localhost" if DEBUG else "")
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default=_default_hosts, cast=Csv())
NUM_PROXIES = config("DJANGO_NUM_PROXIES", default=None, cast=int)
if not DEBUG and not IS_CI and NUM_PROXIES is None:
    raise RuntimeError("Production must set DJANGO_NUM_PROXIES to the number of trusted reverse proxies for correct client-IP throttling.")
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "corsheaders", "rest_framework", "rest_framework_simplejwt.token_blacklist",
    "apps.core", "apps.accounts", "apps.ideas", "apps.teams", "apps.experts",
    "apps.marketplace", "apps.commercial", "apps.workspace", "apps.notifications", "apps.documents",
    "apps.messaging", "apps.support", "apps.ai_gateway", "apps.investments", "apps.legal", "apps.extensions", "apps.eventbus", "apps.calendar",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "config.security_middleware.SecurityHeadersMiddleware", "corsheaders.middleware.CorsMiddleware",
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
CACHE_URL = config("CACHE_URL", default="").strip()
if CACHE_URL:
    CACHES = {
        "default": {
            "BACKEND": "django_redis.cache.RedisCache",
            "LOCATION": CACHE_URL,
            "OPTIONS": {
                "CLIENT_CLASS": "django_redis.client.DefaultClient",
                "SOCKET_CONNECT_TIMEOUT": 2,
                "SOCKET_TIMEOUT": 2,
                "IGNORE_EXCEPTIONS": False,
            },
            "KEY_PREFIX": "ideafarin",
        }
    }
else:
    if not DEBUG and not IS_CI:
        raise RuntimeError("Production requires CACHE_URL pointing to a shared Redis instance; local-memory throttling is not safe across workers.")
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "ideafarin-local-security-cache",
        }
    }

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
MEDIA_URL = "media/"
MAX_UPLOAD_BYTES = config("MAX_UPLOAD_BYTES", default=20 * 1024 * 1024, cast=int)
FILE_UPLOAD_MAX_MEMORY_SIZE = 2_500_000
DATA_UPLOAD_MAX_NUMBER_FIELDS = 200
DATA_UPLOAD_MAX_NUMBER_FILES = 10
FILE_UPLOAD_PERMISSIONS = 0o600
FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o700
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_BYTES + 1_000_000
ANTIVIRUS_SCAN_ENABLED = config(
    "ANTIVIRUS_SCAN_ENABLED", default=(not DEBUG and not IS_CI), cast=bool
)
CLAMAV_HOST = config("CLAMAV_HOST", default="").strip()
CLAMAV_PORT = config("CLAMAV_PORT", default=3310, cast=int)
CLAMAV_TIMEOUT = config("CLAMAV_TIMEOUT", default=15, cast=int)
if ANTIVIRUS_SCAN_ENABLED and not CLAMAV_HOST:
    raise RuntimeError("CLAMAV_HOST is required when antivirus scanning is enabled.")
if MAX_UPLOAD_BYTES < 1_000_000 or MAX_UPLOAD_BYTES > 100 * 1024 * 1024:
    raise RuntimeError("MAX_UPLOAD_BYTES must be between 1 MB and 100 MB.")

MEDIA_ROOT = BASE_DIR / "media"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
CORS_ALLOWED_ORIGINS = config("DJANGO_CORS_ALLOWED_ORIGINS", default="", cast=Csv())
CSRF_TRUSTED_ORIGINS = config("DJANGO_CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
REST_FRAMEWORK = {
    "NUM_PROXIES": NUM_PROXIES,
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.SanctionAwareJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute", "user": "300/minute",
        "ai_request": "5/minute", "registration": "3/hour", "password_reset": "5/hour",
        "phone_send": "5/hour", "phone_verify": "10/hour",
        "login_otp_request": "5/hour", "login_otp_verify": "10/hour",
        "password_login": "5/minute", "password_change": "5/hour",
        "google_login": "10/minute", "token_refresh": "30/minute",
        "manager_sensitive": "10/minute",
        "user_search": "30/minute",
        "support_report": "10/hour",
        "peer_rating": "10/day",
        "moderation_evidence": "120/hour",
        "moderation_appeal": "5/day",
        "community_group_create": "5/hour",
        "community_group_invite": "30/hour",
        "community_group_join_request": "10/hour",
        "calendar_event_create": "10/hour",
        "calendar_event_invite": "30/hour",
        "calendar_event_response": "30/hour",
        "calendar_minutes_write": "20/hour",
        "calendar_resource_write": "30/hour",
    },
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=20), "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True, "BLACKLIST_AFTER_ROTATION": True,
}
EMAIL_BACKEND = config("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@ideafarin.local")
PASSWORD_RESET_FRONTEND_URL = config("PASSWORD_RESET_FRONTEND_URL", default="http://localhost:3000/reset-password")
GOOGLE_OAUTH_CLIENT_ID = config("GOOGLE_OAUTH_CLIENT_ID", default="")
SMS_BACKEND = config("SMS_BACKEND", default="console")
KAVENEGAR_API_KEY = config("KAVENEGAR_API_KEY", default="")
KAVENEGAR_SENDER = config("KAVENEGAR_SENDER", default="")
if not DEBUG and not IS_CI and SMS_BACKEND == "console":
    raise RuntimeError("Production must use a real SMS_BACKEND; console is development-only.")
if SMS_BACKEND == "kavenegar" and not KAVENEGAR_API_KEY:
    raise RuntimeError("KAVENEGAR_API_KEY is required when SMS_BACKEND=kavenegar.")
if SMS_BACKEND not in ("console", "kavenegar"):
    raise RuntimeError("Unsupported SMS_BACKEND. Choose console or kavenegar.")
PAYOUT_ENCRYPTION_KEY = config("PAYOUT_ENCRYPTION_KEY", default="")
if not DEBUG and not IS_CI and not PAYOUT_ENCRYPTION_KEY:
    raise RuntimeError("Production requires a dedicated stable PAYOUT_ENCRYPTION_KEY.")
if PAYOUT_ENCRYPTION_KEY:
    from cryptography.fernet import Fernet
    try:
        Fernet(PAYOUT_ENCRYPTION_KEY.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        raise RuntimeError("PAYOUT_ENCRYPTION_KEY must be a valid Fernet key.")
AI_PROVIDER_KEYS = {
    "openai": config("AI_OPENAI_API_KEY", default=""),
    "compatible": config("AI_COMPATIBLE_API_KEY", default=""),
}
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_DOCUMENT_ROOT = config("PRIVATE_DOCUMENT_ROOT", default=str(BASE_DIR / "private_documents"))
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 1800
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_SAVE_EVERY_REQUEST = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
PASSWORD_RESET_TIMEOUT = 3600

# Production deployments must terminate HTTPS and set DJANGO_DEBUG=False.
SECURE_SSL_REDIRECT = config("DJANGO_SECURE_SSL_REDIRECT", default=(not DEBUG and not IS_CI), cast=bool)
SESSION_COOKIE_SECURE = config("DJANGO_SESSION_COOKIE_SECURE", default=(not DEBUG and not IS_CI), cast=bool)
CSRF_COOKIE_SECURE = config("DJANGO_CSRF_COOKIE_SECURE", default=(not DEBUG and not IS_CI), cast=bool)
SECURE_HSTS_SECONDS = config("DJANGO_SECURE_HSTS_SECONDS", default=31536000 if (not DEBUG and not IS_CI) else 0, cast=int)
SECURE_HSTS_INCLUDE_SUBDOMAINS = config("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS", default=(not DEBUG and not IS_CI), cast=bool)
SECURE_HSTS_PRELOAD = config("DJANGO_SECURE_HSTS_PRELOAD", default=(not DEBUG and not IS_CI), cast=bool)
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
if config("DJANGO_TRUST_X_FORWARDED_PROTO", default=False, cast=bool):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

if not DEBUG and SECRET_KEY == "unsafe-local-and-test-only-key-do-not-deploy":
    raise RuntimeError("Production requires a unique DJANGO_SECRET_KEY.")
if not DEBUG and not ALLOWED_HOSTS:
    raise RuntimeError("Production requires explicit DJANGO_ALLOWED_HOSTS.")

# فایل‌های اسناد محرمانه خارج از MEDIA_ROOT نگهداری می‌شوند.

