from django.apps import AppConfig


class EmployeesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "employees"

    def ready(self):
        # Register signal handlers for cache invalidation (Task 3).
        import employees.signals  # noqa: F401
