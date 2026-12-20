from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from django.core.management import call_command
from django.db import IntegrityError, transaction
from io import StringIO
from .models import (Order, PaymentTransaction, SellerProfile, Product, ProductVariant, InventoryMovement, OrderItem,
    PaymentCapture, SellerPaymentAllocation, StoreDiscountCode, StoreDiscountRedemption,
    PlatformChangeRequest, PlatformCommissionRule, PlatformChangeDecision,
    PlatformAdminAccount, PlatformAdminGrant)
from .services import record_verified_payment, expire_discount_codes, resolve_commission_rule
from .platform_controls import (submit_platform_change, decide_platform_change,
    grant_platform_admin_permission, revoke_platform_admin_permission, has_platform_permission)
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



from django.utils import timezone
from datetime import timedelta
from .models import StoreDiscountCode, StoreDiscountRedemption
from .services import expire_overdue_orders


class StoreDiscountCodeTests(APITestCase):
 def setUp(self):
  self.seller_user=User.objects.create_user(username="discount-seller",password="Strong-Password-928!")
  self.buyer=User.objects.create_user(username="discount-buyer",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه تخفیف",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="کالای تخفیفی",description="شرح",category="عمومی",price_amount=100000,stock_quantity=5,status=Product.Status.ACTIVE)
  self.client.force_authenticate(self.seller_user)

 def test_seller_can_create_discount_for_own_products(self):
  response=self.client.post("/api/v1/marketplace/seller/discount-codes/",{
   "code":"spring-10","discount_type":"percent","value":10,
   "minimum_order_amount":0,"starts_at":(timezone.now()-timedelta(minutes=1)).isoformat(),
   "ends_at":(timezone.now()+timedelta(days=2)).isoformat(),
   "per_user_limit":1,"applies_to_all_products":False,"products":[self.product.pk],
   "is_active":True
  },format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["code"],"SPRING-10")

 def test_percentage_discount_over_100_is_rejected(self):
  response=self.client.post("/api/v1/marketplace/seller/discount-codes/",{
   "code":"TOO-MUCH","discount_type":"percent","value":101,
   "starts_at":(timezone.now()-timedelta(minutes=1)).isoformat(),
   "ends_at":(timezone.now()+timedelta(days=1)).isoformat(),
   "applies_to_all_products":True
  },format="json")
  self.assertEqual(response.status_code,400)

 def test_seller_cannot_attach_another_sellers_product(self):
  other_user=User.objects.create_user(username="discount-other",password="Strong-Password-928!")
  other_seller=SellerProfile.objects.create(user=other_user,store_name="فروشگاه دیگر",is_active=True)
  other_product=Product.objects.create(seller=other_seller,title="محصول دیگر",description="شرح",category="عمومی",price_amount=50000,stock_quantity=2,status=Product.Status.ACTIVE)
  response=self.client.post("/api/v1/marketplace/seller/discount-codes/",{
   "code":"NOTMINE","discount_type":"fixed","value":1000,
   "starts_at":(timezone.now()-timedelta(minutes=1)).isoformat(),
   "ends_at":(timezone.now()+timedelta(days=1)).isoformat(),
   "applies_to_all_products":False,"products":[other_product.pk]
  },format="json")
  self.assertEqual(response.status_code,403)

 def test_checkout_applies_discount_and_records_redemption(self):
  discount=StoreDiscountCode.objects.create(
   seller=self.seller,code="SAVE10",discount_type=StoreDiscountCode.DiscountType.PERCENT,
   value=10,starts_at=timezone.now()-timedelta(minutes=1),
   ends_at=timezone.now()+timedelta(days=1),per_user_limit=1
  )
  self.client.force_authenticate(self.buyer)
  response=self.client.post("/api/v1/marketplace/orders/",{
   "items":[{"product_id":str(self.product.public_id),"quantity":2}],
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی",
   "discount_code":"save10"
  },format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["subtotal_amount"],200000)
  self.assertEqual(response.data["discount_amount"],20000)
  self.assertEqual(response.data["total_amount"],180000)
  self.assertEqual(StoreDiscountRedemption.objects.filter(discount_code=discount,user=self.buyer).count(),1)
  discount.refresh_from_db()
  self.assertEqual(discount.usage_count,1)

 def test_same_user_cannot_redeem_beyond_limit(self):
  discount=StoreDiscountCode.objects.create(
   seller=self.seller,code="ONCE",discount_type=StoreDiscountCode.DiscountType.FIXED,
   value=1000,starts_at=timezone.now()-timedelta(minutes=1),
   ends_at=timezone.now()+timedelta(days=1),per_user_limit=1
  )
  self.client.force_authenticate(self.buyer)
  payload={"items":[{"product_id":str(self.product.public_id),"quantity":1}],
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی",
   "discount_code":"ONCE"}
  first=self.client.post("/api/v1/marketplace/orders/",payload,format="json")
  self.assertEqual(first.status_code,201)
  second=self.client.post("/api/v1/marketplace/orders/",payload,format="json")
  self.assertEqual(second.status_code,400)
  self.assertEqual(StoreDiscountRedemption.objects.filter(discount_code=discount,user=self.buyer).count(),1)

 def test_multi_store_checkout_applies_one_discount_per_store(self):
  other_user=User.objects.create_user(username="discount-seller-two",password="Strong-Password-928!")
  other_seller=SellerProfile.objects.create(user=other_user,store_name="فروشگاه دوم تخفیف",is_active=True)
  other_product=Product.objects.create(seller=other_seller,title="محصول فروشگاه دوم",description="شرح",category="عمومی",price_amount=200000,stock_quantity=3,status=Product.Status.ACTIVE)
  now=timezone.now()
  StoreDiscountCode.objects.create(seller=self.seller,code="FIRST10",discount_type="percent",value=10,
   starts_at=now-timedelta(minutes=1),ends_at=now+timedelta(days=1),per_user_limit=1)
  StoreDiscountCode.objects.create(seller=other_seller,code="SECOND20",discount_type="percent",value=20,
   starts_at=now-timedelta(minutes=1),ends_at=now+timedelta(days=1),per_user_limit=1)
  self.client.force_authenticate(self.buyer)
  response=self.client.post("/api/v1/marketplace/orders/",{
   "items":[{"product_id":str(self.product.public_id),"quantity":1},
            {"product_id":str(other_product.public_id),"quantity":1}],
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی",
   "discount_codes":["first10","second20"]
  },format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["subtotal_amount"],300000)
  self.assertEqual(response.data["discount_amount"],50000)
  self.assertEqual(response.data["total_amount"],250000)
  self.assertEqual(len(response.data["applied_discount_codes"]),2)

 def test_cancelled_unpaid_order_releases_discount_quota(self):
  discount=StoreDiscountCode.objects.create(
   seller=self.seller,code="RELEASE10",discount_type=StoreDiscountCode.DiscountType.PERCENT,
   value=10,starts_at=timezone.now()-timedelta(minutes=1),
   ends_at=timezone.now()+timedelta(days=1),per_user_limit=1,usage_count=1
  )
  self.client.force_authenticate(self.buyer)
  order=Order.objects.create(
   buyer=self.buyer,total_amount=90000,subtotal_amount=100000,discount_amount=10000,
   discount_code=discount,shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="نشانی"
  )
  StoreDiscountRedemption.objects.create(
   discount_code=discount,user=self.buyer,order=order,discount_amount=10000
  )
  OrderItem.objects.create(order=order,product=self.product,seller=self.seller,
   product_title=self.product.title,unit_price=100000,quantity=1,line_total=100000)
  self.product.stock_quantity=4
  self.product.save(update_fields=["stock_quantity"])
  response=self.client.post("/api/v1/marketplace/orders/"+str(order.public_id)+"/cancel/",{},format="json")
  self.assertEqual(response.status_code,200)
  discount.refresh_from_db()
  redemption=StoreDiscountRedemption.objects.get(order=order)
  self.assertEqual(discount.usage_count,0)
  self.assertTrue(redemption.is_released)


class MultiStoreOwnershipTests(APITestCase):
 def setUp(self):
  self.user=User.objects.create_user(username="multi-store-owner",password="Strong-Password-928!")
  self.client.force_authenticate(self.user)
  self.first=SellerProfile.objects.create(user=self.user,store_name="فروشگاه اول",is_active=True)
  self.second=SellerProfile.objects.create(user=self.user,store_name="فروشگاه دوم",is_active=True)

 def test_account_can_list_and_create_multiple_stores(self):
  response=self.client.get("/api/v1/marketplace/seller/stores/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(len(response.data["results"]),2)
  created=self.client.post("/api/v1/marketplace/seller/stores/",{
   "store_name":"فروشگاه سوم","seller_type":"individual","description":"شرح فروشگاه"
  },format="json")
  self.assertEqual(created.status_code,201)
  self.assertTrue(created.data["slug"])
  self.assertEqual(SellerProfile.objects.filter(user=self.user).count(),3)

 def test_owner_can_create_product_for_selected_store(self):
  response=self.client.post("/api/v1/marketplace/products/",{
   "target_store_id":self.second.pk,"title":"محصول فروشگاه دوم","description":"شرح",
   "category":"عمومی","price_amount":12000
  },format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(Product.objects.get(public_id=response.data["public_id"]).seller_id,self.second.pk)

 def test_product_creation_requires_store_when_account_has_multiple(self):
  response=self.client.post("/api/v1/marketplace/products/",{
   "title":"محصول بدون فروشگاه","description":"شرح","category":"عمومی",
   "price_amount":12000,"stock_quantity":5
  },format="json")
  self.assertEqual(response.status_code,400)

 def test_discount_code_is_bound_to_selected_store(self):
  response=self.client.post("/api/v1/marketplace/seller/discount-codes/",{
   "target_store_id":self.second.pk,"code":"SECOND-STORE","discount_type":"percent","value":10,
   "starts_at":(timezone.now()-timedelta(minutes=1)).isoformat(),
   "ends_at":(timezone.now()+timedelta(days=1)).isoformat(),
   "applies_to_all_products":True
  },format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(StoreDiscountCode.objects.get(code="SECOND-STORE").seller_id,self.second.pk)


 def test_public_store_page_only_exposes_active_store_and_public_products(self):
  visible=Product.objects.create(seller=self.first,title="کالای عمومی",description="شرح عمومی",
   category="عمومی",price_amount=15000,stock_quantity=3,status=Product.Status.ACTIVE)
  Product.objects.create(seller=self.first,title="پیش‌نویس خصوصی",description="شرح",
   category="عمومی",price_amount=15000,stock_quantity=3,status=Product.Status.DRAFT)
  response=self.client.get("/api/v1/marketplace/store/"+self.first.slug+"/")
  self.assertEqual(response.status_code,200)
  self.assertEqual(response.data["store_name"],self.first.store_name)
  self.assertEqual([x["title"] for x in response.data["products"]],["کالای عمومی"])
  self.assertNotIn("user",response.data)
  self.assertNotIn("seller_id",response.data["products"][0])

 def test_inactive_store_public_page_is_hidden(self):
  self.first.is_active=False
  self.first.save(update_fields=["is_active"])
  response=self.client.get("/api/v1/marketplace/store/"+self.first.slug+"/")
  self.assertEqual(response.status_code,404)

 def test_product_cannot_be_moved_to_another_owned_store_via_update(self):
  product=Product.objects.create(seller=self.first,title="محصول ثابت",description="شرح",
   category="عمومی",price_amount=12000,stock_quantity=5)
  response=self.client.patch("/api/v1/marketplace/products/"+str(product.public_id)+"/",{
   "target_store_id":self.second.pk
  },format="json")
  self.assertEqual(response.status_code,400)
  product.refresh_from_db()
  self.assertEqual(product.seller_id,self.first.pk)

 def test_discount_code_cannot_be_transferred_to_another_owned_store(self):
  discount=StoreDiscountCode.objects.create(seller=self.first,code="FIXED-STORE",
   discount_type="percent",value=10,starts_at=timezone.now()-timedelta(minutes=1),
   ends_at=timezone.now()+timedelta(days=1))
  response=self.client.patch("/api/v1/marketplace/seller/discount-codes/"+str(discount.pk)+"/",{
   "target_store_id":self.second.pk
  },format="json")
  self.assertEqual(response.status_code,400)
  discount.refresh_from_db()
  self.assertEqual(discount.seller_id,self.first.pk)

 def test_cannot_select_another_users_store(self):
  stranger=User.objects.create_user(username="foreign-store-owner",password="Strong-Password-928!")
  foreign=SellerProfile.objects.create(user=stranger,store_name="فروشگاه بیگانه",is_active=True)
  response=self.client.post("/api/v1/marketplace/products/",{
   "target_store_id":foreign.pk,"title":"محصول غیرمجاز","description":"شرح",
   "category":"عمومی","price_amount":12000,"stock_quantity":5
  },format="json")
  self.assertEqual(response.status_code,403)


class OrderExpirationTests(APITestCase):
 def setUp(self):
  self.buyer=User.objects.create_user(username="expiry-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="expiry-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه انقضا",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="کالای رزروی",description="شرح",
   category="عمومی",price_amount=100000,stock_quantity=2,status=Product.Status.ACTIVE)
  self.order=Order.objects.create(buyer=self.buyer,total_amount=90000,subtotal_amount=100000,
   discount_amount=10000,shipping_name="گیرنده",shipping_phone="09120000000",
   shipping_address="نشانی",payment_expires_at=timezone.now()-timedelta(minutes=1))
  OrderItem.objects.create(order=self.order,product=self.product,seller=self.seller,
   product_title=self.product.title,unit_price=100000,quantity=2,line_total=200000)
  self.discount=StoreDiscountCode.objects.create(seller=self.seller,code="EXPIRE10",
   discount_type="percent",value=10,starts_at=timezone.now()-timedelta(days=1),
   ends_at=timezone.now()+timedelta(days=1),usage_count=1)
  StoreDiscountRedemption.objects.create(discount_code=self.discount,user=self.buyer,
   order=self.order,discount_amount=10000)
  self.product.stock_quantity=0
  self.product.save(update_fields=["stock_quantity"])

 def test_expiration_restores_stock_and_discount_quota_once(self):
  now=timezone.now()
  self.assertEqual(expire_overdue_orders(now=now),1)
  self.product.refresh_from_db()
  self.discount.refresh_from_db()
  self.order.refresh_from_db()
  redemption=StoreDiscountRedemption.objects.get(order=self.order)
  self.assertEqual(self.product.stock_quantity,2)
  self.assertEqual(self.discount.usage_count,0)
  self.assertTrue(redemption.is_released)
  self.assertEqual(self.order.status,Order.Status.CANCELLED)
  self.assertEqual(expire_overdue_orders(now=now),0)
  self.product.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,2)

 def test_expiration_does_not_release_stock_while_gateway_payment_is_pending(self):
  PaymentTransaction.objects.create(order=self.order,buyer=self.buyer,amount=self.order.total_amount,
   currency="IRR",provider="test",status=PaymentTransaction.Status.PENDING,
   idempotency_key="expiry-pending-payment")
  self.assertEqual(expire_overdue_orders(now=timezone.now()),0)
  self.product.refresh_from_db()
  self.order.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,0)
  self.assertEqual(self.order.status,Order.Status.PENDING)

 def test_management_command_runs_a_single_expiration_pass(self):
  output=StringIO()
  call_command("expire_pending_orders",stdout=output)
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.CANCELLED)
  self.assertIn("Expired 1",output.getvalue())


class DiscountedPaymentAmountTests(APITestCase):
 def test_payment_intent_uses_net_amount_after_discount(self):
  buyer=User.objects.create_user(username="discounted-payment-buyer",password="Strong-Password-928!")
  order=Order.objects.create(buyer=buyer,subtotal_amount=200000,discount_amount=20000,
   total_amount=180000,currency="IRR",shipping_name="گیرنده",shipping_phone="09120000000",
   shipping_address="نشانی")
  self.client.force_authenticate(buyer)
  response=self.client.post("/api/v1/marketplace/orders/"+str(order.public_id)+"/payment-intent/",
   {"idempotency_key":"net-after-discount"},format="json")
  self.assertEqual(response.status_code,201)
  self.assertEqual(response.data["payment"]["amount"],180000)

 def test_expired_order_cannot_start_a_new_payment_attempt(self):
  buyer=User.objects.create_user(username="expired-payment-buyer",password="Strong-Password-928!")
  order=Order.objects.create(buyer=buyer,total_amount=10000,currency="IRR",
   shipping_name="گیرنده",shipping_phone="09120000000",shipping_address="نشانی",
   payment_expires_at=timezone.now()-timedelta(minutes=1))
  self.client.force_authenticate(buyer)
  response=self.client.post("/api/v1/marketplace/orders/"+str(order.public_id)+"/payment-intent/",
   {"idempotency_key":"expired-order-payment"},format="json")
  self.assertEqual(response.status_code,400)


class VerifiedPaymentAllocationTests(APITestCase):
 def setUp(self):
  from datetime import timedelta
  from django.utils import timezone
  self.buyer=User.objects.create_user(username="capture-buyer",password="Strong-Password-928!")
  self.store_one_user=User.objects.create_user(username="capture-store-one",password="Strong-Password-928!")
  self.store_two_user=User.objects.create_user(username="capture-store-two",password="Strong-Password-928!")
  self.store_one=SellerProfile.objects.create(user=self.store_one_user,store_name="فروشگاه سهم اول",is_active=True)
  self.store_two=SellerProfile.objects.create(user=self.store_two_user,store_name="فروشگاه سهم دوم",is_active=True)
  product_one=Product.objects.create(seller=self.store_one,title="کالای اول",description="شرح",category="عمومی",price_amount=100000,stock_quantity=1,status=Product.Status.ACTIVE)
  product_two=Product.objects.create(seller=self.store_two,title="کالای دوم",description="شرح",category="عمومی",price_amount=200000,stock_quantity=1,status=Product.Status.ACTIVE)
  self.order=Order.objects.create(buyer=self.buyer,subtotal_amount=300000,discount_amount=30000,
   total_amount=270000,currency="IRR",shipping_name="گیرنده",shipping_phone="09120000000",
   shipping_address="نشانی")
  OrderItem.objects.create(order=self.order,product=product_one,seller=self.store_one,
   product_title=product_one.title,unit_price=100000,quantity=1,line_total=100000, commission_rate_bps=0, commission_basis="seller_gross", commission_status="awaiting_capture")
  OrderItem.objects.create(order=self.order,product=product_two,seller=self.store_two,
   product_title=product_two.title,unit_price=200000,quantity=1,line_total=200000, commission_rate_bps=0, commission_basis="seller_gross", commission_status="awaiting_capture")
  now=timezone.now()
  discount_one=StoreDiscountCode.objects.create(seller=self.store_one,code="CAPTURE10",
   discount_type="percent",value=10,starts_at=now-timedelta(days=1),ends_at=now+timedelta(days=1))
  discount_two=StoreDiscountCode.objects.create(seller=self.store_two,code="CAPTURE20",
   discount_type="percent",value=10,starts_at=now-timedelta(days=1),ends_at=now+timedelta(days=1))
  StoreDiscountRedemption.objects.create(discount_code=discount_one,user=self.buyer,order=self.order,discount_amount=10000)
  StoreDiscountRedemption.objects.create(discount_code=discount_two,user=self.buyer,order=self.order,discount_amount=20000)
  self.payment=PaymentTransaction.objects.create(order=self.order,buyer=self.buyer,
   amount=270000,currency="IRR",provider="test-gateway",status=PaymentTransaction.Status.PENDING,
   idempotency_key="capture-payment-once")

 def test_capture_allocates_only_net_paid_amount_per_store(self):
  capture=record_verified_payment(self.payment.pk,provider="test-gateway",
   provider_reference="gateway-ref-001",captured_amount=270000,currency="IRR")
  rows={row.seller_id:row for row in capture.seller_allocations.all()}
  self.assertEqual(capture.amount,270000)
  self.assertEqual(rows[self.store_one.pk].subtotal_amount,100000)
  self.assertEqual(rows[self.store_one.pk].discount_amount,10000)
  self.assertEqual(rows[self.store_one.pk].net_paid_amount,90000)
  self.assertEqual(rows[self.store_two.pk].subtotal_amount,200000)
  self.assertEqual(rows[self.store_two.pk].discount_amount,20000)
  self.assertEqual(rows[self.store_two.pk].net_paid_amount,180000)
  self.order.refresh_from_db()
  self.payment.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PAID)
  self.assertEqual(self.payment.status,PaymentTransaction.Status.SUCCEEDED)

 def test_duplicate_verified_callback_is_idempotent(self):
  first=record_verified_payment(self.payment.pk,provider="test-gateway",
   provider_reference="gateway-ref-002",captured_amount=270000,currency="IRR")
  second=record_verified_payment(self.payment.pk,provider="test-gateway",
   provider_reference="gateway-ref-002",captured_amount=270000,currency="IRR")
  self.assertEqual(first.pk,second.pk)
  self.assertEqual(PaymentCapture.objects.filter(order=self.order).count(),1)
  self.assertEqual(SellerPaymentAllocation.objects.filter(capture=first).count(),2)

 def test_capture_rejects_amount_mismatch(self):
  with self.assertRaises(ValueError):
   record_verified_payment(self.payment.pk,provider="test-gateway",
    provider_reference="gateway-ref-003",captured_amount=280000,currency="IRR")
  self.assertEqual(PaymentCapture.objects.filter(order=self.order).count(),0)
  self.order.refresh_from_db()
  self.assertEqual(self.order.status,Order.Status.PENDING)



class PlatformDiscountFundingTests(APITestCase):
 def setUp(self):
  from datetime import timedelta
  from django.utils import timezone
  self.buyer=User.objects.create_user(username="platform-discount-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="platform-discount-seller",password="Strong-Password-928!")
  self.store=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه با تخفیف پلتفرم",is_active=True)
  self.product=Product.objects.create(seller=self.store,title="محصول مشمول",description="شرح",
   category="عمومی",price_amount=100000,stock_quantity=5,status=Product.Status.ACTIVE)
  now=timezone.now()
  PlatformCommissionRule.objects.create(scope="global",rate_bps=0,commission_basis="seller_gross",effective_from=now-timedelta(days=1),version=1,is_active=True)
  self.code=StoreDiscountCode.objects.create(
   seller=None,issuer=StoreDiscountCode.Issuer.PLATFORM,code="PLATFORM10",
   discount_type="fixed",value=10000,starts_at=now-timedelta(minutes=1),
   ends_at=now+timedelta(days=2),usage_limit=5,applies_to_all_products=True
  )

 def test_platform_discount_keeps_seller_full_payable(self):
  self.client.force_authenticate(self.buyer)
  response=self.client.post("/api/v1/marketplace/orders/",{
   "items":[{"product_id":str(self.product.public_id),"quantity":1}],
   "discount_code":"PLATFORM10",
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی"
  },format="json")
  self.assertEqual(response.status_code,201)
  order=Order.objects.get(public_id=response.data["public_id"])
  self.assertEqual(order.subtotal_amount,100000)
  self.assertEqual(order.discount_amount,10000)
  self.assertEqual(order.total_amount,90000)
  redemption=StoreDiscountRedemption.objects.get(order=order)
  self.assertEqual(redemption.seller_allocations,{str(self.store.pk):10000})
  payment=PaymentTransaction.objects.create(order=order,buyer=self.buyer,amount=90000,
   currency="IRR",provider="test-gateway",status=PaymentTransaction.Status.PENDING,
   idempotency_key="platform-discount-payment")
  capture=record_verified_payment(payment.pk,provider="test-gateway",
   provider_reference="platform-discount-ref",captured_amount=90000,currency="IRR")
  allocation=capture.seller_allocations.get(seller=self.store)
  self.assertEqual(allocation.subtotal_amount,100000)
  self.assertEqual(allocation.discount_amount,0)
  self.assertEqual(allocation.platform_discount_amount,10000)
  self.assertEqual(allocation.seller_payable_amount,100000)
  self.assertEqual(allocation.net_paid_amount,90000)

 def test_platform_discount_spreads_across_multiple_stores(self):
  second_user=User.objects.create_user(username="platform-discount-seller-two",password="Strong-Password-928!")
  second_store=SellerProfile.objects.create(user=second_user,store_name="فروشگاه دوم",is_active=True)
  second_product=Product.objects.create(seller=second_store,title="محصول دوم",description="شرح",
   category="عمومی",price_amount=200000,stock_quantity=3,status=Product.Status.ACTIVE)
  self.client.force_authenticate(self.buyer)
  response=self.client.post("/api/v1/marketplace/orders/",{
   "items":[
    {"product_id":str(self.product.public_id),"quantity":1},
    {"product_id":str(second_product.public_id),"quantity":1}
   ],
   "discount_code":"PLATFORM10",
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی"
  },format="json")
  self.assertEqual(response.status_code,201)
  order=Order.objects.get(public_id=response.data["public_id"])
  redemption=StoreDiscountRedemption.objects.get(order=order)
  self.assertEqual(sum(redemption.seller_allocations.values()),10000)
  self.assertEqual(set(redemption.seller_allocations.keys()),{str(self.store.pk),str(second_store.pk)})

 def test_code_name_can_be_reused_after_exhaustion_or_soft_deletion(self):
  with self.assertRaises(IntegrityError):
   with transaction.atomic():
    StoreDiscountCode.objects.create(seller=self.store,code="PLATFORM10",
     discount_type="fixed",value=1000,starts_at=self.code.starts_at,ends_at=self.code.ends_at)
  # Exhaustion alone releases the code name; the historical record remains intact.
  self.code.is_exhausted=True
  self.code.save(update_fields=["is_exhausted"])
  replacement=StoreDiscountCode.objects.create(seller=self.store,code="PLATFORM10",
   discount_type="fixed",value=1000,starts_at=self.code.starts_at,ends_at=self.code.ends_at)
  self.assertNotEqual(replacement.pk,self.code.pk)

 def test_expired_code_name_is_released_and_can_be_reused(self):
  from datetime import timedelta
  from django.utils import timezone
  self.code.ends_at=timezone.now()-timedelta(minutes=1)
  self.code.save(update_fields=["ends_at"])
  self.assertEqual(expire_discount_codes(now=timezone.now()),1)
  self.code.refresh_from_db()
  self.assertFalse(self.code.is_active)
  replacement=StoreDiscountCode.objects.create(
   seller=self.store,code="PLATFORM10",discount_type="fixed",value=1000,
   starts_at=timezone.now(),ends_at=timezone.now()+timedelta(days=1)
  )
  self.assertNotEqual(replacement.pk,self.code.pk)

 def test_seller_cannot_create_or_edit_platform_issued_code_through_seller_api(self):
  self.client.force_authenticate(self.seller_user)
  response=self.client.post("/api/v1/marketplace/seller/discount-codes/",{
   "code":"FORGED-PLATFORM","issuer":"platform","discount_type":"fixed","value":1000,
   "starts_at":self.code.starts_at.isoformat(),"ends_at":self.code.ends_at.isoformat()
  },format="json")
  self.assertEqual(response.status_code,201)
  created=StoreDiscountCode.objects.get(code="FORGED-PLATFORM")
  self.assertEqual(created.issuer,StoreDiscountCode.Issuer.SELLER)
  self.assertEqual(created.seller_id,self.store.pk)


class PlatformTwoPersonApprovalTests(APITestCase):
 def setUp(self):
  self.first=User.objects.create_user(username="platform-admin-one",password="Strong-Password-928!")
  self.second=User.objects.create_user(username="platform-admin-two",password="Strong-Password-928!")
  PlatformAdminAccount.objects.create(user=self.first,slot=PlatformAdminAccount.Slot.FIRST,display_name="مدیر اول")
  PlatformAdminAccount.objects.create(user=self.second,slot=PlatformAdminAccount.Slot.SECOND,display_name="مدیر دوم")

 def test_requester_cannot_approve_own_commission_change(self):
  from django.utils import timezone
  from rest_framework.exceptions import PermissionDenied
  change=submit_platform_change(
   actor=self.first,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":500,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  )
  with self.assertRaises(PermissionDenied):
   decide_platform_change(actor=self.first,request_id=change.pk,decision="approved")
  change.refresh_from_db()
  self.assertEqual(change.status,PlatformChangeRequest.Status.PENDING)

 def test_second_admin_approval_applies_commission_rule_and_audit(self):
  from django.utils import timezone
  change=submit_platform_change(
   actor=self.first,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":500,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  )
  decided=decide_platform_change(actor=self.second,request_id=change.pk,decision="approved",note="تأیید مدیر دوم")
  self.assertEqual(decided.status,PlatformChangeRequest.Status.APPLIED)
  self.assertEqual(decided.approved_by_id,self.second.pk)
  self.assertEqual(PlatformCommissionRule.objects.filter(scope="global",rate_bps=500).count(),1)
  self.assertEqual(PlatformChangeDecision.objects.filter(request=change,actor=self.second,decision="approved").count(),1)


 def test_request_payload_cannot_be_modified_after_submission(self):
  from django.utils import timezone
  change=submit_platform_change(
   actor=self.first,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":250,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  )
  change.payload={"scope":"global","rate_bps":9999,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  with self.assertRaises(RuntimeError):
   change.save()

 def test_scheduled_commission_rule_does_not_disable_current_rule_early(self):
  from datetime import timedelta
  from django.utils import timezone
  now=timezone.now()
  old=PlatformCommissionRule.objects.create(
   scope="global",rate_bps=300,commission_basis="seller_gross",
   effective_from=now-timedelta(days=1),version=1,is_active=True
  )
  future=now+timedelta(days=2)
  change=submit_platform_change(
   actor=self.first,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":450,"commission_basis":"seller_gross","effective_from":future.isoformat()}
  )
  decide_platform_change(actor=self.second,request_id=change.pk,decision="approved")
  old.refresh_from_db()
  self.assertTrue(old.is_active)
  self.assertEqual(old.effective_until,future)
  self.assertEqual(resolve_commission_rule(seller_id=999,category="عمومی",at=now).pk,old.pk)
  self.assertEqual(resolve_commission_rule(seller_id=999,category="عمومی",at=future).rate_bps,450)


 def test_commercial_overview_only_returns_sections_with_explicit_permissions(self):
  limited=User.objects.create_user(username="commission-only-admin",password="Strong-Password-928!",phone_number="+989120000061",phone_verified=True)
  grant_platform_admin_permission(
   actor=self.first,target=limited,
   permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION
  )
  self.client.force_authenticate(limited,token={"platform_admin_mfa":True})
  url="/api/v1/marketplace/platform-admin/overview/"
  response=self.client.get(url)
  self.assertEqual(response.status_code,200)
  self.assertIn("commission_rules",response.data)
  self.assertNotIn("subscription_plans",response.data)
  self.assertNotIn("platform_discounts",response.data)

 def test_commercial_overview_returns_no_financial_sections_without_grants(self):
  user=User.objects.create_user(username="ordinary-user-overview",password="Strong-Password-928!")
  self.client.force_authenticate(user,token={"platform_admin_mfa":True})
  response=self.client.get("/api/v1/marketplace/platform-admin/overview/")
  self.assertEqual(response.status_code,403)


 def test_only_primary_admin_can_grant_or_revoke_permissions(self):
  delegated=User.objects.create_user(username="delegated-manager",password="Strong-Password-928!",phone_number="+989120000062",phone_verified=True)
  grant=grant_platform_admin_permission(
   actor=self.first,target=delegated,
   permission_code=PlatformAdminGrant.Permission.APPROVE_SUBSCRIPTION,
   note="مسئول بررسی اشتراک‌ها"
  )
  self.assertTrue(has_platform_permission(delegated,"marketplace.approve_subscription_change"))
  from rest_framework.exceptions import PermissionDenied
  with self.assertRaises(PermissionDenied):
   grant_platform_admin_permission(
    actor=delegated,target=User.objects.create_user(username="third-user",password="Strong-Password-928!"),
    permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION
   )
  revoked=revoke_platform_admin_permission(actor=self.second,grant_id=grant.pk,note="پایان مسئولیت")
  self.assertIsNotNone(revoked.revoked_at)
  self.assertFalse(has_platform_permission(delegated,"marketplace.approve_subscription_change"))


 def test_submitter_cannot_approve_without_separate_approval_grant(self):
  from django.utils import timezone
  from rest_framework.exceptions import PermissionDenied
  submitter=User.objects.create_user(username="commission-submitter",password="Strong-Password-928!",phone_number="+989120000063",phone_verified=True)
  reviewer=User.objects.create_user(username="commission-reviewer",password="Strong-Password-928!",phone_number="+989120000064",phone_verified=True)
  grant_platform_admin_permission(actor=self.first,target=submitter,permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION)
  grant_platform_admin_permission(actor=self.second,target=reviewer,permission_code=PlatformAdminGrant.Permission.APPROVE_COMMISSION)
  change=submit_platform_change(
   actor=submitter,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":200,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  )
  with self.assertRaises(PermissionDenied):
   decide_platform_change(actor=submitter,request_id=change.pk,decision="approved")
  decided=decide_platform_change(actor=reviewer,request_id=change.pk,decision="approved")
  self.assertEqual(decided.status,PlatformChangeRequest.Status.APPLIED)


 def test_submit_only_manager_cannot_view_another_managers_requests(self):
  from django.utils import timezone
  first_submitter=User.objects.create_user(username="submitter-one",password="Strong-Password-928!",phone_number="+989120000065",phone_verified=True)
  second_submitter=User.objects.create_user(username="submitter-two",password="Strong-Password-928!",phone_number="+989120000066",phone_verified=True)
  reviewer=User.objects.create_user(username="commission-reviewer-two",password="Strong-Password-928!",phone_number="+989120000067",phone_verified=True)
  grant_platform_admin_permission(actor=self.first,target=first_submitter,permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION)
  grant_platform_admin_permission(actor=self.first,target=second_submitter,permission_code=PlatformAdminGrant.Permission.SUBMIT_COMMISSION)
  grant_platform_admin_permission(actor=self.second,target=reviewer,permission_code=PlatformAdminGrant.Permission.APPROVE_COMMISSION)
  submit_platform_change(
   actor=first_submitter,category=PlatformChangeRequest.Category.COMMISSION,
   action="create",payload={"scope":"global","rate_bps":100,"commission_basis":"seller_gross","effective_from":timezone.now().isoformat()}
  )
  self.client.force_authenticate(second_submitter,token={"platform_admin_mfa":True})
  own_view=self.client.get("/api/v1/marketplace/platform-admin/change-requests/")
  self.assertEqual(own_view.status_code,200)
  self.assertEqual(own_view.data["results"],[])
  self.client.force_authenticate(reviewer,token={"platform_admin_mfa":True})
  reviewer_view=self.client.get("/api/v1/marketplace/platform-admin/change-requests/")
  self.assertEqual(reviewer_view.status_code,200)
  self.assertEqual(len(reviewer_view.data["results"]),1)


 def test_commission_change_requires_explicit_basis(self):
  from django.utils import timezone
  from rest_framework.exceptions import ValidationError
  with self.assertRaises(ValidationError):
   submit_platform_change(
    actor=self.first,category=PlatformChangeRequest.Category.COMMISSION,
    action="create",payload={"scope":"global","rate_bps":250,"effective_from":timezone.now().isoformat()}
   )


class VariantCheckoutReservationTests(APITestCase):
 def setUp(self):
  self.buyer=User.objects.create_user(username="variant-checkout-buyer",password="Strong-Password-928!")
  self.seller_user=User.objects.create_user(username="variant-checkout-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه تنوع",is_active=True)
  self.product=Product.objects.create(
   seller=self.seller,title="کفش",description="شرح",category="پوشاک",
   price_amount=100000,stock_quantity=9,status=Product.Status.ACTIVE
  )
  self.variant=ProductVariant.objects.create(
   product=self.product,title="مشکی / ۴۲",attributes={"color":"مشکی","size":"42"},
   price_amount=125000,stock_quantity=3
  )
  self.client.force_authenticate(self.buyer)
  self.checkout_url="/api/v1/marketplace/orders/"
  self.payload={
   "items":[{"product_id":str(self.product.public_id),"variant_id":str(self.variant.public_id),"quantity":2}],
   "shipping_name":"گیرنده","shipping_phone":"09120000000","shipping_address":"نشانی"
  }

 def test_checkout_reserves_selected_variant_and_uses_its_price(self):
  response=self.client.post(self.checkout_url,self.payload,format="json")
  self.assertEqual(response.status_code,201)
  self.variant.refresh_from_db()
  self.product.refresh_from_db()
  self.assertEqual(self.variant.stock_quantity,1)
  self.assertEqual(self.product.stock_quantity,9)
  item=OrderItem.objects.get(order__public_id=response.data["public_id"])
  self.assertEqual(item.variant_id,self.variant.pk)
  self.assertEqual(item.unit_price,125000)
  self.assertEqual(item.variant_title,"مشکی / ۴۲")
  self.assertEqual(item.line_total,250000)
  self.assertEqual(str(response.data["items"][0]["variant_public_id"]),str(self.variant.public_id))
  reserved=InventoryMovement.objects.get(order_item=item,reason=InventoryMovement.Reason.ORDER_RESERVED)
  self.assertEqual(reserved.quantity_delta,-2)
  self.assertEqual(reserved.quantity_before,3)
  self.assertEqual(reserved.quantity_after,1)

 def test_product_with_variants_requires_variant_selection(self):
  payload={**self.payload,"items":[{"product_id":str(self.product.public_id),"quantity":1}]}
  response=self.client.post(self.checkout_url,payload,format="json")
  self.assertEqual(response.status_code,400)
  self.variant.refresh_from_db()
  self.assertEqual(self.variant.stock_quantity,3)
  self.assertEqual(Order.objects.filter(buyer=self.buyer).count(),0)

 def test_invalid_variant_identifier_is_rejected(self):
  payload={**self.payload,"items":[{"product_id":str(self.product.public_id),"variant_id":"00000000-0000-0000-0000-000000000000","quantity":1}]}
  response=self.client.post(self.checkout_url,payload,format="json")
  self.assertEqual(response.status_code,400)
  self.variant.refresh_from_db()
  self.assertEqual(self.variant.stock_quantity,3)

 def test_cancelling_unpaid_order_restores_variant_stock_once(self):
  response=self.client.post(self.checkout_url,self.payload,format="json")
  self.assertEqual(response.status_code,201)
  cancel_url="/api/v1/marketplace/orders/"+str(response.data["public_id"])+"/cancel/"
  cancelled=self.client.post(cancel_url,{},format="json")
  self.assertEqual(cancelled.status_code,200)
  self.variant.refresh_from_db()
  self.assertEqual(self.variant.stock_quantity,3)
  released=InventoryMovement.objects.get(order_item__order__public_id=response.data["public_id"],reason=InventoryMovement.Reason.ORDER_RELEASED)
  self.assertEqual(released.quantity_delta,2)
  self.assertEqual(released.quantity_before,1)
  self.assertEqual(released.quantity_after,3)
  again=self.client.post(cancel_url,{},format="json")
  self.assertEqual(again.status_code,400)
  self.variant.refresh_from_db()
  self.assertEqual(self.variant.stock_quantity,3)
