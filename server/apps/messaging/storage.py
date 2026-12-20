from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils.deconstruct import deconstructible


@deconstructible
class PrivateMessageAttachmentStorage(FileSystemStorage):
    """ذخیره‌سازی خصوصی پیوست پیام‌ها خارج از مسیر رسانه عمومی."""

    def __init__(self, location=None, base_url=None):
        super().__init__(
            location=location or settings.SECURE_MESSAGE_ATTACHMENT_ROOT,
            base_url=None,
            file_permissions_mode=0o600,
            directory_permissions_mode=0o700,
        )
        self.base_url = None

    def url(self, name):
        raise ValueError("Private message attachments do not have public URLs.")
