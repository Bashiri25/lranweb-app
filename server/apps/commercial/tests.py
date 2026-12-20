from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import SimpleTestCase
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework.exceptions import ValidationError
from apps.marketplace.models import Order, OrderItem, Product, SellerProfile
from .models import PlatformManagerAccount, CommissionRule, CommissionCharge, DiscountCode, SubscriptionPlan, CommercialAuditLog, ManagerEquityTransferRequest, ManagerEquityOpeningProposal, EquityHolder, EquityLedgerEntry, FinancialAccount, FinancialTransaction, FinancialLedgerEntry, ManagerCommissionAllocation, ManagerCommissionPayoutRequest, EmployeeSalaryExpense, EquityHolderCommissionAllocation, EmployeeSalaryExpenseAllocation

User = get_user_model()


class AuditRedactionTests(SimpleTestCase):
    def test_audit_output_masks_nested_personal_and_financial_identifiers(self):
        from apps.commercial.views import _redact_audit_value
        source = {
            "recipient_identifier": "NATIONAL-ID-SECRET",
            "identifier": "PRIVATE-ID",
            "bank_account": "BANK-SECRET",
            "safe_status": "approved",
            "nested": [{"email": "private@example.test", "amount": "1000"}],
        }
        redacted = _redact_audit_value(source)
        self.assertEqual(redacted["recipient_identifier"], "[محافظت‌شده]")
        self.assertEqual(redacted["identifier"], "[محافظت‌شده]")
        self.assertEqual(redacted["bank_account"], "[محافظت‌شده]")
        self.assertEqual(redacted["safe_status"], "approved")
        self.assertEqual(redacted["nested"][0]["email"], "[محافظت‌شده]")
        self.assertEqual(redacted["nested"][0]["amount"], "1000")


class CommercialManagerAccessTests(APITestCase):
    def setUp(self):
        self.manager_one = User.objects.create_user(username="commercial-manager-one", password="StrongPass123!", display_name="مدیر اول")
        self.manager_two = User.objects.create_user(username="commercial-manager-two", password="StrongPass123!", display_name="مدیر دوم")
        self.member = User.objects.create_user(username="commercial-member", password="StrongPass123!")
        PlatformManagerAccount.objects.create(user=self.manager_one, slot=PlatformManagerAccount.Slot.FIRST)
        PlatformManagerAccount.objects.create(user=self.manager_two, slot=PlatformManagerAccount.Slot.SECOND)

    def test_both_platform_managers_can_set_commission_rates(self):
        url = "/api/v1/commercial/commissions/"
        for manager, rate in ((self.manager_one, "12.50"), (self.manager_two, "14.00")):
            self.client.force_authenticate(manager)
            response = self.client.post(url, {
                "scope": "marketplace", "category": "default",
                "rate_percent": rate, "effective_at": timezone.now().isoformat(),
            }, format="json")
            self.assertEqual(response.status_code, 201)
        self.assertEqual(CommissionRule.objects.count(), 2)
        self.assertEqual(CommercialAuditLog.objects.filter(entity_type="commission_rule").count(), 2)
        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.manager_one, target_type="commercial_settings").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.manager_two, target_type="commercial_settings").exists())

    def test_regular_user_cannot_manage_commission_or_discount_codes(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.post("/api/v1/commercial/commissions/", {
            "scope": "marketplace", "category": "default", "rate_percent": "5",
            "effective_at": timezone.now().isoformat(),
        }, format="json").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/commercial/discount-codes/", {}, format="json").status_code, 403)

    def test_both_managers_can_set_versioned_subscription_prices(self):
        url = "/api/v1/commercial/subscription-plans/"
        self.client.force_authenticate(self.manager_one)
        older = self.client.post(url, {
            "code": "basic", "title": "اشتراک پایه", "amount": 99000,
            "currency": "IRR", "billing_period_days": 30,
            "features": {"can_create_ideas": True, "max_active_ideas": 5, "advanced_analytics": False},
            "effective_at": (timezone.now() - timedelta(days=1)).isoformat(),
        }, format="json")
        self.assertEqual(older.status_code, 201)
        self.client.force_authenticate(self.manager_two)
        newer = self.client.post(url, {
            "code": "basic", "title": "اشتراک پایه", "amount": 129000,
            "currency": "IRR", "billing_period_days": 30,
            "features": {"can_create_ideas": True, "max_active_ideas": 20, "advanced_analytics": True, "priority_support": True},
            "effective_at": timezone.now().isoformat(),
        }, format="json")
        self.assertEqual(newer.status_code, 201)
        manager_history = self.client.get(url)
        self.assertEqual(len(manager_history.data["results"]), 2)
        self.client.force_authenticate(None)
        public_list = self.client.get(url)
        self.assertEqual(public_list.status_code, 200)
        self.assertEqual(len(public_list.data["results"]), 1)
        self.assertEqual(public_list.data["results"][0]["amount"], 129000)
        public_plan = public_list.data["results"][0]
        self.assertEqual(public_plan["features"]["max_active_ideas"], 20)
        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.manager_one, title="نسخه جدید تنظیمات اشتراک").exists())

    def test_manager_can_create_and_disable_discount_code(self):
        self.client.force_authenticate(self.manager_two)
        response = self.client.post("/api/v1/commercial/discount-codes/", {
            "code": "welcome-20", "title": "تخفیف خوش‌آمدگویی", "scope": "both",
            "discount_type": "percent", "value": "20", "currency": "IRR",
            "starts_at": (timezone.now() - timedelta(minutes=1)).isoformat(),
            "expires_at": (timezone.now() + timedelta(days=7)).isoformat(),
            "max_redemptions": 100, "max_per_user": 1,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        detail = "/api/v1/commercial/discount-codes/" + response.data["public_id"] + "/"
        disabled = self.client.patch(detail, {"is_active": False}, format="json")
        self.assertEqual(disabled.status_code, 200)
        self.assertFalse(disabled.data["is_active"])
        self.assertTrue(CommercialAuditLog.objects.filter(entity_type="discount_code", action="discount_code.updated").exists())


    def test_commission_rules_are_independent_per_section_and_category(self):
        self.client.force_authenticate(self.manager_one)
        url = "/api/v1/commercial/commissions/"
        created = []
        for scope, category, rate in (
            ("marketplace", "books", "7.00"),
            ("services", "web_design", "12.00"),
            ("experts", "legal", "9.50"),
            ("investments", "startup", "3.00"),
            ("ideas", "startup", "2.00"),
            ("communities", "sponsored_post", "5.00"),
            ("teams", "workspace", "4.00"),
            ("digital_products", "software", "8.00"),
            ("advertising", "banner", "15.00"),
            ("subscriptions", "renewal", "1.00"),
            ("events", "ticket", "6.00"),
        ):
            response = self.client.post(url, {
                "scope": scope, "category": category, "rate_percent": rate,
                "effective_at": timezone.now().isoformat(),
            }, format="json")
            self.assertEqual(response.status_code, 201, response.data)
            created.append(response.data)

        self.assertEqual(CommissionRule.objects.count(), len(created))
        marketplace = self.client.get(url + "?scope=marketplace")
        self.assertEqual(marketplace.status_code, 200)
        self.assertEqual(len(marketplace.data["results"]), 1)
        self.assertEqual(marketplace.data["results"][0]["rate_percent"], "7.00")

        services = self.client.get(url + "?scope=services&category=web_design")
        self.assertEqual(services.status_code, 200)
        self.assertEqual(len(services.data["results"]), 1)
        self.assertEqual(services.data["results"][0]["rate_percent"], "12.00")


    def test_approved_equity_transfer_updates_both_balances_and_writes_immutable_ledger(self):
        manager_account = PlatformManagerAccount.objects.get(user=self.manager_one)
        manager_account.equity_percent = Decimal("25.00")
        manager_account.save(update_fields=["equity_percent", "updated_at"])
        url = "/api/v1/commercial/manager-equity-transfers/"
        self.client.force_authenticate(self.manager_one)
        created = self.client.post(url, {
            "recipient_name": "سهام‌دار آزمایشی",
            "recipient_identifier": "shareholder-test-77",
            "equity_percent": "7.50",
            "reason": "واگذاری بخشی از سهام",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        transfer_id = created.data["public_id"]
        holder = EquityHolder.objects.get(identifier="shareholder-test-77")
        self.assertEqual(holder.equity_percent, Decimal("0.00"))
        self.client.force_authenticate(self.manager_two)
        approved = self.client.post(f"{url}{transfer_id}/review/", {
            "decision": "approve", "review_note": "تأیید شد"
        }, format="json")
        self.assertEqual(approved.status_code, 200, approved.data)
        manager_account.refresh_from_db()
        holder.refresh_from_db()
        self.assertEqual(manager_account.equity_percent, Decimal("17.50"))
        self.assertEqual(holder.equity_percent, Decimal("7.50"))
        entry = EquityLedgerEntry.objects.get(transfer_request__public_id=transfer_id)
        self.assertEqual(entry.amount_percent, Decimal("7.50"))
        self.assertEqual(entry.source_balance_before, Decimal("25.00"))
        self.assertEqual(entry.source_balance_after, Decimal("17.50"))
        self.assertEqual(entry.balance_before, Decimal("0.00"))
        self.assertEqual(entry.balance_after, Decimal("7.50"))
        with self.assertRaises(ValueError):
            entry.delete()

    def test_pending_equity_transfers_reserve_available_shares(self):
        account = PlatformManagerAccount.objects.get(user=self.manager_one)
        account.equity_percent = Decimal("10.00")
        account.save(update_fields=["equity_percent", "updated_at"])
        self.client.force_authenticate(self.manager_one)
        url = "/api/v1/commercial/manager-equity-transfers/"
        payload = {
            "recipient_name": "سهام‌دار اول", "recipient_identifier": "holder-a",
            "equity_percent": "7.00",
        }
        first = self.client.post(url, payload, format="json")
        self.assertEqual(first.status_code, 201, first.data)
        payload["recipient_name"] = "سهام‌دار دوم"
        payload["recipient_identifier"] = "holder-b"
        payload["equity_percent"] = "4.00"
        second = self.client.post(url, payload, format="json")
        self.assertEqual(second.status_code, 400)



class ManagerInitialEquityApprovalTests(APITestCase):
    def setUp(self):
        self.manager_one = User.objects.create_user(username="opening-manager-one", password="StrongPass123!")
        self.manager_two = User.objects.create_user(username="opening-manager-two", password="StrongPass123!")
        self.member = User.objects.create_user(username="opening-member", password="StrongPass123!")
        self.first = PlatformManagerAccount.objects.create(
            user=self.manager_one, slot=PlatformManagerAccount.Slot.FIRST
        )
        self.second = PlatformManagerAccount.objects.create(
            user=self.manager_two, slot=PlatformManagerAccount.Slot.SECOND
        )
        self.url = "/api/v1/commercial/manager-equity-opening-proposals/"

    def test_initial_shares_are_only_applied_after_other_manager_approves(self):
        self.client.force_authenticate(self.manager_one)
        created = self.client.post(self.url, {
            "manager_one_percent": "60.00",
            "manager_two_percent": "40.00",
            "reason": "توافق اولیه دو مدیر",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        proposal_id = created.data["public_id"]
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual(self.first.equity_percent, Decimal("0.00"))
        self.assertEqual(self.second.equity_percent, Decimal("0.00"))
        self.assertEqual(EquityLedgerEntry.objects.filter(
            entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE
        ).count(), 0)

        self.client.force_authenticate(self.manager_one)
        self.assertEqual(self.client.post(
            f"{self.url}{proposal_id}/review/",
            {"decision": "approve"}, format="json"
        ).status_code, 403)

        self.client.force_authenticate(self.manager_two)
        approved = self.client.post(
            f"{self.url}{proposal_id}/review/",
            {"decision": "approve", "review_note": "توافق شد"},
            format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual(self.first.equity_percent, Decimal("60.00"))
        self.assertEqual(self.second.equity_percent, Decimal("40.00"))
        entries = EquityLedgerEntry.objects.filter(
            entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE
        )
        self.assertEqual(entries.count(), 2)
        self.assertEqual(entries.get(manager=self.first).balance_after, Decimal("60.00"))
        self.assertEqual(entries.get(manager=self.second).balance_after, Decimal("40.00"))
        self.assertFalse(entries.filter(holder__isnull=False).exists())

    def test_initial_share_allocation_must_total_exactly_one_hundred(self):
        self.client.force_authenticate(self.manager_one)
        response = self.client.post(self.url, {
            "manager_one_percent": "55.00",
            "manager_two_percent": "40.00",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(ManagerEquityOpeningProposal.objects.exists())

    def test_second_manager_can_reject_without_changing_shares(self):
        self.client.force_authenticate(self.manager_one)
        created = self.client.post(self.url, {
            "manager_one_percent": "50.00",
            "manager_two_percent": "50.00",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.client.force_authenticate(self.manager_two)
        rejected = self.client.post(
            f"{self.url}{created.data['public_id']}/review/",
            {"decision": "reject", "review_note": "نیازمند مذاکره مجدد"},
            format="json",
        )
        self.assertEqual(rejected.status_code, 200, rejected.data)
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual(self.first.equity_percent, Decimal("0.00"))
        self.assertEqual(self.second.equity_percent, Decimal("0.00"))
        self.assertFalse(EquityLedgerEntry.objects.filter(
            entry_type=EquityLedgerEntry.EntryType.OPENING_BALANCE
        ).exists())

    def test_regular_user_cannot_propose_or_review_initial_equity(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {}).status_code, 403)

class TreasuryLedgerWorkflowTests(APITestCase):
    def setUp(self):
        self.manager_one = User.objects.create_user(username="treasury-manager-one", password="StrongPass123!")
        self.manager_two = User.objects.create_user(username="treasury-manager-two", password="StrongPass123!")
        self.member = User.objects.create_user(username="treasury-member", password="StrongPass123!")
        PlatformManagerAccount.objects.create(user=self.manager_one, slot=PlatformManagerAccount.Slot.FIRST)
        PlatformManagerAccount.objects.create(user=self.manager_two, slot=PlatformManagerAccount.Slot.SECOND)
        self.account = FinancialAccount.objects.create(
            code="main-treasury", title="خزانه اصلی", currency="IRR"
        )
        self.base_url = "/api/v1/commercial/financial-transactions/"

    def _create_transaction(self, direction="in", amount="100000", purpose="capital", reference="BANK-REF-001"):
        self.client.force_authenticate(self.manager_one)
        return self.client.post(self.base_url, {
            "account": self.account.pk, "direction": direction, "purpose": purpose,
            "amount": amount, "description": "ثبت آورده آزمایشی",
            "external_reference": reference,
        }, format="json")

    def test_incoming_funds_require_second_manager_and_post_once_to_ledger(self):
        created = self._create_transaction()
        self.assertEqual(created.status_code, 201, created.data)
        transaction_id = created.data["public_id"]
        self.assertEqual(created.data["status"], "pending")
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("0.00"))

        self.client.force_authenticate(self.manager_one)
        self.assertEqual(self.client.post(
            f"{self.base_url}{transaction_id}/review/",
            {"decision": "approve"}, format="json"
        ).status_code, 403)

        self.client.force_authenticate(self.manager_two)
        approved = self.client.post(
            f"{self.base_url}{transaction_id}/review/",
            {"decision": "approve", "review_note": "با سند بانکی تطبیق شد"},
            format="json",
        )
        self.assertEqual(approved.status_code, 200, approved.data)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("100000.00"))
        entry = FinancialLedgerEntry.objects.get(transaction__public_id=transaction_id)
        self.assertEqual(entry.balance_before, Decimal("0.00"))
        self.assertEqual(entry.balance_after, Decimal("100000.00"))
        self.assertEqual(entry.amount, Decimal("100000.00"))
        self.assertEqual(FinancialLedgerEntry.objects.count(), 1)
        with self.assertRaises(ValueError):
            entry.delete()

    def test_outgoing_transaction_cannot_overdraw_account(self):
        self.account.balance = Decimal("500.00")
        self.account.save(update_fields=["balance", "updated_at"])
        created = self._create_transaction(direction="out", amount="501", purpose="expense")
        self.assertEqual(created.status_code, 201, created.data)
        transaction_id = created.data["public_id"]
        self.client.force_authenticate(self.manager_two)
        response = self.client.post(
            f"{self.base_url}{transaction_id}/review/",
            {"decision": "approve"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("500.00"))
        self.assertFalse(FinancialLedgerEntry.objects.exists())

    def test_financial_summary_uses_only_posted_ledger_entries(self):
        incoming = self._create_transaction(reference="BANK-REF-IN")
        self.assertEqual(incoming.status_code, 201, incoming.data)
        self.client.force_authenticate(self.manager_two)
        self.client.post(
            f"{self.base_url}{incoming.data['public_id']}/review/",
            {"decision": "approve"}, format="json"
        )

        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("100000.00"))
        outgoing = self._create_transaction(direction="out", amount="25000",
                                            purpose="expense", reference="BANK-REF-OUT")
        self.assertEqual(outgoing.status_code, 201, outgoing.data)
        self.client.force_authenticate(self.manager_two)
        paid = self.client.post(
            f"{self.base_url}{outgoing.data['public_id']}/review/",
            {"decision": "approve"}, format="json"
        )
        self.assertEqual(paid.status_code, 200, paid.data)

        report = self.client.get("/api/v1/commercial/financial-summary/")
        self.assertEqual(report.status_code, 200)
        row = report.data["currencies"][0]
        self.assertEqual(row["inflows"], "100000.00")
        self.assertEqual(row["outflows"], "25000.00")
        self.assertEqual(row["net_cash_flow"], "75000.00")
        self.assertEqual(row["current_active_account_balances"], "75000.00")
        self.assertEqual(row["by_purpose"]["capital"]["inflows"], "100000.00")
        self.assertEqual(row["by_purpose"]["expense"]["outflows"], "25000.00")

    def test_regular_user_cannot_create_or_read_financial_transactions(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(self.base_url).status_code, 403)
        self.assertEqual(self.client.post(self.base_url, {}).status_code, 403)

    def test_duplicate_external_reference_is_rejected(self):
        first = self._create_transaction()
        self.assertEqual(first.status_code, 201, first.data)
        duplicate = self._create_transaction()
        self.assertEqual(duplicate.status_code, 400)

    def test_financial_account_balance_cannot_be_set_through_account_api(self):
        self.client.force_authenticate(self.manager_one)
        response = self.client.post("/api/v1/commercial/financial-accounts/", {
            "code": "reserve-fund", "title": "حساب ذخیره", "currency": "IRR",
            "balance": "999999999",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        created = FinancialAccount.objects.get(code="reserve-fund")
        self.assertEqual(created.balance, Decimal("0.00"))

    def test_rejected_transaction_never_changes_balance(self):
        created = self._create_transaction()
        transaction_id = created.data["public_id"]
        self.client.force_authenticate(self.manager_two)
        response = self.client.post(
            f"{self.base_url}{transaction_id}/review/",
            {"decision": "reject", "review_note": "سند کافی نیست"},
            format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.account.refresh_from_db()
        self.assertEqual(self.account.balance, Decimal("0.00"))
        self.assertFalse(FinancialLedgerEntry.objects.exists())


class MarketplaceCommercialCheckoutTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user(username="checkout-manager", password="StrongPass123!")
        PlatformManagerAccount.objects.create(user=self.manager, slot=PlatformManagerAccount.Slot.FIRST)
        self.buyer = User.objects.create_user(username="checkout-buyer", password="StrongPass123!")
        self.seller_user = User.objects.create_user(username="checkout-seller", password="StrongPass123!")
        seller = SellerProfile.objects.create(user=self.seller_user, store_name="فروشگاه آزمایشی", is_active=True)
        self.product = Product.objects.create(
            seller=seller, title="کتاب آزمایشی", description="شرح", category="books",
            price_amount=10000, stock_quantity=10, status=Product.Status.ACTIVE,
        )
        CommissionRule.objects.create(
            scope=CommissionRule.Scope.MARKETPLACE, category="books", rate_percent="10.00",
            effective_at=timezone.now() - timedelta(days=1), created_by=self.manager,
        )
        self.code = DiscountCode.objects.create(
            code="BOOK10", title="تخفیف کتاب", scope=DiscountCode.Scope.MARKETPLACE,
            discount_type=DiscountCode.DiscountType.PERCENT, value="10", currency="IRR",
            starts_at=timezone.now() - timedelta(minutes=1),
            expires_at=timezone.now() + timedelta(days=1), max_redemptions=10,
            max_per_user=1, created_by=self.manager,
        )
        self.client.force_authenticate(self.buyer)

    def _create_order(self, discount_code="BOOK10"):
        return self.client.post("/api/v1/marketplace/orders/", {
            "items": [{"product_id": str(self.product.public_id), "quantity": 1}],
            "shipping_name": "خریدار", "shipping_phone": "09120000000",
            "shipping_address": "نشانی آزمایشی", "discount_code": discount_code,
        }, format="json")

    def test_checkout_applies_discount_and_snapshots_category_commission(self):
        response = self._create_order()
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(public_id=response.data["public_id"])
        self.assertEqual(order.subtotal_amount, 10000)
        self.assertEqual(order.discount_amount, 1000)
        self.assertEqual(order.total_amount, 9000)
        self.assertEqual(order.commission_amount, 900)
        line = OrderItem.objects.get(order=order)
        self.assertEqual(line.commission_rate, 10)
        self.assertEqual(line.commission_amount, 900)
        self.assertEqual(line.discount_amount, 1000)
        self.assertNotIn("commission_amount", response.data)
        self.assertNotIn("commission_amount", response.data["items"][0])
        self.client.force_authenticate(self.seller_user)
        seller_orders = self.client.get("/api/v1/marketplace/orders/seller/")
        self.assertEqual(seller_orders.data["results"][0]["items"][0]["commission_amount"], 900)

    def test_discount_code_cannot_exceed_per_user_limit(self):
        first = self._create_order()
        self.assertEqual(first.status_code, 201)
        second = self._create_order()
        self.assertEqual(second.status_code, 400)

    def test_order_rejects_mixed_currency_items(self):
        usd_product = Product.objects.create(
            seller=self.product.seller, title="محصول دلاری", description="شرح", category="books",
            price_amount=100, currency="USD", stock_quantity=2, status=Product.Status.ACTIVE,
        )
        response = self.client.post("/api/v1/marketplace/orders/", {
            "items": [
                {"product_id": str(self.product.public_id), "quantity": 1},
                {"product_id": str(usd_product.public_id), "quantity": 1},
            ],
            "shipping_name": "خریدار", "shipping_phone": "09120000000",
            "shipping_address": "نشانی آزمایشی",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_expired_or_disabled_discount_is_rejected_without_order(self):
        self.code.is_active = False
        self.code.save(update_fields=["is_active", "updated_at"])
        response = self._create_order()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_cancelling_order_releases_discount_reservation(self):
        from .models import DiscountRedemption
        response = self._create_order()
        self.assertEqual(response.status_code, 201)
        order_id = response.data["public_id"]
        redemption = DiscountRedemption.objects.get(target_reference=order_id)
        self.assertEqual(redemption.status, DiscountRedemption.Status.RESERVED)
        cancelled = self.client.post(f"/api/v1/marketplace/orders/{order_id}/cancel/", {}, format="json")
        self.assertEqual(cancelled.status_code, 200)
        redemption.refresh_from_db()
        self.assertEqual(redemption.status, DiscountRedemption.Status.RELEASED)
        second = self._create_order()
        self.assertEqual(second.status_code, 201)


class ImmutableCommissionChargeTests(APITestCase):
    def setUp(self):
        self.actor = User.objects.create_user(username="commission-charge-actor", password="StrongPass123!")

    def test_rate_changes_do_not_reprice_existing_idea_or_investment_charges(self):
        from .models import CommissionCharge
        from .services import record_commission_charge

        start = timezone.now() - timedelta(days=2)
        idea_rule = CommissionRule.objects.create(
            scope=CommissionRule.Scope.IDEAS, category="startup", rate_percent="5.00",
            effective_at=start, created_by=self.actor,
        )
        first = record_commission_charge(
            scope=CommissionRule.Scope.IDEAS, category="startup",
            target_type="idea_funding", target_reference="idea-fund-001",
            base_amount=2_000_000, currency="IRR", assessed_at=start + timedelta(days=1),
        )
        self.assertEqual(first.rate_percent, "5.00")
        self.assertEqual(first.commission_amount, 100_000)
        self.assertEqual(first.rule_id, idea_rule.id)

        new_effective = start + timedelta(days=1, hours=1)
        investment_rule = CommissionRule.objects.create(
            scope=CommissionRule.Scope.INVESTMENTS, category="default",
            rate_percent="10.00", effective_at=new_effective, created_by=self.actor,
        )
        idea_rule_v2 = CommissionRule.objects.create(
            scope=CommissionRule.Scope.IDEAS, category="startup", rate_percent="8.00",
            effective_at=new_effective, created_by=self.actor,
        )
        second = record_commission_charge(
            scope=CommissionRule.Scope.IDEAS, category="startup",
            target_type="idea_funding", target_reference="idea-fund-002",
            base_amount=2_000_000, currency="IRR", assessed_at=new_effective + timedelta(seconds=1),
        )
        investment = record_commission_charge(
            scope=CommissionRule.Scope.INVESTMENTS, category="default",
            target_type="investment", target_reference="investment-001",
            base_amount=2_000_000, currency="IRR", assessed_at=new_effective + timedelta(seconds=1),
        )
        self.assertEqual(second.rate_percent, "8.00")
        self.assertEqual(second.commission_amount, 160_000)
        self.assertEqual(second.rule_id, idea_rule_v2.id)
        self.assertEqual(investment.rate_percent, "10.00")
        self.assertEqual(investment.rule_id, investment_rule.id)

        replay = record_commission_charge(
            scope=CommissionRule.Scope.IDEAS, category="startup",
            target_type="idea_funding", target_reference="idea-fund-001",
            base_amount=2_000_000, currency="IRR", assessed_at=timezone.now(),
        )
        self.assertEqual(replay.id, first.id)
        self.assertEqual(replay.rate_percent, "5.00")
        self.assertEqual(CommissionCharge.objects.count(), 3)

        with self.assertRaises(ValidationError):
            record_commission_charge(
                scope=CommissionRule.Scope.IDEAS, category="startup",
                target_type="idea_funding", target_reference="idea-fund-001",
                base_amount=2_000_001, currency="IRR", assessed_at=timezone.now(),
            )
        self.assertEqual(CommissionCharge.objects.count(), 3)

    def test_existing_commission_charge_cannot_be_repriced_or_deleted(self):
        from .services import record_commission_charge
        charge = record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="test_event", target_reference="immutable-001",
            base_amount=500_000, currency="IRR", assessed_at=timezone.now(),
        )
        with self.assertRaises(ValueError):
            charge.delete()
        with self.assertRaises(ValueError):
            charge.save()


class CommissionAllocationRecoveryTests(APITestCase):
    def setUp(self):
        self.manager_one_user = User.objects.create_user(username="allocation-manager-one", password="StrongPass123!")
        self.manager_two_user = User.objects.create_user(username="allocation-manager-two", password="StrongPass123!")
        self.manager_one = PlatformManagerAccount.objects.create(
            user=self.manager_one_user, slot=PlatformManagerAccount.Slot.FIRST,
            equity_percent=Decimal("60.00"),
        )
        self.manager_two = PlatformManagerAccount.objects.create(
            user=self.manager_two_user, slot=PlatformManagerAccount.Slot.SECOND,
            equity_percent=Decimal("30.00"),
        )

    def test_commission_is_recorded_when_ownership_is_incomplete_then_allocated_after_repair(self):
        from apps.commercial.services import record_commission_charge, retry_pending_commission_allocations
        charge = record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="allocation-recovery", target_reference="ownership-incomplete-001",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        self.assertEqual(charge.allocation_status, CommissionCharge.AllocationStatus.BLOCKED)
        self.assertEqual(charge.commission_amount, 10000)
        self.assertFalse(ManagerCommissionAllocation.objects.filter(commission_charge=charge).exists())

        self.manager_two.equity_percent = Decimal("40.00")
        self.manager_two.save(update_fields=["equity_percent", "updated_at"])
        result = retry_pending_commission_allocations()
        charge.refresh_from_db()

        self.assertEqual(result, {"checked": 1, "allocated": 1, "blocked": 0})
        self.assertEqual(charge.allocation_status, CommissionCharge.AllocationStatus.ALLOCATED)
        self.assertEqual(
            sum(ManagerCommissionAllocation.objects.filter(
                commission_charge=charge
            ).values_list("amount", flat=True)),
            Decimal("10000.00"),
        )

    def test_manager_can_trigger_safe_allocation_reconciliation(self):
        from apps.commercial.services import record_commission_charge
        charge = record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="allocation-api", target_reference="ownership-api-001",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        self.assertEqual(charge.allocation_status, CommissionCharge.AllocationStatus.BLOCKED)
        self.manager_two.equity_percent = Decimal("40.00")
        self.manager_two.save(update_fields=["equity_percent", "updated_at"])
        self.client.force_authenticate(self.manager_one_user)
        response = self.client.post(
            "/api/v1/commercial/commission-ledger/reconcile/", {"limit": 10}, format="json"
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data, {"checked": 1, "allocated": 1, "blocked": 0})
        charge.refresh_from_db()
        self.assertEqual(charge.allocation_status, CommissionCharge.AllocationStatus.ALLOCATED)

    def test_regular_user_cannot_trigger_allocation_reconciliation(self):
        member = User.objects.create_user(username="allocation-outsider", password="StrongPass123!")
        self.client.force_authenticate(member)
        response = self.client.post(
            "/api/v1/commercial/commission-ledger/reconcile/", {}, format="json"
        )
        self.assertEqual(response.status_code, 403)

    def test_replaying_blocked_charge_retries_allocation_without_duplicate_charge(self):
        from apps.commercial.services import record_commission_charge
        kwargs = dict(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="allocation-replay", target_reference="ownership-replay-001",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        first = record_commission_charge(**kwargs)
        self.manager_two.equity_percent = Decimal("40.00")
        self.manager_two.save(update_fields=["equity_percent", "updated_at"])
        second = record_commission_charge(**kwargs)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(CommissionCharge.objects.filter(
            target_type="allocation-replay", target_reference="ownership-replay-001"
        ).count(), 1)
        self.assertEqual(second.allocation_status, CommissionCharge.AllocationStatus.ALLOCATED)
        self.assertEqual(ManagerCommissionAllocation.objects.filter(
            commission_charge=second
        ).count(), 2)


class CommissionLedgerApiTests(APITestCase):
    def setUp(self):
        self.manager = User.objects.create_user(username="ledger-manager", password="StrongPass123!")
        self.member = User.objects.create_user(username="ledger-member", password="StrongPass123!")
        PlatformManagerAccount.objects.create(user=self.manager, slot=PlatformManagerAccount.Slot.FIRST)
        self.rule = CommissionRule.objects.create(
            scope="marketplace", category="books", rate_percent="7.00",
            effective_at=timezone.now(), created_by=self.manager,
        )
        from apps.commercial.services import record_commission_charge
        self.charge = record_commission_charge(
            scope="marketplace", category="books", target_type="marketplace_order_item",
            target_reference="test-item-1", base_amount=100000, currency="IRR",
            rule_snapshot=self.rule, rate_snapshot="7.00", amount_snapshot=7000,
        )

    def test_only_platform_managers_can_read_commission_ledger(self):
        url = "/api/v1/commercial/commission-ledger/?scope=marketplace&category=books"
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_authenticate(self.manager)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["commission_amount"], 7000)
        self.assertEqual(response.data["results"][0]["category"], "books")

    def test_commission_snapshot_rejects_mismatched_amount(self):
        from apps.commercial.services import record_commission_charge
        with self.assertRaises(Exception):
            record_commission_charge(
                scope="marketplace", category="books", target_type="marketplace_order_item",
                target_reference="test-item-2", base_amount=100000, currency="IRR",
                rule_snapshot=self.rule, rate_snapshot="7.00", amount_snapshot=6999,
            )
        self.assertFalse(CommissionCharge.objects.filter(target_reference="test-item-2").exists())


class ManagerCommissionPayoutTests(APITestCase):
    def setUp(self):
        self.manager_one = User.objects.create_user(username="commission-owner-one", password="StrongPass123!")
        self.manager_two = User.objects.create_user(username="commission-owner-two", password="StrongPass123!")
        self.member = User.objects.create_user(username="commission-payout-member", password="StrongPass123!")
        self.first = PlatformManagerAccount.objects.create(
            user=self.manager_one, slot=PlatformManagerAccount.Slot.FIRST, equity_percent=Decimal("60.00")
        )
        self.second = PlatformManagerAccount.objects.create(
            user=self.manager_two, slot=PlatformManagerAccount.Slot.SECOND, equity_percent=Decimal("40.00")
        )

    def _record_commission(self):
        from apps.commercial.services import record_commission_charge
        return record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="payout-test", target_reference="commission-income-001",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )

    def test_commission_is_allocated_using_equity_snapshot(self):
        self._record_commission()
        first = ManagerCommissionAllocation.objects.get(manager=self.first)
        second = ManagerCommissionAllocation.objects.get(manager=self.second)
        self.assertEqual(first.amount, Decimal("6000.00"))
        self.assertEqual(second.amount, Decimal("4000.00"))
        self.assertEqual(first.share_percent, Decimal("60.00"))
        self.assertEqual(second.share_percent, Decimal("40.00"))

    def test_manager_can_request_any_amount_within_available_balance_and_reserve_it(self):
        self._record_commission()
        self.client.force_authenticate(self.manager_one)
        url = "/api/v1/commercial/manager-commission-payouts/"
        created = self.client.post(url, {
            "amount": "5000.00", "currency": "IRR",
            "beneficiary_name": "مدیر اول", "destination_iban": "IR120000000000000000000000",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["status"], "pending")
        self.assertNotIn("destination_iban", created.data)
        self.assertEqual(created.data["destination_iban_last4"], "0000")
        stored = ManagerCommissionPayoutRequest.objects.get(public_id=created.data["public_id"])
        self.assertNotEqual(stored.destination_iban, "IR120000000000000000000000")
        self.assertTrue(stored.destination_iban.startswith("gAAAA"))
        self.assertEqual(stored.get_decrypted_iban(), "IR120000000000000000000000")
        balance = self.client.get("/api/v1/commercial/manager-commission-balance/")
        self.assertEqual(balance.status_code, 200)
        self.assertEqual(balance.data["balances"][0]["available"], "1000.00")
        self.assertEqual(balance.data["balances"][0]["reserved"], "5000.00")

    def test_manager_cannot_withdraw_more_than_their_share(self):
        self._record_commission()
        self.client.force_authenticate(self.manager_one)
        response = self.client.post("/api/v1/commercial/manager-commission-payouts/", {
            "amount": "6000.01", "currency": "IRR",
            "beneficiary_name": "مدیر اول", "destination_iban": "IR120000000000000000000000",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_cancelling_pending_payout_releases_reserved_balance(self):
        self._record_commission()
        self.client.force_authenticate(self.manager_one)
        created = self.client.post("/api/v1/commercial/manager-commission-payouts/", {
            "amount": "2000", "currency": "IRR",
            "beneficiary_name": "مدیر اول", "destination_iban": "IR120000000000000000000000",
        }, format="json")
        cancelled = self.client.post(
            f"/api/v1/commercial/manager-commission-payouts/{created.data['public_id']}/cancel/", {},
            format="json",
        )
        self.assertEqual(cancelled.status_code, 200)
        self.assertEqual(cancelled.data["status"], "cancelled")
        balance = self.client.get("/api/v1/commercial/manager-commission-balance/")
        self.assertEqual(balance.data["balances"][0]["available"], "6000.00")

    def test_regular_user_cannot_access_manager_commission_payouts(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get("/api/v1/commercial/manager-commission-balance/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/commercial/manager-commission-payouts/", {}).status_code, 403)

    def test_unverified_bank_callback_cannot_mark_payout_as_paid(self):
        from rest_framework.exceptions import ValidationError
        from apps.commercial.services import finalize_manager_commission_payout
        payout = ManagerCommissionPayoutRequest.objects.create(
            manager=self.first, amount=Decimal("1000.00"), currency="IRR",
            beneficiary_name="مدیر اول", destination_iban="IR120000000000000000000000",
        )
        with self.assertRaises(ValidationError):
            finalize_manager_commission_payout(
                payout, succeeded=True, provider_reference="BANK-OK-001", verified=False,
            )
        payout.refresh_from_db()
        self.assertEqual(payout.status, ManagerCommissionPayoutRequest.Status.PENDING)
        self.assertEqual(payout.provider_reference, "")

    def test_verified_bank_callback_is_idempotent_for_same_paid_reference(self):
        from apps.commercial.services import finalize_manager_commission_payout
        payout = ManagerCommissionPayoutRequest.objects.create(
            manager=self.first, amount=Decimal("1000.00"), currency="IRR",
            beneficiary_name="مدیر اول", destination_iban="IR120000000000000000000000",
        )
        paid = finalize_manager_commission_payout(
            payout, succeeded=True, provider_reference="BANK-OK-002", verified=True,
        )
        self.assertEqual(paid.status, ManagerCommissionPayoutRequest.Status.PAID)
        replay = finalize_manager_commission_payout(
            payout, succeeded=True, provider_reference="BANK-OK-002", verified=True,
        )
        self.assertEqual(replay.status, ManagerCommissionPayoutRequest.Status.PAID)
        self.assertEqual(ManagerCommissionPayoutRequest.objects.filter(pk=payout.pk).count(), 1)

    def test_paid_payout_cannot_be_replayed_with_a_different_bank_reference(self):
        from rest_framework.exceptions import ValidationError
        from apps.commercial.services import finalize_manager_commission_payout
        payout = ManagerCommissionPayoutRequest.objects.create(
            manager=self.first, amount=Decimal("1000.00"), currency="IRR",
            beneficiary_name="مدیر اول", destination_iban="IR120000000000000000000000",
        )
        finalize_manager_commission_payout(
            payout, succeeded=True, provider_reference="BANK-OK-003", verified=True,
        )
        with self.assertRaises(ValidationError):
            finalize_manager_commission_payout(
                payout, succeeded=True, provider_reference="BANK-OTHER-999", verified=True,
            )
        payout.refresh_from_db()
        self.assertEqual(payout.provider_reference, "BANK-OK-003")

    def test_same_bank_reference_cannot_pay_two_different_payouts(self):
        from rest_framework.exceptions import ValidationError
        from apps.commercial.services import finalize_manager_commission_payout
        first = ManagerCommissionPayoutRequest.objects.create(
            manager=self.first, amount=Decimal("1000.00"), currency="IRR",
            beneficiary_name="مدیر اول", destination_iban="IR120000000000000000000000",
        )
        second = ManagerCommissionPayoutRequest.objects.create(
            manager=self.second, amount=Decimal("1000.00"), currency="IRR",
            beneficiary_name="مدیر دوم", destination_iban="IR120000000000000000000001",
        )
        finalize_manager_commission_payout(
            first, succeeded=True, provider_reference="BANK-REUSED-001", verified=True,
        )
        with self.assertRaises(ValidationError):
            finalize_manager_commission_payout(
                second, succeeded=True, provider_reference="BANK-REUSED-001", verified=True,
            )
        second.refresh_from_db()
        self.assertEqual(second.status, ManagerCommissionPayoutRequest.Status.PENDING)
        self.assertEqual(second.provider_reference, "")


class EmployeeSalaryDeductionTests(APITestCase):
    def setUp(self):
        self.manager_one = User.objects.create_user(username="salary-manager-one", password="StrongPass123!")
        self.manager_two = User.objects.create_user(username="salary-manager-two", password="StrongPass123!")
        self.first = PlatformManagerAccount.objects.create(
            user=self.manager_one, slot=PlatformManagerAccount.Slot.FIRST, equity_percent=Decimal("60.00")
        )
        self.second = PlatformManagerAccount.objects.create(
            user=self.manager_two, slot=PlatformManagerAccount.Slot.SECOND, equity_percent=Decimal("40.00")
        )

    def test_salary_expense_cannot_exceed_remaining_commission_cash(self):
        from rest_framework.exceptions import ValidationError
        from apps.commercial.services import record_commission_charge, allocate_salary_expense_to_owners
        record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="salary-budget", target_reference="salary-budget-overflow",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        expense = EmployeeSalaryExpense.objects.create(
            employee_name="کارمند", amount=Decimal("10001.00"), currency="IRR",
            salary_period_start=timezone.now().date().replace(day=1),
            salary_period_end=timezone.now().date(),
            proposed_by=self.first,
        )
        with self.assertRaises(ValidationError):
            allocate_salary_expense_to_owners(expense)
        self.assertFalse(EmployeeSalaryExpenseAllocation.objects.filter(expense=expense).exists())

    def test_salary_budget_excludes_manager_payouts_already_reserved(self):
        from rest_framework.exceptions import ValidationError
        from apps.commercial.services import record_commission_charge, allocate_salary_expense_to_owners
        record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="salary-budget", target_reference="salary-budget-payout-reserved",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        ManagerCommissionPayoutRequest.objects.create(
            manager=self.first, amount=Decimal("6000.00"), currency="IRR",
            beneficiary_name="مدیر اول", destination_iban="IR120000000000000000000000",
            status=ManagerCommissionPayoutRequest.Status.PENDING,
        )
        expense = EmployeeSalaryExpense.objects.create(
            employee_name="کارمند", amount=Decimal("5000.00"), currency="IRR",
            salary_period_start=timezone.now().date().replace(day=1),
            salary_period_end=timezone.now().date(),
            proposed_by=self.first,
        )
        with self.assertRaises(ValidationError):
            allocate_salary_expense_to_owners(expense)
        self.assertFalse(EmployeeSalaryExpenseAllocation.objects.filter(expense=expense).exists())

    def test_approved_employee_salary_is_deducted_before_manager_shares(self):
        from apps.commercial.services import record_commission_charge
        record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="salary-test", target_reference="salary-deduction-001",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        expense = EmployeeSalaryExpense.objects.create(
            employee_name="کارمند آزمایشی", amount=Decimal("2000.00"), currency="IRR",
            salary_period_start=timezone.now().date().replace(day=1),
            salary_period_end=timezone.now().date(),
            proposed_by=self.first, status=EmployeeSalaryExpense.Status.PENDING,
        )
        from apps.commercial.services import allocate_salary_expense_to_owners
        allocate_salary_expense_to_owners(expense)
        expense.status = EmployeeSalaryExpense.Status.APPROVED
        expense.reviewed_by = self.second
        expense.save(update_fields=["status", "reviewed_by"])
        # Later ownership changes must not rewrite this already-approved payroll snapshot.
        self.first.equity_percent = Decimal("10.00")
        self.first.save(update_fields=["equity_percent", "updated_at"])
        self.client.force_authenticate(self.manager_one)
        response = self.client.get("/api/v1/commercial/manager-commission-balance/")
        self.assertEqual(response.status_code, 200)
        row = response.data["balances"][0]
        self.assertEqual(row["total_accrued"], "4800.00")
        self.assertEqual(row["available"], "4800.00")
        self.assertEqual(expense.status, EmployeeSalaryExpense.Status.APPROVED)

    def test_salary_expense_requires_other_manager_approval(self):
        self.client.force_authenticate(self.manager_one)
        created = self.client.post("/api/v1/commercial/employee-salary-expenses/", {
            "employee_name": "کارمند", "amount": "2000", "currency": "IRR",
            "salary_period_start": "2026-12-01", "salary_period_end": "2026-12-30",
            "note": "حقوق ماهانه",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["status"], "pending")
        review = self.client.post(
            f"/api/v1/commercial/employee-salary-expenses/{created.data['public_id']}/review/",
            {"action": "approve"}, format="json",
        )
        self.assertEqual(review.status_code, 400)
        self.client.force_authenticate(self.manager_two)
        review = self.client.post(
            f"/api/v1/commercial/employee-salary-expenses/{created.data['public_id']}/review/",
            {"action": "approve", "review_note": "بررسی شد"}, format="json",
        )
        self.assertEqual(review.status_code, 200, review.data)
        self.assertEqual(review.data["status"], "approved")


class ManagerEquityTransferToManagerTests(APITestCase):
    def setUp(self):
        self.one_user = User.objects.create_user(username="equity-transfer-one", password="StrongPass123!")
        self.two_user = User.objects.create_user(username="equity-transfer-two", password="StrongPass123!")
        self.one = PlatformManagerAccount.objects.create(
            user=self.one_user, slot=PlatformManagerAccount.Slot.FIRST, equity_percent=Decimal("60.00")
        )
        self.two = PlatformManagerAccount.objects.create(
            user=self.two_user, slot=PlatformManagerAccount.Slot.SECOND, equity_percent=Decimal("40.00")
        )

    def test_manager_can_transfer_partial_or_full_share_to_other_manager_after_approval(self):
        self.client.force_authenticate(self.one_user)
        created = self.client.post("/api/v1/commercial/manager-equity-transfers/", {
            "recipient_manager": self.two.pk, "recipient_name": "مدیر دوم",
            "equity_percent": "60.00", "transfer_kind": "assignment", "reason": "واگذاری سهم",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        self.assertEqual(created.data["status"], "pending")
        self.assertEqual(self.one.equity_percent, Decimal("60.00"))
        self.client.force_authenticate(self.two_user)
        reviewed = self.client.post(
            f"/api/v1/commercial/manager-equity-transfers/{created.data['public_id']}/review/",
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(reviewed.status_code, 200, reviewed.data)
        self.one.refresh_from_db()
        self.two.refresh_from_db()
        self.assertEqual(self.one.equity_percent, Decimal("0.00"))
        self.assertEqual(self.two.equity_percent, Decimal("100.00"))
        entry = EquityLedgerEntry.objects.get(transfer_request__public_id=created.data["public_id"])
        self.assertEqual(entry.manager_id, self.two.pk)
        self.assertEqual(entry.source_manager_id, self.one.pk)

    def test_manager_cannot_transfer_to_self_or_exceed_owned_share(self):
        self.client.force_authenticate(self.one_user)
        self_transfer = self.client.post("/api/v1/commercial/manager-equity-transfers/", {
            "recipient_manager": self.one.pk, "equity_percent": "10",
        }, format="json")
        self.assertEqual(self_transfer.status_code, 400)
        too_much = self.client.post("/api/v1/commercial/manager-equity-transfers/", {
            "recipient_identifier": "holder-001", "recipient_name": "سهام‌دار",
            "equity_percent": "60.01",
        }, format="json")
        self.assertEqual(too_much.status_code, 400)


class FullOwnershipCommissionAllocationTests(APITestCase):
    def setUp(self):
        self.manager_user = User.objects.create_user(username="ownership-manager", password="StrongPass123!")
        self.other_user = User.objects.create_user(username="ownership-manager-two", password="StrongPass123!")
        self.manager = PlatformManagerAccount.objects.create(
            user=self.manager_user, slot=PlatformManagerAccount.Slot.FIRST, equity_percent=Decimal("60.00")
        )
        self.other = PlatformManagerAccount.objects.create(
            user=self.other_user, slot=PlatformManagerAccount.Slot.SECOND, equity_percent=Decimal("20.00")
        )
        self.holder = EquityHolder.objects.create(
            name="سهام‌دار بیرونی", identifier="outside-holder-001", equity_percent=Decimal("20.00")
        )

    def test_commission_is_distributed_to_managers_and_external_holders(self):
        from apps.commercial.services import record_commission_charge
        charge = record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="ownership-test", target_reference="ownership-split-001",
            base_amount=100010, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10001,
        )
        manager_allocations = list(ManagerCommissionAllocation.objects.filter(commission_charge=charge))
        holder_allocations = list(EquityHolderCommissionAllocation.objects.filter(commission_charge=charge))
        self.assertEqual(len(manager_allocations), 2)
        self.assertEqual(len(holder_allocations), 1)
        total = sum((row.amount for row in manager_allocations), Decimal("0.00"))
        total += sum((row.amount for row in holder_allocations), Decimal("0.00"))
        self.assertEqual(total, Decimal("10001.00"))
        self.assertEqual(
            EquityHolderCommissionAllocation.objects.get(commission_charge=charge).share_percent,
            Decimal("20.00"),
        )

    def test_commission_is_preserved_when_registered_ownership_is_not_100_percent(self):
        from apps.commercial.services import record_commission_charge
        self.holder.equity_percent = Decimal("19.00")
        self.holder.save(update_fields=["equity_percent", "updated_at"])
        charge = record_commission_charge(
            scope=CommissionRule.Scope.GENERAL, category="default",
            target_type="ownership-test", target_reference="ownership-split-invalid",
            base_amount=100000, currency="IRR", rate_snapshot="10.00",
            amount_snapshot=10000,
        )
        self.assertEqual(charge.commission_amount, 10000)
        self.assertEqual(charge.allocation_status, CommissionCharge.AllocationStatus.BLOCKED)
        self.assertTrue(charge.allocation_error)
        self.assertFalse(ManagerCommissionAllocation.objects.filter(commission_charge=charge).exists())
        self.assertFalse(EquityHolderCommissionAllocation.objects.filter(commission_charge=charge).exists())


class AdminPanelHardeningTests(APITestCase):
    def test_staff_without_superuser_privileges_cannot_enter_admin(self):
        staff = User.objects.create_user(
            username="limited-admin-staff", password="StrongPass123!", is_staff=True, is_superuser=False
        )
        self.client.force_login(staff)
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)

    def test_active_superuser_can_enter_admin(self):
        superuser = User.objects.create_superuser(
            username="platform-root-test", email="root@example.test", password="StrongPass123!"
        )
        self.client.force_login(superuser)
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 200)

    def test_inactive_superuser_cannot_enter_admin(self):
        superuser = User.objects.create_superuser(
            username="inactive-root-test", email="inactive-root@example.test", password="StrongPass123!"
        )
        superuser.is_active = False
        superuser.save(update_fields=["is_active"])
        self.client.force_login(superuser)
        response = self.client.get("/admin/")
        self.assertEqual(response.status_code, 302)
