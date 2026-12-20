from django.apps import AppConfig


class EventBusConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.eventbus"
    verbose_name = "رویدادهای داخلی و صف پردازش"
