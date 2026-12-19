from pathlib import PurePath

from rest_framework import serializers


MAX_DOCUMENT_SIZE = 20 * 1024 * 1024

# Explicit allowlist. Executables, scripts, HTML, SVG and archives are rejected.
_ALLOWED_EXTENSIONS = {
    ".pdf": "pdf",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".png": "png",
    ".webp": "webp",
    ".txt": "text",
    ".csv": "text",
}


def _detect_kind(data):
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if b"\x00" not in data:
        try:
            data.decode("utf-8", errors="strict")
            return "text"
        except UnicodeDecodeError:
            pass
    return None


def validate_private_document(uploaded_file):
    """Validate size, extension and file signature; client MIME is never trusted."""
    if uploaded_file.size <= 0:
        raise serializers.ValidationError("فایل خالی قابل بارگذاری نیست.")
    if uploaded_file.size > MAX_DOCUMENT_SIZE:
        raise serializers.ValidationError("حجم فایل نباید بیشتر از ۲۰ مگابایت باشد.")

    original_name = str(uploaded_file.name or "")
    if any(ord(char) < 32 for char in original_name) or "\x00" in original_name:
        raise serializers.ValidationError("نام فایل معتبر نیست.")

    extension = PurePath(original_name).suffix.lower()
    expected_kind = _ALLOWED_EXTENSIONS.get(extension)
    if expected_kind is None:
        raise serializers.ValidationError(
            "این نوع فایل پشتیبانی نمی‌شود. فرمت‌های مجاز: PDF، JPG، PNG، WEBP، TXT و CSV."
        )

    try:
        uploaded_file.seek(0)
        content = uploaded_file.read(MAX_DOCUMENT_SIZE + 1)
    finally:
        uploaded_file.seek(0)

    if len(content) != uploaded_file.size:
        raise serializers.ValidationError("خواندن فایل کامل نبود؛ دوباره تلاش کنید.")

    actual_kind = _detect_kind(content)
    if actual_kind is None or actual_kind != expected_kind:
        raise serializers.ValidationError("محتوای فایل با پسوند آن مطابقت ندارد یا فایل معتبر نیست.")

    return uploaded_file
