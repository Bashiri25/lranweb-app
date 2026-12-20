from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CartItem, Product, ProductVariant, SellerProfile, ShoppingCart, Order, InventoryMovement


User = get_user_model()


class VariantAwareShoppingCartTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="cart-buyer", password="Strong-Password-928!")
        self.seller_user = User.objects.create_user(username="cart-seller", password="Strong-Password-928!")
        self.store = SellerProfile.objects.create(
            user=self.seller_user, store_name="فروشگاه سبد", is_active=True,
        )
        self.product = Product.objects.create(
            seller=self.store, title="کاپشن", description="شرح",
            category="پوشاک", price_amount=900000,
            stock_quantity=20, status=Product.Status.ACTIVE,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product, title="سرمه‌ای / L",
            attributes={"color": "سرمه‌ای", "size": "L"},
            price_amount=950000, stock_quantity=4,
        )
        self.client.force_authenticate(self.user)
        self.cart_url = "/api/v1/marketplace/cart/"
        self.items_url = "/api/v1/marketplace/cart/items/"

    def test_add_variant_to_cart_uses_variant_price_and_does_not_reserve_stock(self):
        response = self.client.post(self.items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 2,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["unit_price"], 950000)
        self.assertEqual(response.data["variant_title"], "سرمه‌ای / L")
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 4)
        self.assertEqual(CartItem.objects.filter(cart__user=self.user).count(), 1)

    def test_cart_summary_shows_available_subtotal(self):
        self.client.post(self.items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 2,
        }, format="json")
        response = self.client.get(self.cart_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["item_count"], 2)
        self.assertEqual(response.data["available_subtotal_amount"], 1900000)
        self.assertTrue(response.data["items"][0]["is_available"])

    def test_product_with_variants_cannot_be_added_without_variant(self):
        response = self.client.post(self.items_url, {
            "product_public_id": str(self.product.public_id), "quantity": 1,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.filter(cart__user=self.user).count(), 0)

    def test_variant_must_belong_to_selected_product(self):
        other = Product.objects.create(
            seller=self.store, title="کفش", description="شرح",
            category="پوشاک", price_amount=500000,
            stock_quantity=2, status=Product.Status.ACTIVE,
        )
        response = self.client.post(self.items_url, {
            "product_public_id": str(other.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 1,
        }, format="json")
        self.assertEqual(response.status_code, 404)

    def test_quantity_can_be_updated_and_item_removed_only_from_own_cart(self):
        added = self.client.post(self.items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 1,
        }, format="json")
        item_id = added.data["id"]
        changed = self.client.patch(self.items_url + f"{item_id}/", {
            "quantity": 3,
        }, format="json")
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.data["quantity"], 3)
        removed = self.client.delete(self.items_url + f"{item_id}/")
        self.assertEqual(removed.status_code, 204)
        self.assertFalse(CartItem.objects.filter(pk=item_id).exists())

    def test_cart_item_is_not_visible_to_another_account(self):
        added = self.client.post(self.items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 1,
        }, format="json")
        other = User.objects.create_user(username="other-cart-buyer", password="Strong-Password-928!")
        self.client.force_authenticate(other)
        response = self.client.patch(self.items_url + f"{added.data['id']}/", {
            "quantity": 2,
        }, format="json")
        self.assertEqual(response.status_code, 404)


class CartCheckoutIntegrationTests(APITestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username="cart-checkout-buyer", password="Strong-Password-928!")
        seller_user = User.objects.create_user(username="cart-checkout-seller", password="Strong-Password-928!")
        self.store = SellerProfile.objects.create(user=seller_user, store_name="فروشگاه سفارش", is_active=True)
        self.product = Product.objects.create(
            seller=self.store, title="کیف", description="شرح",
            category="لوازم", price_amount=300000,
            stock_quantity=0, status=Product.Status.ACTIVE,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product, title="قهوه‌ای",
            attributes={"color": "قهوه‌ای"}, stock_quantity=5,
            price_amount=330000,
        )
        self.client.force_authenticate(self.buyer)
        self.cart_items_url = "/api/v1/marketplace/cart/items/"

    def test_checkout_from_cart_creates_order_reserves_variant_and_clears_cart(self):
        added = self.client.post(self.cart_items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 2,
        }, format="json")
        self.assertEqual(added.status_code, 201)
        response = self.client.post("/api/v1/marketplace/orders/", {
            "use_cart": True,
            "shipping_name": "گیرنده",
            "shipping_phone": "09120000000",
            "shipping_address": "نشانی",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Order.objects.filter(buyer=self.buyer).count(), 1)
        self.assertEqual(CartItem.objects.filter(cart__user=self.buyer).count(), 0)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock_quantity, 3)
        item = Order.objects.get(buyer=self.buyer).items.get()
        self.assertEqual(item.variant_id, self.variant.pk)
        self.assertEqual(item.unit_price, 330000)
        self.assertTrue(InventoryMovement.objects.filter(
            order_item=item, reason=InventoryMovement.Reason.ORDER_RESERVED,
        ).exists())

    def test_failed_cart_checkout_keeps_cart_item(self):
        self.client.post(self.cart_items_url, {
            "product_public_id": str(self.product.public_id),
            "variant_public_id": str(self.variant.public_id),
            "quantity": 2,
        }, format="json")
        self.variant.stock_quantity = 1
        self.variant.save(update_fields=["stock_quantity", "updated_at"])
        response = self.client.post("/api/v1/marketplace/orders/", {
            "use_cart": True,
            "shipping_name": "گیرنده",
            "shipping_phone": "09120000000",
            "shipping_address": "نشانی",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(CartItem.objects.filter(cart__user=self.buyer).count(), 1)
        self.assertEqual(Order.objects.filter(buyer=self.buyer).count(), 0)
