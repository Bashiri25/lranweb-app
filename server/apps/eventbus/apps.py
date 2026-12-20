from importlib import import_module

from django.apps import AppConfig


class EventBusConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.eventbus"
    verbose_name = "رویدادهای داخلی و صف پردازش"

    def ready(self):
        # Import only this trusted, application-owned module to register handlers.
        import_module("apps.eventbus.handlers")
