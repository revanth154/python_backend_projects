from django.core.cache import cache
from django.db.models import Avg, Count, Sum
from departments.models import Department
from payroll.models import Payroll

class ReportService:
    @staticmethod
    def get_department_stats():
        cache_key = 'department_stats'      
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        # Fetch department summary: name, headcount, average salary
        # Caches results for 30 minutes (1800 seconds)
        stats = list(Department.objects.annotate(
            total_employees=Count('employee'),
            average_salary=Avg('employee__salary')
        ).values('id', 'name', 'total_employees', 'average_salary'))
        
        # Ensure average salary has a fallback value of 0.0
        for item in stats:
            if item['average_salary'] is None:
                item['average_salary'] = 0.0

        cache.set(cache_key, stats, timeout=1800)
        return stats

    @staticmethod
    def get_payroll_summary():
        cache_key = 'payroll_summary'
        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        # Fetch monthly payroll aggregates
        # Caches results for 10 minutes (600 seconds)
        summary = list(Payroll.objects.values('month').annotate(
            employees_paid=Count('id'),
            total_paid=Sum('net_salary')
        ).order_by('-month'))

        # Ensure total_paid has a fallback of 0.0
        for item in summary:
            if item['total_paid'] is None:
                item['total_paid'] = 0.0

        cache.set(cache_key, summary, timeout=600)
        return summary
