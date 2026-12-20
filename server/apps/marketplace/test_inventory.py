from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import InventoryMovement, Product, SellerProfile, StoreMembership


User = get_user_model()


class StoreInventoryMovementTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="inventory-owner", password="Strong-Password-123!")
        self.member = User.objects.create_user(username="inventory-manager", password="Strong-Password-123!")
        self.outsider = User.objects.create_user(username="inventory-outsider", password="Strong-Password-123!")
        self.store = SellerProfile.objects.create(user=self.owner, store_name="فروشگاه انبار")
        self.product = Product.objects.create(
            seller=self.store, title="کالای انبار", description="شرح",
            category="عمومی", price_amount=10000, stock_quantity=8,
        )
        self.url = f"/api/v1/marketplace/seller/stores/{self.store.pk}/inventory/movements/"

    def test_owner_can_record_restock_and_stock_is_reconciled(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {
            "product_public_id": str(self.product.public_id),
            "quantity_delta": 5, "reason": "restock",
            "idempotency_key": "restock-001",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 13)
        self.assertEqual(response.data["quantity_before"], 8)
        self.assertEqual(response.data["quantity_after"], 13)

    def test_inventory_cannot_become_negative(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {
            "product_public_id": str(self.product.public_id),
            "quantity_delta": -9, "reason": "correction",
            "idempotency_key": "negative-001",
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
        self.assertEqual(InventoryMovement.objects.count(), 0)

    def test_idempotent_retry_does_not_apply_stock_twice(self):
        self.client.force_authenticate(self.owner)
        payload = {
            "product_public_id": str(self.product.public_id),
            "quantity_delta": 4, "reason": "restock",
            "idempotency_key": "same-request-001",
        }
        first = self.client.post(self.url, payload, format="json")
        second = self.client.post(self.url, payload, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 12)
        self.assertEqual(InventoryMovement.objects.count(), 1)

    def test_member_requires_inventory_permission(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_products"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {
            "product_public_id": str(self.product.public_id),
            "quantity_delta": 1, "reason": "restock",
            "idempotency_key": "member-no-stock-001",
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_member_with_inventory_permission_can_adjust_stock(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_inventory"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(self.url, {
            "product_public_id": str(self.product.public_id),
            "quantity_delta": -2, "reason": "damaged",
            "idempotency_key": "member-stock-001",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 6)

    def test_outsider_cannot_read_inventory_history(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_direct_product_stock_patch_is_rejected(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(
            f"/api/v1/marketplace/products/{self.product.public_id}/",
            {"stock_quantity": 99}, format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 8)
