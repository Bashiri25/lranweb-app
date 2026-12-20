from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Order, PaymentTransaction, SellerProfile, Product, OrderItem
User = get_user_model()

class PaymentIntentTests(APITestCase):
 def setUp(self):
  self.buyer=User.objects.create_user(username="payment-buyer",password="Strong-Password-928!")
  self.client.force_authenticate(self.buyer)
  self.order=Order.objects.create(buyer=self.buyer,total_amount=25000,currency="IRR",shipping_name="خریدار",shipping_phone="09120000000",shipping_address="نشانی آزمایشی")
 def test_creates_internal_payment_intent_without_marking_order_paid(self):
  response=self.client.post("/api/v1/marketplace/orders/"+str(self.order.public_id)+"/payment-intent/",{"idempotency_key":"payment-attempt-001"},format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["payment"]["status"],"created")
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PENDING)
  self.assertEqual(PaymentTransaction.objects.count(),1)
 def test_idempotent_retry_returns_same_payment(self):
  url="/api/v1/marketplace/orders/"+str(self.order.public_id)+"/payment-intent/"
  first=self.client.post(url,{"idempotency_key":"payment-attempt-002"},format="json")
  second=self.client.post(url,{"idempotency_key":"payment-attempt-002"},format="json")
  self.assertEqual(first.status_code,201)
  self.assertEqual(second.status_code,200)
  self.assertEqual(first.data["payment"]["public_id"],second.data["payment"]["public_id"])
 def test_other_buyer_cannot_create_payment_intent(self):
  other=User.objects.create_user(username="other-payment-buyer",password="Strong-Password-928!")
  self.client.force_authenticate(other)
  response=self.client.post("/api/v1/marketplace/orders/"+str(self.order.public_id)+"/payment-intent/",{"idempotency_key":"payment-attempt-003"},format="json")
  self.assertEqual(response.status_code,400)


class SellerOrderPrivacyTests(APITestCase):
 def test_seller_only_receives_own_order_items(self):
  buyer=User.objects.create_user(username="privacy-buyer",password="Strong-Password-928!")
  seller_user=User.objects.create_user(username="privacy-seller",password="Strong-Password-928!")
  other_seller_user=User.objects.create_user(username="privacy-other-seller",password="Strong-Password-928!")
  seller=SellerProfile.objects.create(user=seller_user,store_name="فروشگاه اول",is_active=True)
  other_seller=SellerProfile.objects.create(user=other_seller_user,store_name="فروشگاه دوم",is_active=True)
  own_product=Product.objects.create(seller=seller,title="محصول اول",description="شرح",category="عمومی",price_amount=1000,stock_quantity=1,status=Product.Status.ACTIVE)
  other_product=Product.objects.create(seller=other_seller,title="محصول محرمانه",description="شرح",category="عمومی",price_amount=2000,stock_quantity=1,status=Product.Status.ACTIVE)
  order=Order.objects.create(buyer=buyer,total_amount=3000,shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="آدرس")
  OrderItem.objects.create(order=order,product=own_product,seller=seller,product_title=own_product.title,unit_price=1000,quantity=1,line_total=1000)
  OrderItem.objects.create(order=order,product=other_product,seller=other_seller,product_title=other_product.title,unit_price=2000,quantity=1,line_total=2000)
  self.client.force_authenticate(seller_user)
  response=self.client.get("/api/v1/marketplace/orders/seller/")
  self.assertEqual(response.status_code,200)
  rows=response.data["results"]
  self.assertEqual(len(rows),1)
  self.assertEqual(len(rows[0]["items"]),1)
  self.assertEqual(rows[0]["items"][0]["product_title"],"محصول اول")
  self.assertNotContains(response,"محصول محرمانه")


class OrderCancellationTests(APITestCase):
 def setUp(self):
  self.buyer=User.objects.create_user(username="cancel-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="cancel-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه لغو",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="کالای لغو",description="شرح",category="عمومی",price_amount=5000,stock_quantity=3,status=Product.Status.ACTIVE)
  self.order=Order.objects.create(buyer=self.buyer,total_amount=10000,shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="آدرس")
  OrderItem.objects.create(order=self.order,product=self.product,seller=self.seller,product_title=self.product.title,unit_price=5000,quantity=2,line_total=10000)
  self.product.stock_quantity=1
  self.product.save(update_fields=["stock_quantity"])
  self.client.force_authenticate(self.buyer)
  self.url="/api/v1/marketplace/orders/"+str(self.order.public_id)+"/cancel/"

 def test_cancel_restores_stock_and_cannot_restore_twice(self):
  first=self.client.post(self.url,{},format="json")
  self.assertEqual(first.status_code,200)
  self.product.refresh_from_db()
  self.order.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,3)
  self.assertEqual(self.order.status,Order.Status.CANCELLED)
  second=self.client.post(self.url,{},format="json")
  self.assertEqual(second.status_code,400)
  self.product.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,3)

 def test_another_user_cannot_cancel_order(self):
  other=User.objects.create_user(username="not-order-owner",password="Strong-Password-928!")
  self.client.force_authenticate(other)
  response=self.client.post(self.url,{},format="json")
  self.assertEqual(response.status_code,400)
  self.product.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,1)

class PaymentLedgerAdminSafetyTests(APITestCase):
 def test_payment_records_are_read_only_in_admin(self):
  from django.contrib import admin
  from .admin import PaymentTransactionAdmin
  model_admin=admin.site._registry[PaymentTransaction]
  self.assertIsInstance(model_admin,PaymentTransactionAdmin)
  self.assertFalse(model_admin.has_add_permission(None))
  self.assertFalse(model_admin.has_delete_permission(None))
  self.assertEqual(set(model_admin.readonly_fields),{
   "public_id","order","buyer","amount","currency","provider","status",
   "idempotency_key","provider_reference","failure_reason","created_at","updated_at"
  })


class SellerSettlementWorkflowTests(APITestCase):
 def setUp(self):
  from apps.commercial.models import PlatformManagerAccount, CommissionRule
  from .models import PlatformRevenueEntry, SellerSettlement
  self.buyer=User.objects.create_user(username="settlement-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="settlement-seller",password="Strong-Password-928!")
  self.manager=User.objects.create_user(username="settlement-manager",password="Strong-Password-928!")
  PlatformManagerAccount.objects.create(user=self.manager,slot=PlatformManagerAccount.Slot.FIRST)
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه تسویه",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="کالای تسویه",description="شرح",category="عمومی",price_amount=10000,stock_quantity=5,status=Product.Status.ACTIVE)
  self.order=Order.objects.create(
   buyer=self.buyer,total_amount=9000,subtotal_amount=10000,discount_amount=1000,
   commission_amount=900,commission_rate="10.00",currency="IRR",
   shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="آدرس",
  )
  self.item=OrderItem.objects.create(
   order=self.order,product=self.product,seller=self.seller,product_title=self.product.title,
   unit_price=10000,quantity=1,line_total=10000,discount_amount=1000,
   commission_rate="10.00",commission_amount=900,
  )
  self.payment=PaymentTransaction.objects.create(
   order=self.order,buyer=self.buyer,amount=9000,currency="IRR",
   provider="test-provider",idempotency_key="settlement-payment-001",
  )
  self.SellerSettlement=SellerSettlement
  self.PlatformRevenueEntry=PlatformRevenueEntry

 def test_payment_must_be_verified_before_settlement_is_created(self):
  from .settlement_services import confirm_payment_success
  from rest_framework.exceptions import ValidationError
  with self.assertRaises(ValidationError):
   confirm_payment_success(self.payment,"gateway-ref-001",verified=False)
  self.assertEqual(self.SellerSettlement.objects.count(),0)
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PENDING)

 def test_payment_settlement_survives_invalid_owner_split_and_can_be_reconciled(self):
  from apps.commercial.models import PlatformManagerAccount, CommissionCharge, ManagerCommissionAllocation
  from apps.commercial.services import retry_pending_commission_allocations
  from .settlement_services import confirm_payment_success
  first_manager=PlatformManagerAccount.objects.get(user=self.manager)
  first_manager.equity_percent="60.00"
  first_manager.save(update_fields=["equity_percent","updated_at"])
  second_user=User.objects.create_user(username="settlement-manager-two",password="Strong-Password-928!")
  second_manager=PlatformManagerAccount.objects.create(
   user=second_user,slot=PlatformManagerAccount.Slot.SECOND,equity_percent="30.00"
  )
  confirm_payment_success(self.payment,"gateway-owner-gap-001",verified=True)
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PAID)
  self.assertEqual(self.SellerSettlement.objects.filter(order=self.order).count(),1)
  charge=CommissionCharge.objects.get(
   scope="marketplace",target_type="marketplace_order_item",target_reference=str(self.item.pk)
  )
  self.assertEqual(charge.allocation_status,CommissionCharge.AllocationStatus.BLOCKED)
  self.assertFalse(ManagerCommissionAllocation.objects.filter(commission_charge=charge).exists())

  second_manager.equity_percent="40.00"
  second_manager.save(update_fields=["equity_percent","updated_at"])
  result=retry_pending_commission_allocations()
  charge.refresh_from_db()
  self.assertEqual(result["allocated"],1)
  self.assertEqual(charge.allocation_status,CommissionCharge.AllocationStatus.ALLOCATED)
  self.assertEqual(
   sum(ManagerCommissionAllocation.objects.filter(
    commission_charge=charge
   ).values_list("amount",flat=True)),
   Decimal("900.00"),
  )

 def test_verified_payment_creates_reconciled_ledgers_idempotently(self):
  from .settlement_services import confirm_payment_success
  confirm_payment_success(self.payment,"gateway-ref-002",verified=True)
  confirm_payment_success(self.payment,"gateway-ref-002",verified=True)
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PAID)
  self.assertEqual(self.SellerSettlement.objects.count(),1)
  settlement=self.SellerSettlement.objects.get(order=self.order,seller=self.seller)
  self.assertEqual(settlement.gross_amount,10000)
  self.assertEqual(settlement.discount_amount,1000)
  self.assertEqual(settlement.commission_amount,900)
  self.assertEqual(settlement.net_amount,8100)
  self.assertEqual(settlement.status,self.SellerSettlement.Status.ON_HOLD)
  self.assertEqual(self.PlatformRevenueEntry.objects.get(order=self.order).commission_amount,900)

 def test_provider_reference_cannot_be_replayed_for_another_payment(self):
  from .settlement_services import confirm_payment_success
  from rest_framework.exceptions import ValidationError
  confirm_payment_success(self.payment,"gateway-unique-001",verified=True)
  other_order=Order.objects.create(
   buyer=self.buyer,total_amount=1000,subtotal_amount=1000,currency="IRR",
   shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="آدرس",
  )
  other_payment=PaymentTransaction.objects.create(
   order=other_order,buyer=self.buyer,amount=1000,currency="IRR",
   provider="test-provider",idempotency_key="settlement-payment-duplicate-ref",
  )
  with self.assertRaises(ValidationError):
   confirm_payment_success(other_payment,"gateway-unique-001",verified=True)
  other_payment.refresh_from_db()
  self.assertEqual(other_payment.status,PaymentTransaction.Status.CREATED)

 def test_multi_seller_order_creates_independent_reconciled_balances(self):
  from .settlement_services import confirm_payment_success
  second_user=User.objects.create_user(username="settlement-seller-two",password="Strong-Password-928!")
  second_seller=SellerProfile.objects.create(user=second_user,store_name="فروشگاه دوم",is_active=True)
  second_product=Product.objects.create(seller=second_seller,title="کالای دوم",description="شرح",category="عمومی",price_amount=5000,stock_quantity=2,status=Product.Status.ACTIVE)
  OrderItem.objects.create(
   order=self.order,product=second_product,seller=second_seller,product_title=second_product.title,
   unit_price=5000,quantity=1,line_total=5000,discount_amount=500,commission_rate="10.00",commission_amount=450,
  )
  self.order.subtotal_amount=15000
  self.order.discount_amount=1500
  self.order.total_amount=13500
  self.order.commission_amount=1350
  self.order.save(update_fields=["subtotal_amount","discount_amount","total_amount","commission_amount"])
  self.payment.amount=13500
  self.payment.save(update_fields=["amount"])
  confirm_payment_success(self.payment,"gateway-multi-001",verified=True)
  first_balance=self.SellerSettlement.objects.get(order=self.order,seller=self.seller)
  second_balance=self.SellerSettlement.objects.get(order=self.order,seller=second_seller)
  self.assertEqual(first_balance.net_amount,8100)
  self.assertEqual(second_balance.net_amount,4050)
  self.assertEqual(self.PlatformRevenueEntry.objects.get(order=self.order).commission_amount,1350)
  self.assertEqual(self.SellerSettlement.objects.filter(order=self.order).count(),2)

 def test_delivery_confirmation_releases_seller_balance_and_manager_records_payout(self):
  from .settlement_services import confirm_payment_success
  from apps.notifications.models import Notification
  from apps.commercial.models import CommercialAuditLog
  confirm_payment_success(self.payment,"gateway-ref-003",verified=True)
  settlement_before_delivery=self.SellerSettlement.objects.get(order=self.order,seller=self.seller)
  self.client.force_authenticate(self.manager)
  early_payout=self.client.post(f"/api/v1/marketplace/manager/settlements/{settlement_before_delivery.public_id}/mark-paid/",{"payout_reference":"BANK-EARLY"},format="json")
  self.assertEqual(early_payout.status_code,400)
  self.client.force_authenticate(self.seller_user)
  processing=self.client.post(f"/api/v1/marketplace/orders/{self.order.public_id}/fulfillment/",{"status":"processing"},format="json")
  self.assertEqual(processing.status_code,200)
  shipped=self.client.post(f"/api/v1/marketplace/orders/{self.order.public_id}/fulfillment/",{"status":"shipped","shipment_reference":"TRACK-001"},format="json")
  self.assertEqual(shipped.status_code,200)
  self.assertTrue(Notification.objects.filter(recipient=self.buyer,target_type="marketplace_order").exists())
  self.client.force_authenticate(self.buyer)
  delivered=self.client.post(f"/api/v1/marketplace/orders/{self.order.public_id}/confirm-delivery/",{},format="json")
  self.assertEqual(delivered.status_code,200)
  self.assertTrue(Notification.objects.filter(recipient=self.seller_user,title="تحویل سفارش تأیید شد").exists())
  settlement=self.SellerSettlement.objects.get(order=self.order,seller=self.seller)
  self.assertEqual(settlement.status,self.SellerSettlement.Status.AVAILABLE)
  balance=self.client.get("/api/v1/marketplace/seller/settlements/")
  self.assertEqual(balance.status_code,404)
  self.client.force_authenticate(self.seller_user)
  balance=self.client.get("/api/v1/marketplace/seller/settlements/")
  self.assertEqual(balance.status_code,200)
  self.assertEqual(balance.data["totals"]["IRR"]["available"],8100)
  denied=self.client.post(f"/api/v1/marketplace/manager/settlements/{settlement.public_id}/mark-paid/",{"payout_reference":"BANK-001"},format="json")
  self.assertEqual(denied.status_code,403)
  self.client.force_authenticate(self.manager)
  paid=self.client.post(f"/api/v1/marketplace/manager/settlements/{settlement.public_id}/mark-paid/",{"payout_reference":"BANK-001"},format="json")
  self.assertEqual(paid.status_code,200)
  self.assertEqual(paid.data["status"],self.SellerSettlement.Status.PAID)
  repeated=self.client.post(f"/api/v1/marketplace/manager/settlements/{settlement.public_id}/mark-paid/",{"payout_reference":"BANK-001"},format="json")
  self.assertEqual(repeated.status_code,200)
  self.assertEqual(CommercialAuditLog.objects.filter(entity_type="seller_settlement",action="seller_settlement.paid").count(),1)
  self.assertTrue(Notification.objects.filter(recipient=self.seller_user,target_type="seller_settlement").exists())
  summary=self.client.get("/api/v1/marketplace/manager/finance-summary/")
  self.assertEqual(summary.status_code,200)
  self.assertEqual(summary.data["platform_commission_revenue"][0]["commission_total"],900)


class CommissionRateVersionIsolationTests(APITestCase):
 def setUp(self):
  from datetime import timedelta
  from django.utils import timezone
  from apps.commercial.models import CommissionRule
  self.buyer=User.objects.create_user(username="commission-version-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="commission-version-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه نسخه‌بندی",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="محصول نسخه‌بندی",description="شرح",category="عمومی",price_amount=10000,stock_quantity=5,status=Product.Status.ACTIVE)
  self.first_rule=CommissionRule.objects.create(
   scope=CommissionRule.Scope.MARKETPLACE,category="عمومی",rate_percent="5.00",
   effective_at=timezone.now()-timedelta(days=1),created_by=self.buyer,
  )
  self.client.force_authenticate(self.buyer)

 def create_order(self, key):
  return self.client.post("/api/v1/marketplace/orders/",{
   "items":[{"product_id":str(self.product.public_id),"quantity":1}],
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی",
  },format="json")

 def test_new_commission_rate_never_reprices_existing_orders(self):
  from datetime import timedelta
  from django.utils import timezone
  from apps.commercial.models import CommissionRule
  first_response=self.create_order("first")
  self.assertEqual(first_response.status_code,201)
  first_order=Order.objects.get(public_id=first_response.data["public_id"])
  first_item=first_order.items.get()
  self.assertEqual(first_item.commission_rate,"5.00")
  self.assertEqual(first_item.commission_amount,500)
  self.assertEqual(first_item.commission_rule_id,self.first_rule.id)

  second_rule=CommissionRule.objects.create(
   scope=CommissionRule.Scope.MARKETPLACE,category="عمومی",rate_percent="10.00",
   effective_at=first_order.commission_pricing_at+timedelta(microseconds=1),created_by=self.buyer,
  )
  second_response=self.create_order("second")
  self.assertEqual(second_response.status_code,201)
  second_order=Order.objects.get(public_id=second_response.data["public_id"])
  second_item=second_order.items.get()
  first_item.refresh_from_db()
  first_order.refresh_from_db()
  self.assertEqual(second_item.commission_rate,"10.00")
  self.assertEqual(second_item.commission_amount,1000)
  self.assertEqual(second_item.commission_rule_id,second_rule.id)
  self.assertEqual(first_item.commission_rate,"5.00")
  self.assertEqual(first_item.commission_amount,500)
  self.assertEqual(first_item.commission_rule_id,self.first_rule.id)
  self.assertLess(first_order.commission_pricing_at,second_order.commission_pricing_at)


 def test_paid_order_commissions_are_written_to_shared_immutable_ledger(self):
  from .models import PaymentTransaction
  from .settlement_services import confirm_payment_success
  from apps.commercial.models import CommissionCharge
  response=self.create_order("ledger-paid-order")
  self.assertEqual(response.status_code,201)
  order=Order.objects.get(public_id=response.data["public_id"])
  item=order.items.get()
  payment=PaymentTransaction.objects.create(
   order=order,buyer=self.buyer,amount=order.total_amount,currency=order.currency,
   provider="test-provider",idempotency_key="ledger-paid-order-payment",
  )
  confirm_payment_success(payment,"ledger-paid-order-reference",verified=True)
  charge=CommissionCharge.objects.get(
   scope="marketplace",target_type="marketplace_order_item",target_reference=str(item.pk)
  )
  self.assertEqual(charge.base_amount,item.line_total-item.discount_amount)
  self.assertEqual(charge.rate_percent,item.commission_rate)
  self.assertEqual(charge.commission_amount,item.commission_amount)
  self.assertEqual(charge.rule_id,item.commission_rule_id)


class PaymentIntentSingleActiveAttemptTests(APITestCase):
    def setUp(self):
        from .models import PaymentTransaction
        self.PaymentTransaction = PaymentTransaction
        self.buyer = User.objects.create_user(username="payment-intent-buyer", password="StrongPass123!")
        self.order = Order.objects.create(
            buyer=self.buyer, status=Order.Status.PENDING,
            total_amount=25000, subtotal_amount=25000, currency="IRR",
            shipping_name="گیرنده", shipping_phone="09120000000",
            shipping_address="نشانی آزمایشی",
        )
        self.client.force_authenticate(self.buyer)

    def test_new_idempotency_key_reuses_existing_active_payment_attempt(self):
        first = self.client.post(
            f"/api/v1/marketplace/orders/{self.order.public_id}/payment-intent/",
            {"idempotency_key": "payment-attempt-first"}, format="json",
        )
        self.assertEqual(first.status_code, 201, first.data)
        second = self.client.post(
            f"/api/v1/marketplace/orders/{self.order.public_id}/payment-intent/",
            {"idempotency_key": "payment-attempt-second"}, format="json",
        )
        self.assertEqual(second.status_code, 200, second.data)
        self.assertTrue(second.data["reused"])
        self.assertEqual(
            first.data["payment"]["public_id"],
            second.data["payment"]["public_id"],
        )
        self.assertEqual(self.PaymentTransaction.objects.filter(order=self.order).count(), 1)

