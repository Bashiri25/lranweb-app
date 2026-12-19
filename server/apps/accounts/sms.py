import logging
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)

def send_verification_code(phone_number, code):
    # در محیط توسعه کد در لاگ سرور دیده می‌شود؛ در تولید باید درگاه واقعی متصل شود.
    backend = getattr(settings, "SMS_BACKEND", "console")
    if backend == "console" and settings.DEBUG:
        logger.warning("IDEAFARIN TEST SMS to %s: %s", phone_number, code)
        return
    raise ImproperlyConfigured(
        "درگاه پیامک تنظیم نشده است. SMS_BACKEND=console فقط برای توسعه مجاز است."
    )
