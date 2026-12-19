from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateDocumentStorage(FileSystemStorage):
    """ذخیره‌سازی اسناد خارج از MEDIA_ROOT و بدون URL عمومی."""

    def __init__(self, location=None, base_url=None):
        super().__init__(
            location=location or settings.PRIVATE_DOCUMENT_ROOT,
            base_url=None,
        )
