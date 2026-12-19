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
  self.assertEqual(response.status_code,404)
  missing=self.client.post("/api/v1/marketplace/orders/00000000-0000-0000-0000-000000000001/payment-intent/",{"idempotency_key":"payment-attempt-004"},format="json")
  self.assertEqual(missing.status_code,404)
  self.assertEqual(response.data,missing.data)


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
  self.assertEqual(rows[0]["total_amount"],1000)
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
  self.assertEqual(response.status_code,404)
  missing=self.client.post("/api/v1/marketplace/orders/00000000-0000-0000-0000-000000000001/cancel/",{},format="json")
  self.assertEqual(missing.status_code,404)
  self.assertEqual(response.data,missing.data)
  self.product.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,1)


class GuestMarketplaceAccessTests(APITestCase):
 def setUp(self):
  self.seller_user=User.objects.create_user(username="guest-view-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه عمومی",is_active=True)
  self.product=Product.objects.create(seller=self.seller,title="محصول قابل مشاهده",description="شرح عمومی",category="عمومی",price_amount=12000,stock_quantity=5,status=Product.Status.ACTIVE)

 def test_guest_can_browse_products_and_open_product_details(self):
  listing=self.client.get("/api/v1/marketplace/products/")
  detail=self.client.get("/api/v1/marketplace/products/"+str(self.product.public_id)+"/")
  self.assertEqual(listing.status_code,200)
  self.assertEqual(detail.status_code,200)
  self.assertEqual(detail.data["public_id"],str(self.product.public_id))

 def test_guest_cannot_create_order(self):
  response=self.client.post("/api/v1/marketplace/orders/",{
   "items":[{"product_id":str(self.product.public_id),"quantity":1}],
   "shipping_name":"مهمان","shipping_phone":"09120000000","shipping_address":"نشانی آزمایشی"
  },format="json")
  self.assertEqual(response.status_code,401)
  self.assertEqual(Order.objects.count(),0)
  self.product.refresh_from_db()
  self.assertEqual(self.product.stock_quantity,5)

 def test_guest_cannot_discover_draft_or_paused_product_by_identifier(self):
  draft=Product.objects.create(seller=self.seller,title="پیش‌نویس خصوصی",description="شرح",category="عمومی",price_amount=15000,stock_quantity=2,status=Product.Status.DRAFT)
  paused=Product.objects.create(seller=self.seller,title="محصول متوقف",description="شرح",category="عمومی",price_amount=15000,stock_quantity=2,status=Product.Status.PAUSED)
  draft_response=self.client.get("/api/v1/marketplace/products/"+str(draft.public_id)+"/")
  paused_response=self.client.get("/api/v1/marketplace/products/"+str(paused.public_id)+"/")
  self.assertEqual(draft_response.status_code,404)
  self.assertEqual(paused_response.status_code,404)

 def test_seller_can_still_view_own_draft_product(self):
  draft=Product.objects.create(seller=self.seller,title="پیش‌نویس خودم",description="شرح",category="عمومی",price_amount=15000,stock_quantity=0,status=Product.Status.DRAFT)
  self.client.force_authenticate(self.seller_user)
  response=self.client.get("/api/v1/marketplace/products/"+str(draft.public_id)+"/")
  self.assertEqual(response.status_code,200)


class GuestProductSearchPrivacyTests(APITestCase):
 def setUp(self):
  self.seller_user=User.objects.create_user(username="product-search-seller",password="Strong-Password-928!")
  self.seller=SellerProfile.objects.create(user=self.seller_user,store_name="فروشگاه جست‌وجو",is_active=True)
  Product.objects.create(
   seller=self.seller,title="محصول عمومی جست‌وجو",description="قابل مشاهده",
   category="عمومی",price_amount=1000,stock_quantity=5,status=Product.Status.ACTIVE
  )
  self.private_product=Product.objects.create(
   seller=self.seller,title="محصول محرمانه جست‌وجو",description="پیش‌نویس",
   category="عمومی",price_amount=1000,stock_quantity=5,status=Product.Status.DRAFT
  )

 def test_guest_product_search_does_not_return_private_drafts(self):
  public=self.client.get("/api/v1/marketplace/products/?q=عمومی جست‌وجو")
  private=self.client.get("/api/v1/marketplace/products/?q=محرمانه جست‌وجو")
  self.assertEqual(public.status_code,200)
  self.assertEqual(len(public.data.get("results",public.data)),1)
  self.assertEqual(private.status_code,200)
  self.assertEqual(len(private.data.get("results",private.data)),0)
