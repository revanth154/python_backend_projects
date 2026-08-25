"""
Employee serializers.

BEFORE: `EmployeeCreateSerializer.create()` directly created Payroll and
LeaveBalance rows and called an email-sending function inline — meaning
business logic lived in the serialization layer and was untestable without
spinning up the full DRF request cycle.

AFTER: serializers only validate shape/types and hand a clean dict to the
service layer. `create()`/`update()` delegate entirely.
"""
from rest_framework import serializers
from .models import Employee, Department, Designation


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code"]


class DesignationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Designation
        fields = ["id", "title", "department"]


class EmployeeReadSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    designation = DesignationSerializer(read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "employee_code", "full_name", "department", "designation",
            "manager", "date_joined", "status", "base_salary",
        ]
        read_only_fields = fields


class EmployeeCreateSerializer(serializers.Serializer):
    """Plain Serializer (not ModelSerializer) — the write path doesn't map
    1:1 onto the model because onboarding also needs user-account fields
    and triggers side effects the service layer owns."""
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    department_id = serializers.IntegerField()
    designation_id = serializers.IntegerField()
    manager_id = serializers.IntegerField(required=False, allow_null=True)
    date_joined = serializers.DateField()
    base_salary = serializers.DecimalField(max_digits=12, decimal_places=2)

    # NOTE: no cross-field / cross-table business validation here
    # (e.g. "designation belongs to department", "salary within band") —
    # that lives in employee/validators/employee_validators.py and is
    # invoked by the service, so the same rule applies whether the call
    # comes from this API, an admin action, or a bulk-import script.
