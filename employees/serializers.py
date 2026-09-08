from rest_framework import serializers

from .models import Attendance, Department, Designation, Employee, LeavePolicy, PerformanceReview

# NOTE: Payroll and BankDetail deliberately have NO serializer exposed via
# the cached read endpoints in this project (Task 6). If/when a payroll API
# is added, it must be served by a dedicated, non-cached view.


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code"]


class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        fields = ["id", "title", "level"]


class LeavePolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = LeavePolicy
        fields = ["id", "name", "annual_leave_days", "sick_leave_days", "effective_from"]


class EmployeeSerializer(serializers.ModelSerializer):
    department = serializers.CharField(source="department.name", read_only=True)
    designation = serializers.CharField(source="designation.title", read_only=True)

    class Meta:
        model = Employee
        fields = ["id", "first_name", "last_name", "department", "designation", "date_joined", "is_active"]


class AttendanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attendance
        fields = ["id", "employee", "date", "check_in", "check_out", "status"]


class PerformanceReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = PerformanceReview
        fields = ["id", "employee", "cycle", "rating"]
