import io
import zipfile
from pathlib import Path
from rest_framework import serializers
from .models import SecureDocument, DocumentAccess

class SecureDocumentSerializer(serializers.ModelSerializer):
    # فایل فقط قابل ارسال است؛ URL عمومی فایل به پاسخ API اضافه نمی‌شود.
    file = serializers.FileField(write_only=True, required=False)

    MAX_FILE_SIZE = 25 * 1024 * 1024
    ALLOWED_EXTENSIONS = {
        ".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt", ".csv",
        ".docx", ".xlsx", ".pptx", ".odt", ".ods", ".rtf",
    }

    def validate_file(self, uploaded_file):
        suffix = Path(uploaded_file.name).suffix.lower()
        if suffix not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError("نوع فایل مجاز نیست.")
        if uploaded_file.size > self.MAX_FILE_SIZE:
            raise serializers.ValidationError("حجم فایل نباید بیشتر از ۲۵ مگابایت باشد.")

        # پسوند و Content-Type ارسالی مرورگر قابل اعتماد نیست؛ امضای واقعی فایل را بررسی کن.
        header = uploaded_file.read(16)
        uploaded_file.seek(0)
        valid = False
        if suffix == ".pdf":
            valid = header.startswith(b"%PDF-")
        elif suffix == ".png":
            valid = header.startswith(bytes.fromhex("89504e470d0a1a0a"))
        elif suffix in {".jpg", ".jpeg"}:
            valid = header.startswith(bytes.fromhex("ffd8ff"))
        elif suffix == ".webp":
            valid = header.startswith(b"RIFF") and header[8:12] == b"WEBP"
        elif suffix == ".rtf":
            valid = header.startswith(bytes([123, 92, 114, 116, 102]))
        elif suffix in {".txt", ".csv"}:
            sample = uploaded_file.read(4096)
            uploaded_file.seek(0)
            try:
                sample.decode("utf-8-sig")
                valid = bytes([0]) not in sample
            except UnicodeDecodeError:
                valid = False
        elif suffix in {".docx", ".xlsx", ".pptx", ".odt", ".ods"}:
            try:
                with zipfile.ZipFile(uploaded_file) as archive:
                    names = set(archive.namelist())
                    required = {
                        ".docx": "word/document.xml",
                        ".xlsx": "xl/workbook.xml",
                        ".pptx": "ppt/presentation.xml",
                        ".odt": "content.xml",
                        ".ods": "content.xml",
                    }[suffix]
                    valid = required in names and "[Content_Types].xml" in names if suffix in {".docx", ".xlsx", ".pptx"} else required in names
            except (zipfile.BadZipFile, KeyError, OSError):
                valid = False
            finally:
                uploaded_file.seek(0)

        if not valid:
            raise serializers.ValidationError("محتوای فایل با پسوند اعلام‌شده مطابقت ندارد.")
        return uploaded_file

    class Meta:
        model = SecureDocument
        fields = ["public_id", "title", "description", "file", "classification", "is_active", "created_at", "updated_at"]
        read_only_fields = ["public_id", "is_active", "created_at", "updated_at"]

class DocumentAccessSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.public_id", read_only=True)
    class Meta:
        model = DocumentAccess
        fields = ["id", "user_id", "expires_at", "revoked_at", "created_at"]
        read_only_fields = fields
