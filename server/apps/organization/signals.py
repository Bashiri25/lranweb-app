from django.contrib.auth.models import Group, Permission
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def create_organization_management_groups(sender, **kwargs):
    if sender.label != "organization":
        return

    group_permissions = {
        "مدیر پشتیبانی": {
            "view_user", "view_order",
        },
        "مدیر محتوا": {
            "view_idea", "add_idea", "change_idea",
            "view_team", "add_team", "change_team",
            "view_expertprofile", "add_expertprofile", "change_expertprofile",
            "view_servicelisting", "add_servicelisting", "change_servicelisting",
            "view_agreementtemplate", "add_agreementtemplate", "change_agreementtemplate",
        },
        "مدیر بازارگاه": {
            "view_sellerprofile", "add_sellerprofile", "change_sellerprofile",
            "view_product", "add_product", "change_product",
            "view_order", "view_orderitem", "view_paymenttransaction",
        },
        "مدیر سرمایه‌گذاری": {
            "view_idea", "view_investmentcampaign",
            "add_investmentcampaign", "change_investmentcampaign",
        },
        "مدیر منابع انسانی مجموعه": {
            "view_organization", "view_organizationmember",
            "add_organizationmember", "change_organizationmember",
        },
        "مدیر مالی مجموعه": {
            "view_organization", "view_organizationmember",
            "view_equityshare", "add_equityshare", "change_equityshare",
            "view_profitsharerule", "add_profitsharerule", "change_profitsharerule",
            "view_compensation", "add_compensation", "change_compensation",
            "view_internalserviceusage", "add_internalserviceusage", "change_internalserviceusage",
            "view_organizationfinancialentry", "add_organizationfinancialentry",
            "change_organizationfinancialentry", "view_organizationauditevent",
        },
        "ناظر مجموعه": {
            "view_organization", "view_organizationmember",
            "view_equityshare", "view_profitsharerule", "view_compensation",
            "view_internalserviceusage", "view_organizationfinancialentry",
            "view_organizationauditevent",
        },
    }

    for group_name, codenames in group_permissions.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        permissions = Permission.objects.filter(
            content_type__app_label="organization",
            codename__in=codenames,
        )
        group.permissions.set(permissions)
