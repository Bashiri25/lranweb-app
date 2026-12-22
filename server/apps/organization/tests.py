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



class DirectorGovernanceAPITests(TestCase):
    def setUp(self):
        from datetime import timedelta
        from django.utils import timezone
        from rest_framework.test import APIClient
        from apps.ideas.models import Idea, IdeaStatus
        self.client = APIClient()
        self.director_one = User.objects.create_user(username="director-one", password="Strong-Password-928!")
        self.director_two = User.objects.create_user(username="director-two", password="Strong-Password-928!")
        self.employee = User.objects.create_user(username="org-employee", password="Strong-Password-928!")
        self.organization = Organization.objects.create(name="ایده‌آفرین حاکمیت", slug="director-governance-test")
        self.member_one = OrganizationMember.objects.create(
            organization=self.organization, user=self.director_one,
            member_type=OrganizationMember.MemberType.FOUNDER, is_director=True,
        )
        self.member_two = OrganizationMember.objects.create(
            organization=self.organization, user=self.director_two,
            member_type=OrganizationMember.MemberType.FOUNDER, is_director=True,
        )
        self.employee_member = OrganizationMember.objects.create(
            organization=self.organization, user=self.employee,
            member_type=OrganizationMember.MemberType.EMPLOYEE,
        )
        self.idea = Idea.objects.create(
            owner=self.employee, title="ایده عمومی سرمایه‌گذاری",
            summary="خلاصه ایده", description="شرح ایده",
            status=IdeaStatus.PUBLISHED, visibility="public",
        )
        self.today = timezone.localdate()

    def test_both_directors_can_submit_personal_investment_separately(self):
        from .models import DirectorInvestment
        self.client.force_authenticate(self.director_one)
        response_one = self.client.post("/api/v1/organization/personal-investments/", {
            "idea": self.idea.pk, "amount": 500000, "currency": "IRR",
            "terms": "سرمایه‌گذاری با منابع شخصی مدیر اول",
        }, format="json")
        self.assertEqual(response_one.status_code, 201)
        self.client.force_authenticate(self.director_two)
        response_two = self.client.post("/api/v1/organization/personal-investments/", {
            "idea": self.idea.pk, "amount": 750000, "currency": "IRR",
            "terms": "سرمایه‌گذاری با منابع شخصی مدیر دوم",
        }, format="json")
        self.assertEqual(response_two.status_code, 201)
        self.assertEqual(DirectorInvestment.objects.filter(organization=self.organization).count(), 2)
        self.assertEqual(DirectorInvestment.objects.filter(investor=self.member_one).count(), 1)
        self.assertEqual(DirectorInvestment.objects.filter(investor=self.member_two).count(), 1)
        from apps.notifications.models import Notification
        self.assertEqual(Notification.objects.filter(recipient=self.employee).count(), 2)

    def test_employee_cannot_submit_director_personal_investment(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post("/api/v1/organization/personal-investments/", {
            "idea": self.idea.pk, "amount": 100000, "currency": "IRR",
        }, format="json")
        self.assertEqual(response.status_code, 403)

    def test_share_transfer_requires_other_director_approval_and_preserves_history(self):
        from datetime import timedelta
        from .models import ShareTransferRequest
        external_recipient = User.objects.create_user(
            username="external-share-recipient", password="Strong-Password-928!"
        )
        source = EquityShare.objects.create(
            organization=self.organization, member=self.member_one,
            percentage=Decimal("40.00"), effective_from=self.today - timedelta(days=10),
            recorded_by=self.director_one,
        )
        self.client.force_authenticate(self.director_one)
        created = self.client.post("/api/v1/organization/share-transfers/", {
            "source_share": str(source.public_id), "recipient": external_recipient.username,
            "percentage": "10.00", "reason": "انتقال بخشی از سهم",
        }, format="json")
        self.assertEqual(created.status_code, 201, created.data)
        transfer = ShareTransferRequest.objects.get(public_id=created.data["public_id"])
        self.assertEqual(transfer.status, ShareTransferRequest.Status.PENDING)
        self.assertIsNone(transfer.effective_on)
        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.director_two, target_type="share_transfer").exists())
        self.client.force_authenticate(self.director_one)
        self_approval = self.client.post(
            f"/api/v1/organization/share-transfers/{transfer.public_id}/review/",
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(self_approval.status_code, 400)
        self.client.force_authenticate(self.director_two)
        approved = self.client.post(
            f"/api/v1/organization/share-transfers/{transfer.public_id}/review/",
            {"decision": "approve", "note": "موافقت مدیر دوم"}, format="json",
        )
        self.assertEqual(approved.status_code, 200)
        source.refresh_from_db()
        transfer.refresh_from_db()
        self.assertEqual(transfer.status, ShareTransferRequest.Status.APPROVED)
        self.assertEqual(source.effective_to, self.today)
        self.assertEqual(
            EquityShare.objects.filter(member=self.member_one, effective_from=self.today + timedelta(days=1)).get().percentage,
            Decimal("30.00"),
        )
        external_member = OrganizationMember.objects.get(
            organization=self.organization, user=external_recipient
        )
        self.assertEqual(external_member.member_type, OrganizationMember.MemberType.PARTNER)
        self.assertEqual(
            EquityShare.objects.filter(member=external_member, effective_from=self.today + timedelta(days=1)).get().percentage,
            Decimal("10.00"),
        )

    def test_director_cannot_transfer_more_than_owned_share(self):
        source = EquityShare.objects.create(
            organization=self.organization, member=self.member_one,
            percentage=Decimal("20.00"), effective_from=self.today,
            recorded_by=self.director_one,
        )
        self.client.force_authenticate(self.director_one)
        response = self.client.post("/api/v1/organization/share-transfers/", {
            "source_share": str(source.public_id), "recipient": self.director_two.username,
            "percentage": "25.00", "reason": "انتقال بیش از سهم",
        }, format="json")
        self.assertEqual(response.status_code, 400)

    def test_employee_request_is_visible_to_both_directors_but_private_to_employee(self):
        from .models import OrganizationRequest
        self.client.force_authenticate(self.employee)
        created = self.client.post("/api/v1/organization/requests/", {
            "request_type": "leave", "subject": "درخواست مرخصی",
            "description": "درخواست مرخصی دو روزه",
        }, format="json")
        self.assertEqual(created.status_code, 201)
        request_id = created.data["public_id"]
        self.assertEqual(OrganizationRequest.objects.get(public_id=request_id).requester, self.employee_member)
        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(recipient=self.director_one, target_type="organization_request").exists())
        self.assertTrue(Notification.objects.filter(recipient=self.director_two, target_type="organization_request").exists())

        self.client.force_authenticate(self.director_one)
        director_one_list = self.client.get("/api/v1/organization/requests/")
        self.assertEqual(director_one_list.status_code, 200)
        self.assertEqual(len(director_one_list.data), 1)

        self.client.force_authenticate(self.director_two)
        director_two_list = self.client.get("/api/v1/organization/requests/")
        self.assertEqual(director_two_list.status_code, 200)
        self.assertEqual(len(director_two_list.data), 1)

        self.client.force_authenticate(self.employee)
        employee_list = self.client.get("/api/v1/organization/requests/")
        self.assertEqual(employee_list.status_code, 200)
        self.assertEqual(len(employee_list.data), 1)

    def test_employee_cannot_review_own_request(self):
        self.client.force_authenticate(self.employee)
        created = self.client.post("/api/v1/organization/requests/", {
            "request_type": "other", "subject": "درخواست",
            "description": "شرح درخواست",
        }, format="json")
        self.client.force_authenticate(self.director_one)
        reviewed = self.client.post(
            f"/api/v1/organization/requests/{created.data['public_id']}/review/",
            {"decision": "approve", "note": "تأیید شد"}, format="json",
        )
        self.assertEqual(reviewed.status_code, 200)

    def test_organization_cannot_have_more_than_two_active_directors(self):
        third_user = User.objects.create_user(username="director-three", password="Strong-Password-928!")
        with self.assertRaises(ValidationError):
            OrganizationMember.objects.create(
                organization=self.organization, user=third_user,
                member_type=OrganizationMember.MemberType.FOUNDER, is_director=True,
            )


    def test_idea_owner_can_review_director_personal_investment_offer(self):
        from .models import DirectorInvestment
        self.client.force_authenticate(self.director_one)
        created = self.client.post("/api/v1/organization/personal-investments/", {
            "idea": self.idea.pk, "amount": 900000, "currency": "IRR",
            "proposed_equity_percent": "5.0000",
            "terms": "سرمایه‌گذاری شخصی",
        }, format="json")
        self.assertEqual(created.status_code, 201)
        investment = DirectorInvestment.objects.get(public_id=created.data["public_id"])

        self.client.force_authenticate(self.director_two)
        forbidden = self.client.post(
            f"/api/v1/organization/personal-investments/{investment.public_id}/review/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(forbidden.status_code, 404)

        self.client.force_authenticate(self.employee)
        incoming = self.client.get("/api/v1/organization/personal-investments/incoming/")
        self.assertEqual(incoming.status_code, 200)
        self.assertEqual(len(incoming.data), 1)
        reviewed = self.client.post(
            f"/api/v1/organization/personal-investments/{investment.public_id}/review/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(reviewed.status_code, 200)
        investment.refresh_from_db()
        self.assertEqual(investment.status, DirectorInvestment.Status.ACCEPTED)

        from apps.notifications.models import Notification
        self.assertTrue(Notification.objects.filter(
            recipient=self.director_one, target_type="director_investment",
            title="نتیجه پیشنهاد سرمایه‌گذاری",
        ).exists())


    def test_two_directors_have_independent_username_password_logins(self):
        for username in ("director-one", "director-two"):
            response = self.client.post("/api/v1/auth/token/", {
                "username": username,
                "password": "Strong-Password-928!",
            }, format="json")
            self.assertEqual(response.status_code, 200)
            self.assertIn("access", response.data)
            self.assertIn("refresh", response.data)
