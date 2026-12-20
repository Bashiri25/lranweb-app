# زیرساخت رویدادهای داخلی و صف پایدار

اپلیکیشن `apps.eventbus` یک transactional outbox فراهم می‌کند تا تغییرات دامنه‌ای و رویداد متناظر بتوانند در یک تراکنش پایگاه داده ثبت شوند.

## قرارداد ثبت
از `record_event(...)` داخل `transaction.atomic()` همان عملیات دامنه استفاده کنید. در صورت rollback شدن تراکنش، رکورد رویداد نیز rollback می‌شود. کلید idempotency اختیاری است و از ثبت تکراری یک رویداد با همان کلید جلوگیری می‌کند.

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
- `claim_events`: رزرو دسته‌ای رویدادهای آماده با قفل کوتاه‌مدت و lease.
- `acknowledge_event`: ثبت پردازش موفق.
- `retry_event`: پاک‌کردن lease، ثبت خطای محدودشده و زمان‌بندی تلاش بعدی با backoff نمایی.
- پس از رسیدن تعداد تلاش‌ها به سقف، رویداد به وضعیت شکست نهایی می‌رود و برای بررسی دستی باقی می‌ماند.

## تضمین‌ها و محدودیت‌ها
- این الگو تحویل حداقل یک‌بار (at-least-once) را هدف می‌گیرد؛ مصرف‌کننده باید idempotent باشد.
- قفل ردیفی در پایگاه‌های داده پشتیبان `SELECT FOR UPDATE SKIP LOCKED` برای چند worker همزمان استفاده می‌شود.
- ثبت رویداد در همان تراکنش دامنه ضروری است؛ فراخوانی پس از commit می‌تواند شکاف از دست رفتن رویداد ایجاد کند.
- این مرحله فقط ذخیره‌سازی و primitives صف را فراهم می‌کند؛ هنوز هیچ handler خارجی یا اجرای خودکار payload فعال نشده است.
- payload نباید شامل رمز، توکن، شماره حساب، اطلاعات پرداخت خام یا داده حساس غیرضروری باشد.
- worker بعدی باید فقط handlerهای ثبت‌شده و allowlist را اجرا کند؛ payload هرگز کد یا دستور اجرایی نیست.
