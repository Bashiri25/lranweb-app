from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import SellerProfile, StoreMembership, StoreAccessAudit


User = get_user_model()


class StoreMembershipAPITests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="store-owner", password="Strong-Password-123!")
        self.member = User.objects.create_user(username="store-member", password="Strong-Password-123!")
        self.outsider = User.objects.create_user(username="store-outsider", password="Strong-Password-123!")
        self.store = SellerProfile.objects.create(user=self.owner, store_name="فروشگاه آزمایشی")

    def test_owner_can_add_member_with_store_scoped_permissions(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/marketplace/seller/stores/{self.store.pk}/members/",
            {"user_public_id": str(self.member.public_id), "permissions": ["view_products", "manage_products"]},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        membership = StoreMembership.objects.get(seller=self.store, user=self.member)
        self.assertEqual(set(membership.permissions), {"view_products", "manage_products"})
        self.assertTrue(StoreAccessAudit.objects.filter(
            seller=self.store, actor=self.owner, target_user=self.member, action="member_added"
        ).exists())

    def test_outsider_cannot_read_or_manage_store_members(self):
        self.client.force_authenticate(self.outsider)
        response = self.client.get(f"/api/v1/marketplace/seller/stores/{self.store.pk}/members/")
        self.assertEqual(response.status_code, 403)

    def test_member_cannot_grant_membership_management_permission(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_members"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/marketplace/seller/stores/{self.store.pk}/members/",
            {"user_public_id": str(self.outsider.public_id), "permissions": ["manage_members"]},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_member_can_create_product_only_with_store_product_permission(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["manage_products"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            "/api/v1/marketplace/products/",
            {
                "target_store_id": self.store.pk,
                "title": "محصول آزمایشی",
                "description": "توضیحات",
                "category": "عمومی",
                "price_amount": 120000,
                "stock_quantity": 3,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.store.products.get().title, "محصول آزمایشی")

    def test_member_without_product_permission_cannot_create_product(self):
        StoreMembership.objects.create(
            seller=self.store, user=self.member, invited_by=self.owner,
            permissions=["view_store"],
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            "/api/v1/marketplace/products/",
            {
                "target_store_id": self.store.pk,
                "title": "نباید ثبت شود",
                "description": "توضیحات",
                "category": "عمومی",
                "price_amount": 120000,
                "stock_quantity": 3,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
