from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from .models import Order, PaymentTransaction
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
