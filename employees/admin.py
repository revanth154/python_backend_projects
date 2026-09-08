from django.contrib import admin

from .models import (
    Attendance,
    BankDetail,
    Department,
    Designation,
    Employee,
    LeavePolicy,
    LeaveRequest,
    Payroll,
    PerformanceReview,
)

admin.site.register(Department)
admin.site.register(Designation)
admin.site.register(LeavePolicy)
admin.site.register(Employee)
admin.site.register(LeaveRequest)
admin.site.register(Attendance)
admin.site.register(PerformanceReview)
admin.site.register(Payroll)
admin.site.register(BankDetail)
