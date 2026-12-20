import io
import json
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.core.management import call_command
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APITestCase

from .gateway import GatewayError, ZarinpalGateway
from .models import (
    Order, OrderItem, PaymentCapture, PaymentTransaction,
    Product, SellerProfile,
)
from django.contrib.auth import get_user_model


User = get_user_model()


class ZarinpalAdapterTests(SimpleTestCase):
    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/api/v1/marketplace/payments/zarinpal/callback/",
        ZARINPAL_SANDBOX=True,
    )
    @patch("apps.marketplace.gateway.urlopen")
    def test_create_payment_sends_irr_amount_and_returns_sandbox_url(self, mocked_urlopen):
        mocked_urlopen.return_value.__enter__.return_value.read.return_value = json.dumps({
            "data": {"code": 100, "authority": "A000000000000000000000000000000001"},
            "errors": [],
        }).encode()
        gateway = ZarinpalGateway()
        result = gateway.create_payment(
            amount=250000, description="سفارش آزمایشی", order_public_id="order-1",
        )
        self.assertEqual(
            result["payment_url"],
            "https://sandbox.zarinpal.com/pg/StartPay/A000000000000000000000000000000001",
        )
        request = mocked_urlopen.call_args.args[0]
        payload = json.loads(request.data.decode())
        self.assertEqual(payload["amount"], 250000)
        self.assertEqual(payload["currency"], "IRR")
        self.assertEqual(payload["merchant_id"], "12345678-1234-1234-1234-123456789012")

    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/callback/",
        ZARINPAL_SANDBOX=False,
    )
    @patch("apps.marketplace.gateway.urlopen")
    def test_verify_accepts_provider_verified_code_and_reference(self, mocked_urlopen):
        mocked_urlopen.return_value.__enter__.return_value.read.return_value = json.dumps({
            "data": {"code": 100, "ref_id": 987654321},
            "errors": [],
        }).encode()
        result = ZarinpalGateway().verify_payment(
            authority="A000000000000000000000000000000002", amount=90000,
        )
        self.assertTrue(result["verified"])
        self.assertEqual(result["provider_reference"], "987654321")
        payload = json.loads(mocked_urlopen.call_args.args[0].data.decode())
        self.assertEqual(payload["amount"], 90000)
        self.assertEqual(payload["authority"], "A000000000000000000000000000000002")

    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="http://insecure.example.com/callback/",
    )
    def test_http_callback_url_is_rejected(self):
        with self.assertRaises(GatewayError):
            ZarinpalGateway().create_payment(
                amount=1000, description="test", order_public_id="order",
            )


class ZarinpalCallbackTests(APITestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username="zarinpal-callback-buyer", password="Strong-Password-928!")
        seller_user = User.objects.create_user(username="zarinpal-callback-seller", password="Strong-Password-928!")
        seller = SellerProfile.objects.create(user=seller_user, store_name="فروشگاه پرداخت", is_active=True)
        product = Product.objects.create(
            seller=seller, title="محصول پرداخت", description="شرح",
            category="عمومی", price_amount=1000, stock_quantity=0,
            status=Product.Status.ACTIVE,
        )
        self.order = Order.objects.create(
            buyer=self.buyer, total_amount=1000, subtotal_amount=1000,
            shipping_name="گیرنده", shipping_phone="09120000000",
            shipping_address="نشانی",
        )
        OrderItem.objects.create(
            order=self.order, product=product, seller=seller,
            product_title=product.title, unit_price=1000, quantity=1,
            line_total=1000, commission_rate_bps=1000,
            commission_basis="seller_gross", commission_status="awaiting_capture",
        )
        self.payment = PaymentTransaction.objects.create(
            order=self.order, buyer=self.buyer, amount=1000, currency="IRR",
            provider="zarinpal", provider_authority="A000000000000000000000000000000003",
            status=PaymentTransaction.Status.PENDING,
            idempotency_key="zarinpal-callback-test-001",
        )
        self.url = "/api/v1/marketplace/payments/zarinpal/callback/"

    @patch("apps.marketplace.views.ZarinpalGateway.verify_payment")
    def test_nok_browser_callback_still_uses_provider_verification(self, mocked_verify):
        mocked_verify.return_value = {"verified": False, "code": "-51"}
        response = self.client.get(self.url, {
            "Authority": self.payment.provider_authority, "Status": "NOK",
        })
        self.assertEqual(response.status_code, 400)
        self.payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(self.payment.status, PaymentTransaction.Status.FAILED)
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        mocked_verify.assert_called_once()

    @patch("apps.marketplace.views.ZarinpalGateway.verify_payment")
    def test_ok_callback_uses_server_verification_and_captures_once(self, mocked_verify):
        mocked_verify.return_value = {
            "verified": True, "already_verified": False,
            "provider_reference": "987654322",
        }
        response = self.client.get(self.url, {
            "Authority": self.payment.provider_authority, "Status": "OK",
        })
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertEqual(self.payment.status, PaymentTransaction.Status.SUCCEEDED)
        self.assertEqual(PaymentCapture.objects.filter(transaction=self.payment).count(), 1)

        duplicate = self.client.get(self.url, {
            "Authority": self.payment.provider_authority, "Status": "OK",
        })
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(PaymentCapture.objects.filter(transaction=self.payment).count(), 1)
        mocked_verify.assert_called_once()


class ZarinpalPaymentIntentIntegrationTests(APITestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username="zarinpal-intent-buyer", password="Strong-Password-928!")
        seller_user = User.objects.create_user(username="zarinpal-intent-seller", password="Strong-Password-928!")
        seller = SellerProfile.objects.create(user=seller_user, store_name="فروشگاه درگاه", is_active=True)
        product = Product.objects.create(
            seller=seller, title="کالای پرداخت", description="شرح",
            category="عمومی", price_amount=50000, stock_quantity=0,
            status=Product.Status.ACTIVE,
        )
        self.order = Order.objects.create(
            buyer=self.buyer, total_amount=50000, subtotal_amount=50000,
            shipping_name="گیرنده", shipping_phone="09120000000",
            shipping_address="نشانی",
        )
        OrderItem.objects.create(
            order=self.order, product=product, seller=seller,
            product_title=product.title, unit_price=50000, quantity=1,
            line_total=50000, commission_rate_bps=500,
            commission_basis="seller_gross", commission_status="awaiting_capture",
        )
        self.client.force_authenticate(self.buyer)
        self.url = f"/api/v1/marketplace/orders/{self.order.public_id}/payment-intent/"

    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/api/v1/marketplace/payments/zarinpal/callback/",
        ZARINPAL_SANDBOX=True,
    )
    @patch("apps.marketplace.views.ZarinpalGateway.create_payment")
    def test_configured_gateway_creates_one_pending_attempt_and_returns_url(self, mocked_create):
        mocked_create.return_value = {
            "authority": "A000000000000000000000000000000004",
            "payment_url": "https://sandbox.zarinpal.com/pg/StartPay/A000000000000000000000000000000004",
        }
        first = self.client.post(self.url, {"idempotency_key": "intent-zp-001"}, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.data["payment"]["provider"], "zarinpal")
        self.assertEqual(first.data["payment"]["status"], PaymentTransaction.Status.PENDING)
        self.assertEqual(first.data["payment_url"], mocked_create.return_value["payment_url"])
        self.assertEqual(PaymentTransaction.objects.filter(order=self.order).count(), 1)

        second = self.client.post(self.url, {"idempotency_key": "intent-zp-002"}, format="json")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["payment"]["public_id"], first.data["payment"]["public_id"])
        mocked_create.assert_called_once()

    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/api/v1/marketplace/payments/zarinpal/callback/",
        ZARINPAL_SANDBOX=True,
    )
    @patch("apps.marketplace.views.ZarinpalGateway.create_payment")
    def test_definite_gateway_request_failure_releases_reserved_stock(self, mocked_create):
        mocked_create.side_effect = GatewayError("gateway unavailable")
        response = self.client.post(self.url, {"idempotency_key": "intent-zp-fail-001"}, format="json")
        self.assertEqual(response.status_code, 502)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        payment = PaymentTransaction.objects.get(order=self.order)
        self.assertEqual(payment.status, PaymentTransaction.Status.FAILED)
        product = Product.objects.get(title="کالای پرداخت")
        self.assertEqual(product.stock_quantity, 1)


class ZarinpalReconciliationCommandTests(ZarinpalCallbackTests):
    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/api/v1/marketplace/payments/zarinpal/callback/",
        ZARINPAL_SANDBOX=True,
    )
    @patch("apps.marketplace.gateway.ZarinpalGateway.verify_payment")
    @patch("apps.marketplace.gateway.ZarinpalGateway.inquire_payment")
    def test_expired_paid_payment_is_verified_and_captured(self, mocked_inquiry, mocked_verify):
        mocked_inquiry.return_value = "PAID"
        mocked_verify.return_value = {
            "verified": True, "already_verified": False,
            "provider_reference": "987654323",
        }
        Order.objects.filter(pk=self.order.pk).update(
            payment_expires_at=timezone.now() - timedelta(minutes=2)
        )
        output = io.StringIO()
        call_command("reconcile_zarinpal_payments", stdout=output)
        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertEqual(self.payment.status, PaymentTransaction.Status.SUCCEEDED)
        self.assertEqual(PaymentCapture.objects.filter(transaction=self.payment).count(), 1)
        self.assertIn("captured: 1", output.getvalue())

    @override_settings(
        ZARINPAL_MERCHANT_ID="12345678-1234-1234-1234-123456789012",
        ZARINPAL_CALLBACK_URL="https://shop.example.com/api/v1/marketplace/payments/zarinpal/callback/",
        ZARINPAL_SANDBOX=True,
    )
    @patch("apps.marketplace.gateway.ZarinpalGateway.inquire_payment")
    def test_expired_failed_payment_releases_reserved_stock(self, mocked_inquiry):
        mocked_inquiry.return_value = "FAILED"
        Order.objects.filter(pk=self.order.pk).update(
            payment_expires_at=timezone.now() - timedelta(minutes=2)
        )
        output = io.StringIO()
        call_command("reconcile_zarinpal_payments", stdout=output)
        self.order.refresh_from_db()
        self.payment.refresh_from_db()
        product = Product.objects.get(title="محصول پرداخت")
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        self.assertEqual(self.payment.status, PaymentTransaction.Status.FAILED)
        self.assertEqual(product.stock_quantity, 1)
        self.assertIn("released: 1", output.getvalue())
