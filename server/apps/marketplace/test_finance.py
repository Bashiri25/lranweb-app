from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import (
    Order, PaymentTransaction, PaymentCapture, SellerPaymentAllocation,
    SellerProfile, StoreMembership,
)


User = get_user_model()


class SellerFinancialAllocationsAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="finance-owner", password="Strong-Password-123!")
        self.member = User.objects.create_user(username="finance-member", password="Strong-Password-123!")
        self.outsider = User.objects.create_user(username="finance-outsider", password="Strong-Password-123!")
        self.other_owner = User.objects.create_user(username="finance-other-owner", password="Strong-Password-123!")
        self.store = SellerProfile.objects.create(user=self.owner, store_name="فروشگاه مالی")
        self.other_store = SellerProfile.objects.create(user=self.other_owner, store_name="فروشگاه محرمانه")

        buyer = User.objects.create_user(username="finance-buyer", password="Strong-Password-123!")
        order = Order.objects.create(
            buyer=buyer, total_amount=10000, subtotal_amount=10000,
            shipping_name="خریدار", shipping_phone="09120000000",
            shipping_address="نشانی آزمایشی",
        )
        payment = PaymentTransaction.objects.create(
            order=order, buyer=buyer, amount=10000, currency="IRR",
            provider="zarinpal", status=PaymentTransaction.Status.SUCCEEDED,
            idempotency_key="finance-test-payment-001",
        )
        capture = PaymentCapture.objects.create(
            transaction=payment, order=order, provider="zarinpal",
            provider_reference="finance-test-ref-001", amount=10000,
            currency="IRR", verified_at=timezone.now(),
        )
        self.allocation = SellerPaymentAllocation.objects.create(
            capture=capture, seller=self.store, subtotal_amount=10000,
            discount_amount=0, platform_discount_amount=0,
            seller_payable_amount=10000, commission_amount=500,
            seller_receivable_amount=9500, commission_status="calculated",
            net_paid_amount=10000,
        )

        other_order = Order.objects.create(
            buyer=buyer, total_amount=20000, subtotal_amount=20000,
            shipping_name="خریدار", shipping_phone="09120000000",
            shipping_address="نشانی دیگر",
        )
        other_payment = PaymentTransaction.objects.create(
            order=other_order, buyer=buyer, amount=20000, currency="IRR",
            provider="zarinpal", status=PaymentTransaction.Status.SUCCEEDED,
            idempotency_key="finance-test-payment-002",
        )
        other_capture = PaymentCapture.objects.create(
            transaction=other_payment, order=other_order, provider="zarinpal",
            provider_reference="finance-test-ref-002", amount=20000,
            currency="IRR", verified_at=timezone.now(),
        )
        SellerPaymentAllocation.objects.create(
            capture=other_capture, seller=self.other_store, subtotal_amount=20000,
            discount_amount=0, platform_discount_amount=0,
            seller_payable_amount=20000, commission_amount=1000,
            seller_receivable_amount=19000, commission_status="calculated",
            net_paid_amount=20000,
        )
        self.url = "/api/v1/marketplace/seller/finance/allocations/"

    def test_owner_can_read_only_own_store_financial_allocations(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["seller_receivable_amount"], 9500)
        self.assertEqual(response.data["results"][0]["record_type"], "accrued_receivable")
        self.assertNotIn("فروشگاه محرمانه", str(response.data))

    def test_finance_permission_is_required_for_store_collaborator(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_orders"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

        membership = StoreMembership.objects.get(seller=self.store, user=self.member)
        membership.permissions = ["view_finances"]
        membership.save(update_fields=["permissions", "updated_at"])
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)

    def test_unrelated_user_cannot_read_other_store_finances(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)

    def test_invalid_pagination_is_rejected(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(self.url, {"limit": 500})
        self.assertEqual(response.status_code, 400)
