import json
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings


class GatewayError(Exception):
    """A safe, user-independent gateway communication or response error."""


class ZarinpalGateway:
    PROVIDER = "zarinpal"
    PRODUCTION_API = "https://api.zarinpal.com/pg/v4/payment"
    SANDBOX_API = "https://sandbox.zarinpal.com/pg/v4/payment"

    def __init__(self):
        self.merchant_id = str(getattr(settings, "ZARINPAL_MERCHANT_ID", "") or "").strip()
        self.callback_url = str(getattr(settings, "ZARINPAL_CALLBACK_URL", "") or "").strip()
        self.sandbox = bool(getattr(settings, "ZARINPAL_SANDBOX", False))

    @property
    def configured(self):
        return bool(
            re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", self.merchant_id)
            and self.callback_url.startswith("https://")
        )

    @property
    def api_base(self):
        return self.SANDBOX_API if self.sandbox else self.PRODUCTION_API

    def _post(self, endpoint, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(
            f"{self.api_base}/{endpoint}.json",
            data=body,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": "Lranweb-Marketplace/1.0",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=12) as response:
                raw = response.read(1024 * 128)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            # Do not expose request headers, merchant id, or raw provider payload.
            raise GatewayError("ارتباط امن با درگاه پرداخت برقرار نشد.") from exc
        try:
            result = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GatewayError("پاسخ درگاه پرداخت قابل پردازش نیست.") from exc
        if not isinstance(result, dict):
            raise GatewayError("ساختار پاسخ درگاه پرداخت معتبر نیست.")
        return result

    def create_payment(self, *, amount, description, order_public_id):
        if not self.configured:
            raise GatewayError("تنظیمات درگاه زرین‌پال کامل نیست.")
        if not isinstance(amount, int) or amount < 1:
            raise GatewayError("مبلغ پرداخت معتبر نیست.")
        if not self.callback_url.startswith("https://"):
            raise GatewayError("نشانی بازگشت درگاه باید HTTPS باشد.")
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", self.merchant_id):
            raise GatewayError("شناسه پذیرنده زرین‌پال معتبر نیست.")

        result = self._post("request", {
            "merchant_id": self.merchant_id,
            "amount": amount,
            "currency": "IRR",
            "callback_url": self.callback_url,
            "description": str(description)[:255],
            "metadata": {"order_id": str(order_public_id)},
        })
        data = result.get("data") or {}
        if data.get("code") != 100:
            # Store only a short provider code in internal logs/status, never credentials.
            code = str(data.get("code", "unknown"))[:40]
            raise GatewayError(f"درگاه درخواست پرداخت را نپذیرفت (کد {code}).")
        authority = str(data.get("authority", "")).strip()
        if not authority or len(authority) > 160:
            raise GatewayError("شناسه پرداخت دریافتی از درگاه معتبر نیست.")
        host = "https://sandbox.zarinpal.com" if self.sandbox else "https://www.zarinpal.com"
        return {
            "authority": authority,
            "payment_url": f"{host}/pg/StartPay/{authority}",
        }

    def inquire_payment(self, *, authority):
        if not self.configured:
            raise GatewayError("تنظیمات درگاه زرین‌پال کامل نیست.")
        result = self._post("inquiry", {
            "merchant_id": self.merchant_id,
            "authority": authority,
        })
        data = result.get("data") or {}
        if data.get("code") != 100:
            errors = result.get("errors") or {}
            code = errors.get("code", data.get("code", "unknown"))
            raise GatewayError(f"استعلام وضعیت پرداخت ناموفق بود (کد {str(code)[:40]}).")
        payment_status = str(data.get("status", "")).strip().upper()
        if payment_status not in {"PAID", "VERIFIED", "IN_BANK", "FAILED", "REVERSED"}:
            raise GatewayError("وضعیت دریافتی از استعلام درگاه شناخته‌شده نیست.")
        return payment_status

    def verify_payment(self, *, authority, amount):
        if not self.configured:
            raise GatewayError("تنظیمات درگاه زرین‌پال کامل نیست.")
        result = self._post("verify", {
            "merchant_id": self.merchant_id,
            "authority": authority,
            "amount": amount,
        })
        data = result.get("data") or {}
        code = data.get("code")
        if code not in (100, 101):
            provider_error = result.get("errors") or {}
            code = provider_error.get("code", code if code is not None else "unknown")
            return {"verified": False, "code": str(code)[:40]}
        reference = str(data.get("ref_id", "")).strip()
        if not reference or len(reference) > 160:
            raise GatewayError("شناسه مرجع تأیید پرداخت از درگاه معتبر نیست.")
        return {
            "verified": True,
            "already_verified": code == 101,
            "provider_reference": reference,
        }
