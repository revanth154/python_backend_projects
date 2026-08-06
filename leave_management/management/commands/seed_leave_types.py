from django.core.management.base import BaseCommand

from leave_management.models import LeaveType

DEFAULT_LEAVE_TYPES = [
    {'name': 'Casual Leave', 'code': 'CL', 'annual_quota': 12, 'is_paid': True},
    {'name': 'Sick Leave', 'code': 'SL', 'annual_quota': 10, 'is_paid': True},
    {'name': 'Earned Leave', 'code': 'EL', 'annual_quota': 15, 'is_paid': True},
    {'name': 'Work From Home', 'code': 'WFH', 'annual_quota': 24, 'is_paid': True},
    {'name': 'Maternity Leave', 'code': 'ML', 'annual_quota': 182, 'is_paid': True},
    {'name': 'Paternity Leave', 'code': 'PL', 'annual_quota': 15, 'is_paid': True},
    {'name': 'Compensatory Off', 'code': 'COMP', 'annual_quota': 5, 'is_paid': True},
]


class Command(BaseCommand):
    help = 'Seed the default set of LeaveType records described in the spec.'

    def handle(self, *args, **options):
        created_count = 0
        for entry in DEFAULT_LEAVE_TYPES:
            _, created = LeaveType.objects.get_or_create(code=entry['code'], defaults=entry)
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(
            f'Seeded leave types. {created_count} created, '
            f'{len(DEFAULT_LEAVE_TYPES) - created_count} already existed.'
        ))
