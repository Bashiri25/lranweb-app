"""Adapter ساده برای ارائه‌دهندگان سازگار با API چت؛ بدون وابستگی اجباری به سرویس خاص."""
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from django.conf import settings

class ProviderError(Exception):
    pass

def call_compatible_provider(provider, prompt, max_output_tokens=800, timeout=30):
    # کلیدها در تنظیمات محیطی نگهداری می‌شوند، نه در دیتابیس یا Git.
    keys = getattr(settings, "AI_PROVIDER_KEYS", {})
    api_key = keys.get(provider.code)
    if not api_key or not provider.base_url:
        raise ProviderError("provider_not_configured")
    url = provider.base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": provider.model_name,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
        "max_tokens": max_output_tokens,
    }
    request = Request(url, data=json.dumps(payload).encode("utf-8"), headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {api_key}"
    }, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise ProviderError("provider_request_failed") from exc
    try:
        answer = data["choices"][0]["message"]["content"]
        if not isinstance(answer, str):
            raise TypeError("message content is not text")
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError("provider_response_invalid") from exc
    usage = data.get("usage") or {}
    return {
        "answer": answer,
        "input_tokens": usage.get("prompt_tokens") or usage.get("input_tokens"),
        "output_tokens": usage.get("completion_tokens") or usage.get("output_tokens"),
    }
