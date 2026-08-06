from django.db.models.signals import post_save
from django.dispatch import receiver

from employees.models import Employee
from leave_management.services import LeaveService


@receiver(post_save, sender=Employee)
def create_leave_balance(sender, instance, created, **kwargs):
    if created:
        LeaveService.initialize_leave_balance(instance)