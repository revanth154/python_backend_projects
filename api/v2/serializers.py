import datetime
from rest_framework import serializers
from employees.models import Employee, Skill, EmployeeProfile
from departments.models import Department
from api.validators import (
    validate_employee_id, 
    validate_phone_digits, 
    validate_salary_not_negative, 
    validate_joining_date_not_in_future
)

class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'name', 'description']
        extra_kwargs = {
            'name': {'validators': []}  # Bypass unique validator for get_or_create lookup
        }


class EmployeeProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmployeeProfile
        fields = ['id', 'address', 'birth_date', 'emergency_contact']


# Nested serializer for department info in EmployeeSerializerV2
class NestedDepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ['id', 'name']


class EmployeeSerializerV2(serializers.ModelSerializer):
    department = NestedDepartmentSerializer(read_only=True)
    department_id = serializers.IntegerField(write_only=True, required=False)
    profile = EmployeeProfileSerializer(required=False, allow_null=True)
    skills = SkillSerializer(many=True, required=False)
    
    # Custom fields with validators
    employee_id = serializers.CharField(validators=[validate_employee_id])
    phone = serializers.CharField(validators=[validate_phone_digits])
    salary = serializers.DecimalField(max_digits=10, decimal_places=2, validators=[validate_salary_not_negative])
    joining_date = serializers.DateField(validators=[validate_joining_date_not_in_future])
    
    # Computed fields
    full_name = serializers.SerializerMethodField()
    annual_salary = serializers.SerializerMethodField()
    experience_years = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            'id', 'employee_id', 'first_name', 'last_name', 'full_name', 'email', 'phone',
            'designation', 'department', 'department_id', 'status', 'is_active', 'salary', 'annual_salary',
            'joining_date', 'experience_years', 'profile_image', 'profile', 'skills'
        ]

    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

    def get_annual_salary(self, obj):
        if obj.salary is not None:
            return float(obj.salary) * 12
        return 0.0

    def get_experience_years(self, obj):
        if obj.joining_date:
            days = (datetime.date.today() - obj.joining_date).days
            return max(0, days // 365)
        return 0

    def get_is_active(self, obj):
        return obj.status == 'active'

    def validate_email(self, value):
        qs = Employee.objects.filter(email__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Email must be unique.")
        return value

    def create(self, validated_data):
        dept_id = validated_data.pop('department_id', None)
        profile_data = validated_data.pop('profile', None)
        skills_data = validated_data.pop('skills', [])

        if dept_id:
            validated_data['department_id'] = dept_id

        employee = super().create(validated_data)

        if profile_data:
            # Use update_or_create to prevent duplicate key errors since the post_save signal
            # might have already auto-created a blank EmployeeProfile.
            EmployeeProfile.objects.update_or_create(
                employee=employee,
                defaults=profile_data
            )

        if skills_data:
            skills_objs = []
            for skill_item in skills_data:
                name = skill_item.get('name')
                if name:
                    skill_obj, _ = Skill.objects.get_or_create(
                        name=name,
                        defaults={'description': skill_item.get('description')}
                    )
                    skills_objs.append(skill_obj)
            employee.skills.set(skills_objs)

        return employee

    def update(self, instance, validated_data):
        dept_id = validated_data.pop('department_id', None)
        profile_data = validated_data.pop('profile', None)
        skills_data = validated_data.pop('skills', None)

        if dept_id:
            instance.department_id = dept_id

        employee = super().update(instance, validated_data)

        if profile_data is not None:
            if profile_data:
                EmployeeProfile.objects.update_or_create(
                    employee=employee,
                    defaults=profile_data
                )
            else:
                EmployeeProfile.objects.filter(employee=employee).delete()

        if skills_data is not None:
            skills_objs = []
            for skill_item in skills_data:
                name = skill_item.get('name')
                if name:
                    skill_obj, _ = Skill.objects.get_or_create(
                        name=name,
                        defaults={'description': skill_item.get('description')}
                    )
                    skills_objs.append(skill_obj)
            employee.skills.set(skills_objs)

        return employee


class NestedEmployeeSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = ['id', 'name']

    def get_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()


class DepartmentSerializerV2(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True, default=0)
    average_salary = serializers.FloatField(read_only=True, default=0.0)
    highest_salary = serializers.FloatField(read_only=True, default=0.0)
    lowest_salary = serializers.FloatField(read_only=True, default=0.0)
    employees = NestedEmployeeSerializer(source='employee_set', many=True, read_only=True)

    class Meta:
        model = Department
        fields = [
            'id', 'name', 'description', 'employee_count', 'average_salary',
            'highest_salary', 'lowest_salary', 'employees'
        ]
