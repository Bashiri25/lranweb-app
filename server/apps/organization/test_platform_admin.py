from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from apps.ideas.models import Idea, IdeaBookmark, IdeaStatus
from apps.teams.models import TeamInvitation, TeamMembership
from apps.experts.models import ServiceRequest
from apps.notifications.models import Notification
from apps.workspace.models import Task
from apps.marketplace.models import SellerProfile, Product, Order

User = get_user_model()


class PlatformAdminRoleTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="platform-role-staff", password="Strong-Password-928!", is_staff=True
        )
        self.owner = User.objects.create_user(
            username="platform-role-owner", email="private-platform@example.test",
            phone_number="+989121234567", password="Strong-Password-928!"
        )
        self.private_idea = Idea.objects.create(
            owner=self.owner, title="Private administration probe",
            summary="private summary", description="private description",
            status=IdeaStatus.DRAFT, visibility="private",
        )
        self.public_idea = Idea.objects.create(
            owner=self.owner, title="Public administration probe",
            summary="public summary", description="public description",
            status=IdeaStatus.PUBLISHED, visibility="public",
        )

    def test_support_role_can_view_accounts_without_contact_columns(self):
        group = Group.objects.get(name="مدیر پشتیبانی")
        self.staff.groups.add(group)
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:accounts_user_changelist"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.owner.email)
        self.assertNotContains(response, self.owner.phone_number or "phone_number")
        self.assertNotContains(response, "roles")

    def test_content_role_cannot_open_private_idea_by_direct_admin_url(self):
        group = Group.objects.get(name="مدیر محتوا")
        self.staff.groups.add(group)
        self.client.force_login(self.staff)
        public_response = self.client.get(
            reverse("admin:ideas_idea_change", args=[self.public_idea.pk])
        )
        private_response = self.client.get(
            reverse("admin:ideas_idea_change", args=[self.private_idea.pk])
        )
        self.assertEqual(public_response.status_code, 200)
        self.assertIn(private_response.status_code, (302, 404))

    def test_private_user_activity_models_are_not_registered_in_admin(self):
        self.assertFalse(admin.site.is_registered(IdeaBookmark))
        self.assertFalse(admin.site.is_registered(TeamInvitation))
        self.assertFalse(admin.site.is_registered(TeamMembership))
        self.assertFalse(admin.site.is_registered(ServiceRequest))
        self.assertFalse(admin.site.is_registered(Notification))

    def test_workspace_records_are_superuser_only(self):
        group = Group.objects.get(name="مدیر محتوا")
        self.staff.groups.add(group)
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:workspace_task_changelist"))
        self.assertIn(response.status_code, (302, 403))

    def test_investment_manager_can_review_proposals_read_only(self):
        from apps.investments.models import InvestmentProposal
        group = Group.objects.get(name="مدیر سرمایه‌گذاری")
        self.staff.groups.add(group)
        proposal = InvestmentProposal.objects.create(
            idea=self.private_idea, proposer=self.owner, amount=250000,
            terms="شرایط محرمانه پیشنهاد سرمایه‌گذاری",
        )
        self.client.force_login(self.staff)
        response = self.client.get(
            reverse("admin:investments_investmentproposal_change", args=[proposal.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "شرایط محرمانه پیشنهاد سرمایه‌گذاری")
        from django.test import RequestFactory
        request = RequestFactory().get("/admin/")
        request.user = self.staff
        self.assertFalse(admin.site._registry[InvestmentProposal].has_change_permission(request, proposal))

    def test_marketplace_role_can_view_products_but_not_order_shipping_data(self):
        group = Group.objects.get(name="مدیر بازارگاه")
        self.staff.groups.add(group)
        seller = SellerProfile.objects.create(user=self.owner, store_name="فروشگاه آزمایشی", is_active=True)
        Product.objects.create(
            seller=seller, title="محصول آزمایشی", description="شرح",
            category="عمومی", price_amount=1000, stock_quantity=2,
            status=Product.Status.ACTIVE,
        )
        order = Order.objects.create(
            buyer=self.owner, total_amount=1000, currency="IRR",
            shipping_name="نام محرمانه خریدار",
            shipping_phone="09121112233",
            shipping_address="نشانی محرمانه خریدار",
        )
        self.client.force_login(self.staff)
        products = self.client.get(reverse("admin:marketplace_product_changelist"))
        order_detail = self.client.get(reverse("admin:marketplace_order_change", args=[order.pk]))
        self.assertEqual(products.status_code, 200)
        self.assertEqual(order_detail.status_code, 200)
        self.assertNotContains(order_detail, "نام محرمانه خریدار")
        self.assertNotContains(order_detail, "09121112233")
        self.assertNotContains(order_detail, "نشانی محرمانه خریدار")
