from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateDocumentStorage(FileSystemStorage):
    """ذخیره‌سازی اسناد خارج از رسانه عمومی با مجوز محدود فایل و پوشه."""

    def __init__(self, location=None, base_url=None):
        super().__init__(
            location=location or settings.PRIVATE_DOCUMENT_ROOT,
            base_url=None,
            file_permissions_mode=0o600,
            directory_permissions_mode=0o700,
        )
        # FileSystemStorage در صورت base_url=None از MEDIA_URL استفاده می‌کند.
        # اینجا صریحاً URL عمومی را غیرفعال می‌کنیم.
        self.base_url = None

    def url(self, name):
        raise ValueError("Private documents do not have public URLs.")
