from django.db import transaction
from django.utils import timezone

from .models import InternalServiceUsage, OrganizationMember


@transaction.atomic
def record_internal_service_usage(
    *,
    beneficiary,
    service_code,
    description="",
    reference="",
    retail_value=None,
    internal_cost=None,
    charged_amount=0,
    charge_type=InternalServiceUsage.ChargeType.INCLUDED,
    used_at=None,
):
    """ثبت مصرف خدمت توسط اعضای فعال مجموعه، بدون تبدیل آن به فروش بیرونی.

    هزینه و ارزش عادی فقط وقتی ثبت می‌شوند که محاسبه معتبر از سمت سرور موجود باشد.
    کاربران خارج از مجموعه هیچ ردیف مصرف داخلی ایجاد نمی‌کنند.
    """
    memberships = OrganizationMember.objects.select_related("organization").filter(
        user=beneficiary,
        status=OrganizationMember.Status.ACTIVE,
        organization__is_active=True,
    )
    timestamp = used_at or timezone.now()
    rows = [
        InternalServiceUsage(
            organization=membership.organization,
            beneficiary=beneficiary,
            recorded_by=beneficiary,
            service_code=service_code,
            description=description,
            reference=reference,
            retail_value=retail_value,
            internal_cost=internal_cost,
            charged_amount=charged_amount,
            currency=membership.organization.currency,
            charge_type=charge_type,
            status=InternalServiceUsage.Status.APPROVED,
            used_at=timestamp,
        )
        for membership in memberships
    ]
    return InternalServiceUsage.objects.bulk_create(rows)
