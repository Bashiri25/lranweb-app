from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Product, ProductVariant, SellerProfile, InventoryMovement, StoreMembership


User = get_user_model()


class ProductVariantInventoryTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="variant-owner", password="Strong-Password-123!")
        self.member = User.objects.create_user(username="variant-member", password="Strong-Password-123!")
        self.store = SellerProfile.objects.create(user=self.owner, store_name="فروشگاه تنوع")
        self.product = Product.objects.create(
            seller=self.store, title="پیراهن", description="شرح",
            category="پوشاک", price_amount=500000, stock_quantity=0,
        )
        self.list_url = f"/api/v1/marketplace/seller/stores/{self.store.pk}/products/{self.product.public_id}/variants/"
        self.inventory_url = f"/api/v1/marketplace/seller/stores/{self.store.pk}/inventory/movements/"

    def test_owner_can_create_variant_without_direct_stock_input(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.list_url, {
            "title": "آبی / متوسط", "sku": "SHIRT-BLUE-M",
            "attributes": {"color": "آبی", "size": "M"},
            "price_amount": 520000,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        variant = ProductVariant.objects.get(product=self.product)
        self.assertEqual(variant.stock_quantity, 0)
        self.assertEqual(variant.attributes["color"], "آبی")

    def test_variant_stock_is_adjusted_through_inventory_ledger(self):
        variant = ProductVariant.objects.create(
            product=self.product, title="قرمز / بزرگ",
            attributes={"color": "قرمز", "size": "L"},
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.inventory_url, {
            "variant_public_id": str(variant.public_id),
            "quantity_delta": 12, "reason": "restock",
            "idempotency_key": "variant-restock-001",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 12)
        movement = InventoryMovement.objects.get(idempotency_key="variant-restock-001")
        self.assertEqual(movement.variant_id, variant.pk)
        self.assertEqual(movement.product_id, self.product.pk)

    def test_variant_stock_cannot_be_negative(self):
        variant = ProductVariant.objects.create(product=self.product, title="سبز / کوچک", stock_quantity=2)
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.inventory_url, {
            "variant_public_id": str(variant.public_id),
            "quantity_delta": -3, "reason": "correction",
            "idempotency_key": "variant-negative-001",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 2)

    def test_member_can_manage_variants_only_with_product_permission(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_products"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(self.list_url, {
            "title": "سفید / کوچک", "attributes": {"color": "سفید", "size": "S"},
        }, format="json")
        self.assertEqual(response.status_code, 201)

    def test_variant_stock_cannot_be_changed_by_variant_patch(self):
        variant = ProductVariant.objects.create(product=self.product, title="مشکی / متوسط", stock_quantity=4)
        self.client.force_authenticate(self.owner)
        response = self.client.patch(self.list_url + f"{variant.public_id}/", {
            "stock_quantity": 99,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 4)
