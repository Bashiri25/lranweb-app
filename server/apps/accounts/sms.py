import json
import logging
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

logger = logging.getLogger(__name__)


def _send_kavenegar(phone_number, message):
    api_key = getattr(settings, "KAVENEGAR_API_KEY", "")
    sender = getattr(settings, "KAVENEGAR_SENDER", "")
    if not api_key:
        raise ImproperlyConfigured("KAVENEGAR_API_KEY تنظیم نشده است.")
    endpoint = f"https://api.kavenegar.com/v1/{api_key}/sms/send.json"
    payload = {"receptor": phone_number, "message": message}
    if sender:
        payload["sender"] = sender
    request = Request(
        endpoint,
        data=urlencode(payload).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            result = json.loads(response.read(65536).decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
        # Never log the API URL, credentials, phone number, or verification code.
        logger.error("SMS gateway request failed (%s).", type(exc).__name__)
        raise RuntimeError("ارسال پیامک از درگاه ناموفق بود.") from None
    status = result.get("return", {}).get("status")
    if status != 200:
        logger.error("SMS gateway rejected a message (status=%s).", status)
        raise RuntimeError("درگاه پیامک ارسال پیام را تأیید نکرد.")
    return result


def send_verification_code(phone_number, code):
    backend = getattr(settings, "SMS_BACKEND", "console")
    if backend == "console" and settings.DEBUG:
        logger.warning("IDEAFARIN TEST SMS sent to configured development console.")
        return
    if backend == "kavenegar":
        return _send_kavenegar(
            phone_number,
            f"کد تأیید شما: {code}\nاعتبار: ۳ دقیقه",
        )
    raise ImproperlyConfigured(
        "درگاه پیامک معتبر تنظیم نشده است. در تولید از SMS_BACKEND=kavenegar استفاده کنید."
    )
