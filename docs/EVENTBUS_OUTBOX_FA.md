# زیرساخت رویدادهای داخلی و صف پایدار

اپلیکیشن `apps.eventbus` یک transactional outbox فراهم می‌کند تا تغییرات دامنه‌ای و رویداد متناظر بتوانند در یک تراکنش پایگاه داده ثبت شوند.

## قرارداد ثبت
از `record_event(...)` داخل `transaction.atomic()` همان عملیات دامنه استفاده کنید. در صورت rollback شدن تراکنش، رکورد رویداد نیز rollback می‌شود. کلید idempotency اختیاری است و از ثبت تکراری یک رویداد با همان کلید جلوگیری می‌کند. استفاده مجدد از همان کلید فقط وقتی پذیرفته می‌شود که نوع رویداد، payload و شناسه aggregate دقیقاً با رویداد اولیه یکسان باشند؛ تعارض داده با خطای اعتبارسنجی رد می‌شود و هرگز بی‌صدا به‌عنوان تکرار موفق پذیرفته نمی‌شود.

نمونه:
```python
from django.db import transaction
from apps.eventbus.services import record_event

with transaction.atomic():
    idea = Idea.objects.create(...)
    record_event(
        event_type="idea.created",
        aggregate_type="idea",
        aggregate_id=idea.pk,
        payload={"idea_public_id": str(idea.public_id)},
        idempotency_key=f"idea:{idea.public_id}:created",
    )
```

## چرخه تحویل
- `record_event`: تعداد تلاش مجاز را بین ۱ تا ۱۰۰ می‌پذیرد و شناسه aggregate را بدون truncation اجباری و با سقف طول اعتبارسنجی می‌کند.
- `claim_events`: رزرو دسته‌ای رویدادهای آماده با قفل کوتاه‌مدت و lease.
- `acknowledge_event(event_id, lease_token=...)`: ثبت پردازش موفق فقط با توکن lease فعال همان worker.
- `retry_event(event_id, lease_token=..., error=...)`: پاک‌کردن lease، ثبت خطای محدودشده و زمان‌بندی تلاش بعدی با backoff نمایی؛ worker قدیمی یا منقضی اجازه تغییر رویداد ندارد.
- پس از رسیدن تعداد تلاش‌ها به سقف، رویداد به وضعیت شکست نهایی می‌رود و برای بررسی دستی باقی می‌ماند.

## تضمین‌ها و محدودیت‌ها
- این الگو تحویل حداقل یک‌بار (at-least-once) را هدف می‌گیرد؛ مصرف‌کننده باید idempotent باشد.
- قفل ردیفی در پایگاه‌های داده پشتیبان `SELECT FOR UPDATE SKIP LOCKED` برای چند worker همزمان استفاده می‌شود. برای پردازش چند worker در محیط عملیاتی، PostgreSQL توصیه می‌شود؛ SQLite جایگزین قفل همزمانی production نیست.
- هر بار claim یک `lease_token` تصادفی صادر می‌کند. ack/retry باید همان توکن را همراه داشته باشند و lease نیز هنوز منقضی نشده باشد؛ این fencing مانع اثرگذاری worker قدیمی پس از واگذاری مجدد رویداد می‌شود.
- ثبت رویداد در همان تراکنش دامنه ضروری است؛ فراخوانی پس از commit می‌تواند شکاف از دست رفتن رویداد ایجاد کند.
- این مرحله فقط ذخیره‌سازی و primitives صف را فراهم می‌کند؛ هنوز هیچ handler خارجی یا اجرای خودکار payload فعال نشده است.
- payload نباید شامل رمز، توکن، شماره حساب، اطلاعات پرداخت خام یا داده حساس غیرضروری باشد.
- worker بعدی باید فقط handlerهای ثبت‌شده و allowlist را اجرا کند؛ payload هرگز کد یا دستور اجرایی نیست.
