from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import (
    Organization, OrganizationMember, EquityShare, ProfitShareRule,
    InternalServiceUsage,
)

User = get_user_model()


class OrganizationManagementTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="org-owner", password="Strong-Password-928!")
        self.partner = User.objects.create_user(username="org-partner", password="Strong-Password-928!")
        self.organization = Organization.objects.create(name="ایده‌آفرین", slug="ideafarin")
        self.owner_member = OrganizationMember.objects.create(
            organization=self.organization, user=self.owner,
            member_type=OrganizationMember.MemberType.FOUNDER, position="مؤسس",
        )
        self.partner_member = OrganizationMember.objects.create(
            organization=self.organization, user=self.partner,
            member_type=OrganizationMember.MemberType.FOUNDER, position="مؤسس",
        )

    def test_founders_have_no_implicit_equity(self):
        self.assertEqual(EquityShare.objects.filter(organization=self.organization).count(), 0)

    def test_equity_is_separate_from_profit_share(self):
        EquityShare.objects.create(
            organization=self.organization, member=self.owner_member,
            percentage=Decimal("60.00"), effective_from="2026-01-01",
            recorded_by=self.owner,
        )
        ProfitShareRule.objects.create(
            organization=self.organization, member=self.partner_member,
            scope=ProfitShareRule.Scope.PROJECT, project_code="PROJECT-1",
            percentage=Decimal("25.00"), effective_from="2026-01-01",
            recorded_by=self.owner,
        )
        self.assertEqual(self.owner_member.equity_shares.get().percentage, Decimal("60.00"))
        self.assertEqual(self.partner_member.profit_share_rules.get().percentage, Decimal("25.00"))

    def test_equity_total_cannot_exceed_100_percent_on_same_date(self):
        EquityShare.objects.create(
            organization=self.organization, member=self.owner_member,
            percentage=Decimal("70.00"), effective_from="2026-01-01",
            recorded_by=self.owner,
        )
        item = EquityShare(
            organization=self.organization, member=self.partner_member,
            percentage=Decimal("40.00"), effective_from="2026-01-01",
            recorded_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_equity_validation_checks_future_overlapping_periods(self):
        EquityShare.objects.create(
            organization=self.organization, member=self.owner_member,
            percentage=Decimal("50.00"), effective_from="2026-06-01",
            recorded_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            EquityShare.objects.create(
                organization=self.organization, member=self.partner_member,
                percentage=Decimal("60.00"), effective_from="2026-01-01",
                effective_to="2026-12-31", recorded_by=self.owner,
            )

    def test_profit_share_total_cannot_exceed_100_percent_for_same_scope(self):
        ProfitShareRule.objects.create(
            organization=self.organization, member=self.owner_member,
            scope=ProfitShareRule.Scope.ORGANIZATION, percentage=Decimal("70.00"),
            effective_from="2026-01-01", recorded_by=self.owner,
        )
        item = ProfitShareRule(
            organization=self.organization, member=self.partner_member,
            scope=ProfitShareRule.Scope.ORGANIZATION, percentage=Decimal("40.00"),
            effective_from="2026-01-01", recorded_by=self.owner,
        )
        with self.assertRaises(ValidationError):
            item.full_clean()

    def test_internal_free_usage_is_not_recorded_as_cash_revenue(self):
        usage = InternalServiceUsage.objects.create(
            organization=self.organization, beneficiary=self.owner,
            recorded_by=self.owner, service_code="ai_assistant",
            retail_value=100000, internal_cost=20000, charged_amount=0,
            charge_type=InternalServiceUsage.ChargeType.INCLUDED,
        )
        self.assertEqual(usage.charged_amount, 0)
        self.assertEqual(usage.internal_cost, 20000)

    def test_membership_is_unique_per_organization_and_user(self):
        with self.assertRaises(Exception):
            OrganizationMember.objects.create(
                organization=self.organization, user=self.owner,
            )


class OrganizationAdminPrivacyTests(TestCase):
    def setUp(self):
        from django.urls import reverse
        self.staff = User.objects.create_user(
            username="org-staff", password="Strong-Password-928!", is_staff=True
        )
        self.superuser = User.objects.create_superuser(
            username="org-root", email="root@example.test",
            password="Strong-Password-928!",
        )
        self.client.force_login(self.staff)

    def test_staff_cannot_view_equity_or_financial_records(self):
        from django.urls import reverse
        equity_url = reverse("admin:organization_equityshare_changelist")
        financial_url = reverse("admin:organization_organizationfinancialentry_changelist")
        self.assertIn(self.client.get(equity_url).status_code, (302, 403))
        self.assertIn(self.client.get(financial_url).status_code, (302, 403))

    def test_superuser_can_view_equity_management(self):
        from django.urls import reverse
        self.client.force_login(self.superuser)
        response = self.client.get(reverse("admin:organization_equityshare_changelist"))
        self.assertEqual(response.status_code, 200)

    def test_finance_group_gets_finance_access_without_superuser_status(self):
        from django.contrib.auth.models import Group
        from django.urls import reverse
        Organization.objects.create(name="ایده‌آفرین", slug="finance-group-dashboard")
        finance_group = Group.objects.get(name="مدیر مالی مجموعه")
        self.staff.groups.add(finance_group)
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:organization_equityshare_changelist"))
        self.assertEqual(response.status_code, 200)
        dashboard = self.client.get(reverse("organization-dashboard"))
        self.assertEqual(dashboard.status_code, 200)
        self.assertContains(dashboard, "درآمد ثبت‌شده این ماه")

    def test_hr_group_can_manage_members_but_not_finance(self):
        from django.contrib.auth.models import Group
        from django.urls import reverse
        hr_group = Group.objects.get(name="مدیر منابع انسانی مجموعه")
        self.staff.groups.add(hr_group)
        self.client.force_login(self.staff)
        members = self.client.get(reverse("admin:organization_organizationmember_changelist"))
        equity = self.client.get(reverse("admin:organization_equityshare_changelist"))
        self.assertEqual(members.status_code, 200)
        self.assertIn(equity.status_code, (302, 403))


class OrganizationDashboardTests(TestCase):
    def setUp(self):
        from django.urls import reverse
        self.owner = User.objects.create_superuser(
            username="dashboard-root", email="dashboard@example.test",
            password="Strong-Password-928!",
        )
        self.staff = User.objects.create_user(
            username="dashboard-staff", password="Strong-Password-928!", is_staff=True
        )
        self.organization = Organization.objects.create(name="ایده‌آفرین", slug="dashboard-ideafarin")
        self.dashboard_url = reverse("organization-dashboard")

    def test_dashboard_is_available_to_superuser(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "مرکز مدیریت مجموعه")
        self.assertContains(response, "هنوز سهم مالکیتی ثبت نشده است")

    def test_dashboard_is_not_available_to_regular_staff(self):
        self.client.force_login(self.staff)
        response = self.client.get(self.dashboard_url)
        self.assertIn(response.status_code, (302, 403))

    def test_staff_with_dashboard_permission_sees_only_operational_summary(self):
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from django.urls import reverse
        content_type = ContentType.objects.get_for_model(Organization)
        permission = Permission.objects.get(content_type=content_type, codename="view_organization")
        self.staff.user_permissions.add(permission)
        self.client.force_login(self.staff)
        response = self.client.get(self.dashboard_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "اعضای مجموعه")
        self.assertNotContains(response, "سهام مالکیت معتبر")
        self.assertNotContains(response, "درآمد ثبت‌شده این ماه")


class InternalServiceUsageRecorderTests(TestCase):
    def setUp(self):
        self.member = User.objects.create_user(username="internal-service-member", password="Strong-Password-928!")
        self.outsider = User.objects.create_user(username="external-service-user", password="Strong-Password-928!")
        self.organization = Organization.objects.create(name="ایده‌آفرین", slug="internal-usage-test")
        OrganizationMember.objects.create(
            organization=self.organization, user=self.member,
            member_type=OrganizationMember.MemberType.FOUNDER,
        )

    def test_records_usage_for_active_internal_member_without_inventing_cost(self):
        from .services import record_internal_service_usage
        rows = record_internal_service_usage(
            beneficiary=self.member,
            service_code="ai.idea_analysis",
            description="استفاده داخلی از تحلیل ایده",
            reference="usage-reference-001",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].beneficiary_id, self.member.id)
        self.assertIsNone(rows[0].internal_cost)
        self.assertIsNone(rows[0].retail_value)
        self.assertEqual(rows[0].charged_amount, 0)

    def test_does_not_create_internal_usage_for_non_member(self):
        from .services import record_internal_service_usage
        rows = record_internal_service_usage(
            beneficiary=self.outsider,
            service_code="ai.idea_analysis",
        )
        self.assertEqual(rows, [])

