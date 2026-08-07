from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

class CustomPagination(PageNumberPagination):
    page_size_query_param = 'page_size'
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            "count": self.page.paginator.count,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "page": self.page.number,
            "per_page": self.page.paginator.per_page,
            "results": data
        })

class EmployeePagination(CustomPagination):
    page_size = 20

class DepartmentPagination(CustomPagination):
    page_size = 10

class AuditLogPagination(CustomPagination):
    page_size = 50

# Maintain the original class name for backward compatibility if referenced
class StandardResultsSetPagination(EmployeePagination):
    pass
