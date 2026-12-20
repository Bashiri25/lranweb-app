from django.core.management.base import BaseCommand

from apps.marketplace.gateway import GatewayError, ZarinpalGateway
from apps.marketplace.models import Order, PaymentTransaction
from apps.marketplace.services import (
    fail_unpaid_payment_and_release,
    record_verified_payment,
)


class Command(BaseCommand):
    help = "Reconcile expired pending Zarinpal payments directly with the provider."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=100)

    def handle(self, *args, **options):
        gateway = ZarinpalGateway()
        if not gateway.configured:
            self.stderr.write(self.style.ERROR("Zarinpal is not configured; no payments were checked."))
            return

        batch_size = max(1, min(int(options["batch_size"]), 500))
        now = __import__("django.utils.timezone", fromlist=["now"]).now()
        payments = list(
            PaymentTransaction.objects.filter(
                provider=ZarinpalGateway.PROVIDER,
                status=PaymentTransaction.Status.PENDING,
                provider_authority__gt="",
                order__status=Order.Status.PENDING,
                order__payment_expires_at__lte=now,
            )
            .select_related("order")
            .order_by("order__payment_expires_at", "pk")[:batch_size]
        )

        checked = paid = failed = waiting = errors = 0
        for payment in payments:
            checked += 1
            try:
                provider_status = gateway.inquire_payment(
                    authority=payment.provider_authority
                )
                if provider_status in {"PAID", "VERIFIED"}:
                    verification = gateway.verify_payment(
                        authority=payment.provider_authority,
                        amount=payment.amount,
                    )
                    if not verification["verified"]:
                        waiting += 1
                        continue
                    record_verified_payment(
                        payment.pk,
                        provider=ZarinpalGateway.PROVIDER,
                        provider_reference=verification["provider_reference"],
                        captured_amount=payment.amount,
                        currency=payment.currency,
                    )
                    paid += 1
                elif provider_status in {"FAILED", "REVERSED"}:
                    if fail_unpaid_payment_and_release(
                        payment.pk,
                        reason=f"Provider inquiry status: {provider_status}.",
                    ):
                        failed += 1
                    else:
                        waiting += 1
                else:
                    # IN_BANK means the outcome is not final; keep stock reserved.
                    waiting += 1
            except (GatewayError, ValueError) as exc:
                errors += 1
                self.stderr.write(
                    self.style.WARNING(
                        f"Payment {payment.public_id} needs another reconciliation attempt: {str(exc)[:180]}"
                    )
                )

        self.stdout.write(self.style.SUCCESS(
            f"Checked: {checked}; captured: {paid}; released: {failed}; still pending: {waiting}; errors: {errors}."
        ))
