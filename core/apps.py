from django.apps import AppConfig


class CoreConfig(AppConfig):
    """
    Reliability/error-handling core app for the HRMS project.

    Add "core" to INSTALLED_APPS in the host project's settings.py.
    """
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"
    verbose_name = "HRMS Reliability Core"
