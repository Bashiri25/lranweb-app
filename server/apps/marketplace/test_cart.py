from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CartItem, Product, ProductVariant, SellerProfile, ShoppingCart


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
