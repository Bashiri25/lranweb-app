from django.contrib import admin
from .models import SecureDocument, DocumentAccess, DocumentAuditLog
admin.site.register(SecureDocument)
admin.site.register(DocumentAccess)
admin.site.register(DocumentAuditLog)
