from typing import cast, Any
from rest_framework import viewsets, status, permissions, filters, serializers
from rest_framework.views import APIView
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend  # type: ignore[import-untyped]
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in, user_logged_out
from django.db import transaction, connection
from django.db.models import Avg

from accounts.models import User as CustomUser
from employees.models import Employee
from audit_logs.models import AuditLog
from departments.models import Department
from payroll.models import Payroll
from attendance.models import Attendance

from api.services.employee import EmployeeService
from api.services.department import DepartmentService
from api.services.user import UserService
from api.services.payroll import PayrollService
from api.services.attendance import AttendanceService
from services.dashboard_service import DashboardService

from api.v1.serializers import (
    DepartmentSerializer,
    EmployeeSerializer,
    UserSerializer,
    PayrollSerializer,
    AttendanceSerializer,
    ChangePasswordSerializer
)
# We will define AuditLogSerializer below in this file
from api.permissions import (
    EmployeeRBACPermission,
    DepartmentRBACPermission,
    UserRBACPermission,
    PayrollRBACPermission,
    AttendanceRBACPermission,
    AdminPermission
)
from accounts.permissions import IsAdmin, IsHR, IsManager
from accounts.views import EmployeeThrottle, ReportThrottle
from api.pagination import EmployeePagination, DepartmentPagination, AuditLogPagination
from api.filters import EmployeeFilter
from api.responses import SuccessResponse, ErrorResponse

User = get_user_model()

# ================= AUTH VIEWS =================

from rest_framework_simplejwt.views import TokenObtainPairView

class LoginView(TokenObtainPairView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            email = request.data.get('email')
            try:
                user = User.objects.get(email=email)
                user_logged_in.send(sender=user.__class__, request=request, user=user)
            except User.DoesNotExist:
                pass
        return response


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        from rest_framework_simplejwt.tokens import RefreshToken
        try:
            refresh_token = request.data.get("refresh")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception:
            pass
            
        user = request.user
        user_logged_out.send(sender=user.__class__, request=request, user=user)
        return SuccessResponse(message="Logged out successfully.")


class RefreshTokenView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        from rest_framework_simplejwt.views import TokenRefreshView
        return TokenRefreshView.as_view()(request._request, *args, **kwargs)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        return SuccessResponse(message="Password changed successfully.")


# ================= EMPLOYEE VIEWS =================

class EmployeeViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [EmployeeRBACPermission]
    throttle_classes = [EmployeeThrottle]
    pagination_class = EmployeePagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]  # type: ignore
    filterset_class = EmployeeFilter
    search_fields = ['employee_id', 'first_name', 'last_name', 'email', 'phone']
    ordering_fields = ['salary', 'joining_date', 'first_name', 'created_at']

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = EmployeeService()

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return self.service.repository.model.objects.none()
        
        user = cast(CustomUser, user)
        # Admins and HR see all employees
        if user.role in ['ADMIN', 'HR']:
            return self.service.get_all_employees().order_by('employee_id')
        
        # Managers and Employees see only their own records
        return self.service.repository.model.objects.filter(employee_id=user.employee_id).order_by('employee_id')

    def list(self, request, *args, **kwargs):
        user = cast(CustomUser, request.user)
        query_params = request.query_params.urlencode()
        cache_key = f"v1_employees_list_{user.id}_{user.role}_{query_params}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return SuccessResponse(data=cached_data, message="Employees fetched successfully (cached)")

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated_data = self.get_paginated_response(serializer.data).data
            cache.set(cache_key, paginated_data, 60 * 5)
            return SuccessResponse(data=paginated_data, message="Employees fetched successfully")

        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, 60 * 5)
        return SuccessResponse(data=serializer.data, message="Employees fetched successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="Employee details fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = self.service.create_employee(serializer.validated_data)
        cache.clear()
        
        # Note: We rely on the Employee post_save signal to send the welcome email Celery task.
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Employee Created Successfully (Welcome Email Queued)", status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = self.service.update_employee(instance.id, serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Employee Updated Successfully")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.service.delete_employee(instance.id)
        cache.clear()
        return SuccessResponse(message="Employee Deleted Successfully")

    @action(detail=False, methods=['post'], url_path='import')
    def import_excel(self, request):
        user = cast(CustomUser, request.user)
        if user.role not in ['ADMIN', 'HR']:
            return Response({"success": False, "message": "Permission Denied"}, status=403)
            
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({"success": False, "message": "No file uploaded"}, status=400)
            
        if not file_obj.name.lower().endswith(('.xlsx', '.xls')):
            return Response({"success": False, "message": "Invalid file format. Upload an Excel file."}, status=400)
            
        from reports.excel_export import import_employees_excel
        result = import_employees_excel(file_obj)
        return Response(result, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='export')
    def export_excel(self, request):
        user = cast(CustomUser, request.user)
        if user.role not in ['ADMIN', 'HR']:
            return Response({"success": False, "message": "Permission Denied"}, status=403)
            
        from reports.excel_export import export_employees_to_excel
        wb = export_employees_to_excel(self.get_queryset())
        
        import io
        from django.http import HttpResponse
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        
        response = HttpResponse(
            output.read(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response['Content-Disposition'] = 'attachment; filename="Employee_List.xlsx"'
        return response

    @action(detail=False, methods=['post'], url_path='import-csv')
    def import_csv(self, request):
        user = cast(CustomUser, request.user)
        if user.role not in ['ADMIN', 'HR']:
            return Response({"success": False, "message": "Permission Denied"}, status=403)
            
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({"success": False, "message": "No file uploaded"}, status=400)
            
        if not file_obj.name.lower().endswith('.csv'):
            return Response({"success": False, "message": "Invalid file format. Upload a CSV file."}, status=400)
            
        from reports.csv_handler import import_employees_csv
        result = import_employees_csv(file_obj)
        if "error" in result:
            return Response({"success": False, "message": result["error"]}, status=400)
        return Response(result, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], url_path='export-csv')
    def export_csv(self, request):
        user = cast(CustomUser, request.user)
        if user.role not in ['ADMIN', 'HR']:
            return Response({"success": False, "message": "Permission Denied"}, status=403)
            
        from reports.csv_handler import export_to_csv
        headers = ["Employee ID", "First Name", "Last Name", "Email", "Phone", "Department", "Designation", "Salary", "Joining Date"]
        def extract(emp):
            return [
                emp.employee_id, emp.first_name, emp.last_name, emp.email, emp.phone,
                emp.department.name, emp.designation, float(emp.salary), emp.joining_date
            ]
        return export_to_csv(self.get_queryset(), headers, "Employee_List.csv", extract)

    @action(detail=True, methods=['get'], url_path='profile-pdf')
    def profile_pdf(self, request, pk=None):
        employee = self.get_object()
        
        import tempfile
        from django.http import FileResponse
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            from reports.pdf_generator import generate_profile_pdf
            generate_profile_pdf(employee, tmp.name)
            tmp_name = tmp.name
            
        response = FileResponse(open(tmp_name, 'rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{employee.employee_id}_Profile.pdf"'
        return response

    @action(detail=True, methods=['get'], url_path='salary-slip-pdf')
    def salary_slip_pdf(self, request, pk=None):
        employee = self.get_object()
        month = request.query_params.get('month', 'June_2026')
        
        import tempfile
        from django.http import FileResponse
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            from reports.pdf_generator import generate_salary_slip_pdf
            generate_salary_slip_pdf(employee, month, tmp.name)
            tmp_name = tmp.name
            
        response = FileResponse(open(tmp_name, 'rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="SalarySlip_{month.replace(" ", "_")}.pdf"'
        return response

    @action(detail=True, methods=['get'], url_path='id-card-pdf')
    def id_card_pdf(self, request, pk=None):
        employee = self.get_object()
        
        from reports.qr_generator import generate_employee_verification_qr
        verify_url = request.build_absolute_uri(f"/api/v1/employees/{employee.employee_id}/verify/")
        qr_bytes = generate_employee_verification_qr(
            employee.employee_id,
            f"{employee.first_name} {employee.last_name}",
            employee.department.name,
            verify_url
        )
        
        import tempfile
        from django.http import FileResponse
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            from reports.pdf_generator import generate_id_card_pdf
            generate_id_card_pdf(employee, qr_bytes, tmp.name)
            tmp_name = tmp.name
            
        response = FileResponse(open(tmp_name, 'rb'), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="ID_{employee.employee_id}.pdf"'
        return response

    @action(detail=False, methods=['post'], url_path='import_bulk')
    def import_bulk(self, request):
        user = cast(CustomUser, request.user)
        if user.role not in ['ADMIN', 'HR']:
            return Response({"success": False, "message": "Permission Denied"}, status=403)
            
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response({"success": False, "message": "No file uploaded"}, status=400)
            
        name = file_obj.name.lower()
        if not (name.endswith('.csv') or name.endswith('.xlsx') or name.endswith('.xls')):
            return Response({"success": False, "message": "Invalid file format. Upload CSV or Excel file."}, status=400)
            
        import os
        from django.conf import settings
        temp_dir = os.path.join(settings.MEDIA_ROOT, 'temp')
        os.makedirs(temp_dir, exist_ok=True)
        
        file_path = os.path.join(temp_dir, file_obj.name)
        with open(file_path, 'wb+') as destination:
            for chunk in file_obj.chunks():
                destination.write(chunk)
                
        # Trigger bulk import Celery task
        from company_portal.tasks.payroll_tasks import bulk_employee_import_task
        task = getattr(bulk_employee_import_task, 'delay')(file_path, user.id)
        
        return SuccessResponse(
            data={"task_id": task.id},
            message="Bulk import started successfully",
            status=status.HTTP_202_ACCEPTED
        )

    # Bulk create endpoint
    @action(detail=False, methods=['post'], url_path='bulk-create')
    def bulk_create(self, request):
        data = request.data
        if not isinstance(data, list):
            return ErrorResponse(message="Expected a list of employee records.")
        
        serializers_list = []
        errors_list: list[Any] = []
        has_errors = False

        for index, item in enumerate(data):
            serializer = self.get_serializer(data=item)
            if serializer.is_valid():
                serializers_list.append(serializer)
                errors_list.append({})
            else:
                errors_list.append(serializer.errors)
                has_errors = True
        
        if has_errors:
            return ErrorResponse(errors=errors_list, message="Validation Failed")
        
        created_employees = []
        with transaction.atomic():
            for serializer in serializers_list:
                emp = self.service.create_employee(serializer.validated_data)
                created_employees.append(emp)
        
        cache.clear()
        out_serializer = self.get_serializer(created_employees, many=True)
        return SuccessResponse(data=out_serializer.data, message="Employees bulk created successfully", status=status.HTTP_201_CREATED)

    # Bulk update endpoint
    @action(detail=False, methods=['put', 'patch'], url_path='bulk-update')
    def bulk_update(self, request):
        data = request.data
        if not isinstance(data, list):
            return ErrorResponse(message="Expected a list of employee records to update.")
        
        errors_list: list[Any] = []
        has_errors = False
        updates_to_make = []

        for index, item in enumerate(data):
            emp_id = item.get('id')
            employee_id_val = item.get('employee_id')
            
            instance = None
            if emp_id:
                instance = Employee.objects.filter(id=emp_id).first()
            elif employee_id_val:
                instance = Employee.objects.filter(employee_id=employee_id_val).first()
                
            if not instance:
                errors_list.append({"non_field_errors": "Employee not found."})
                has_errors = True
                continue
                
            serializer = self.get_serializer(instance, data=item, partial=True)
            if serializer.is_valid():
                updates_to_make.append((instance, serializer.validated_data))
                errors_list.append({})
            else:
                errors_list.append(serializer.errors)
                has_errors = True

        if has_errors:
            return ErrorResponse(errors=errors_list, message="Validation Failed")
            
        updated_employees = []
        with transaction.atomic():
            for instance, validated_data in updates_to_make:
                updated_emp = self.service.update_employee(instance.id, validated_data)
                updated_employees.append(updated_emp)
                
        cache.clear()
        out_serializer = self.get_serializer(updated_employees, many=True)
        return SuccessResponse(data=out_serializer.data, message="Employees bulk updated successfully")

    # Bulk delete endpoint
    @action(detail=False, methods=['post', 'delete'], url_path='bulk-delete')
    def bulk_delete(self, request):
        ids = request.data
        if isinstance(ids, dict):
            ids = ids.get('ids', [])
        
        if not isinstance(ids, list):
            return ErrorResponse(message="Expected a list of employee IDs.")
            
        deleted_count = 0
        with transaction.atomic():
            for identifier in ids:
                instance = None
                if isinstance(identifier, int) or (isinstance(identifier, str) and identifier.isdigit()):
                    instance = Employee.objects.filter(id=identifier).first()
                else:
                    instance = Employee.objects.filter(employee_id=identifier).first()
                    
                if instance:
                    self.service.delete_employee(instance.id)
                    deleted_count += 1
                    
        cache.clear()
        return SuccessResponse(message=f"Successfully deleted {deleted_count} employees.")

    # Bulk JSON import production challenge
    @action(detail=False, methods=['post'], url_path='bulk-import')
    def bulk_import(self, request):
        data = request.data
        if not isinstance(data, list):
            return Response({"success": False, "message": "Expected a JSON list of employee records."}, status=400)
            
        total_records = len(data)
        created_count = 0
        failed_count = 0
        errors = []
        valid_serializers = []

        for item in data:
            emp_id = item.get('employee_id', 'Unknown')
            serializer = self.get_serializer(data=item)
            if serializer.is_valid():
                valid_serializers.append(serializer)
            else:
                failed_count += 1
                err_msgs = []
                for field, val in cast(dict, serializer.errors).items():
                    msg = val[0] if isinstance(val, list) else str(val)
                    err_msgs.append(f"{field}: {msg}")
                reason = "; ".join(err_msgs)
                errors.append({
                    "employee_id": emp_id,
                    "reason": reason
                })

        if valid_serializers:
            with transaction.atomic():
                for serializer in valid_serializers:
                    self.service.create_employee(serializer.validated_data)
                    created_count += 1
                    
        cache.clear()
        summary = {
            "total_records": total_records,
            "created": created_count,
            "failed": failed_count,
            "errors": errors
        }
        return Response(summary, status=status.HTTP_200_OK)


# ================= DEPARTMENT VIEWS =================

class DepartmentViewSet(viewsets.ModelViewSet):
    serializer_class = DepartmentSerializer
    permission_classes = [DepartmentRBACPermission]
    pagination_class = DepartmentPagination

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = DepartmentService()

    def get_queryset(self):
        return self.service.get_all_departments().order_by('name')

    def list(self, request, *args, **kwargs):
        user = request.user
        query_params = request.query_params.urlencode()
        cache_key = f"v1_departments_list_{user.id}_{user.role}_{query_params}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return SuccessResponse(data=cached_data, message="Departments fetched successfully (cached)")

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated_data = self.get_paginated_response(serializer.data).data
            cache.set(cache_key, paginated_data, 60 * 5)
            return SuccessResponse(data=paginated_data, message="Departments fetched successfully")

        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, 60 * 5)
        return SuccessResponse(data=serializer.data, message="Departments fetched successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="Department details fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = self.service.create_department(serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Department Created Successfully", status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = self.service.update_department(instance.id, serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Department Updated Successfully")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.service.delete_department(instance.id)
        cache.clear()
        return SuccessResponse(message="Department Deleted Successfully")


# ================= AUDIT LOG VIEWS =================

class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta:  # type: ignore
        model = AuditLog
        fields = ['id', 'user', 'user_email', 'action', 'module', 'timestamp', 'ip_address', 'details']


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [AdminPermission]
    pagination_class = AuditLogPagination

    def get_queryset(self):
        return AuditLog.objects.all().order_by('-timestamp')

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return SuccessResponse(data=self.get_paginated_response(serializer.data).data, message="Audit logs retrieved successfully")

        serializer = self.get_serializer(queryset, many=True)
        return SuccessResponse(data=serializer.data, message="Audit logs retrieved successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="Audit log detail retrieved successfully")


# ================= USER VIEWS =================

class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [UserRBACPermission]
    pagination_class = EmployeePagination # Default page size 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = UserService()

    def get_queryset(self):
        user = cast(CustomUser, self.request.user)
        if not user.is_authenticated:
            return self.service.repository.model.objects.none()
            
        if user.role in ['ADMIN', 'HR']:
            return self.service.get_all_users().order_by('id')
            
        return self.service.repository.model.objects.filter(id=user.id).order_by('id')

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return SuccessResponse(data=self.get_paginated_response(serializer.data).data, message="Users fetched successfully")

        serializer = self.get_serializer(queryset, many=True)
        return SuccessResponse(data=serializer.data, message="Users fetched successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="User details fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = self.service.create_user(serializer.validated_data)
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="User created successfully", status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = self.service.update_user(instance.id, serializer.validated_data)
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="User updated successfully")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.service.delete_user(instance.id)
        return SuccessResponse(message="User deleted successfully")

    @action(detail=False, methods=['get', 'put', 'patch'], permission_classes=[permissions.IsAuthenticated])  # type: ignore
    def profile(self, request):
        user = request.user
        if request.method == 'GET':
            serializer = self.get_serializer(user)
            return SuccessResponse(data=serializer.data, message="Profile fetched successfully")
        elif request.method in ['PUT', 'PATCH']:
            partial = (request.method == 'PATCH')
            serializer = self.get_serializer(user, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            obj = self.service.update_user(user.id, serializer.validated_data)
            out_serializer = self.get_serializer(obj)
            return SuccessResponse(data=out_serializer.data, message="Profile updated successfully")


# ================= PAYROLL VIEWS =================

class PayrollViewSet(viewsets.ModelViewSet):
    serializer_class = PayrollSerializer
    permission_classes = [PayrollRBACPermission]
    pagination_class = EmployeePagination # Default page size 20

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = PayrollService()

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return self.service.repository.model.objects.none()

        user = cast(CustomUser, user)
        if user.role in ['ADMIN', 'HR']:
            return self.service.get_all_payrolls().order_by('-month')

        return self.service.repository.model.objects.select_related('employee').filter(
            employee__employee_id=user.employee_id
        ).order_by('-month')

    def list(self, request, *args, **kwargs):
        user = cast(CustomUser, request.user)
        query_params = request.query_params.urlencode()
        cache_key = f"v1_payroll_list_{user.id}_{user.role}_{query_params}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return SuccessResponse(data=cached_data, message="Payroll records fetched successfully (cached)")

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated_data = self.get_paginated_response(serializer.data).data
            cache.set(cache_key, paginated_data, 60 * 5)
            return SuccessResponse(data=paginated_data, message="Payroll records fetched successfully")

        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, 60 * 5)
        return SuccessResponse(data=serializer.data, message="Payroll records fetched successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="Payroll details fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = self.service.create_payroll(serializer.validated_data)
        cache.clear()
        
        # Trigger salary PDF generation Celery task
        from company_portal.tasks.payroll_tasks import generate_salary_pdf
        getattr(generate_salary_pdf, 'delay')(obj.id)
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Payroll Created Successfully (PDF & Email Generation Queued)", status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = self.service.update_payroll(instance.id, serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Payroll Updated Successfully")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.service.delete_payroll(instance.id)
        cache.clear()
        return SuccessResponse(message="Payroll Deleted Successfully")


# ================= ATTENDANCE VIEWS =================

class AttendanceViewSet(viewsets.ModelViewSet):
    serializer_class = AttendanceSerializer
    permission_classes = [AttendanceRBACPermission]
    pagination_class = EmployeePagination

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = AttendanceService()

    def get_queryset(self):
        user = cast(CustomUser, self.request.user)
        if not user.is_authenticated:
            return self.service.repository.model.objects.none()

        if user.role in ['ADMIN', 'HR', 'MANAGER']:
            return self.service.get_all_attendances().order_by('-date')

        return self.service.repository.model.objects.select_related('employee').filter(
            employee__employee_id=user.employee_id
        ).order_by('-date')

    def list(self, request, *args, **kwargs):
        user = cast(CustomUser, request.user)
        query_params = request.query_params.urlencode()
        cache_key = f"v1_attendance_list_{user.id}_{user.role}_{query_params}"

        cached_data = cache.get(cache_key)
        if cached_data is not None:
            return SuccessResponse(data=cached_data, message="Attendance records fetched successfully (cached)")

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            paginated_data = self.get_paginated_response(serializer.data).data
            cache.set(cache_key, paginated_data, 60 * 5)
            return SuccessResponse(data=paginated_data, message="Attendance records fetched successfully")

        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, 60 * 5)
        return SuccessResponse(data=serializer.data, message="Attendance records fetched successfully")

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return SuccessResponse(data=serializer.data, message="Attendance details fetched successfully")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        obj = self.service.create_attendance(serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Attendance Created Successfully", status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        obj = self.service.update_attendance(instance.id, serializer.validated_data)
        cache.clear()
        
        out_serializer = self.get_serializer(obj)
        return SuccessResponse(data=out_serializer.data, message="Attendance Updated Successfully")

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        self.service.delete_attendance(instance.id)
        cache.clear()
        return SuccessResponse(message="Attendance Deleted Successfully")


# ================= REPORTS VIEWS =================

class RawSQLReportsView(APIView):
    permission_classes = [IsAdmin]
    throttle_classes = [ReportThrottle]

    def get(self, request, report_type=None):

        if report_type == 'top-salaries':
            query = """
                SELECT employee_id, first_name, last_name, salary, designation
                FROM employees_employee
                ORDER BY salary DESC
                LIMIT 10;
            """
            data = self.execute_query(query)
            return SuccessResponse(data=data, message="Top salary report generated successfully")

        elif report_type == 'department-summary':
            query = """
                SELECT d.name AS department_name, 
                       COUNT(e.id) AS total_employees,
                       COALESCE(AVG(e.salary), 0.0) AS average_salary
                FROM departments_department d
                LEFT JOIN employees_employee e ON e.department_id = d.id
                GROUP BY d.name;
            """
            data = self.execute_query(query)
            return SuccessResponse(data=data, message="Department summary report generated successfully")

        elif report_type == 'monthly-payroll':
            query = """
                SELECT month, 
                       COUNT(id) AS employees_paid, 
                       SUM(net_salary) AS total_paid
                FROM payroll_payroll
                GROUP BY month
                ORDER BY month DESC;
            """
            data = self.execute_query(query)
            return SuccessResponse(data=data, message="Monthly payroll report generated successfully")

        elif report_type == 'attendance-summary':
            query = """
                SELECT e.employee_id, e.first_name, e.last_name, 
                       a.date, a.status
                FROM employees_employee e
                INNER JOIN attendance_attendance a ON e.id = a.employee_id
                ORDER BY a.date DESC;
            """
            data = self.execute_query(query)
            return SuccessResponse(data=data, message="Attendance report generated successfully")

        else:
            return Response({
                "success": False,
                "message": "Invalid report type. Choose top-salaries, department-summary, monthly-payroll, or attendance-summary."
            }, status=400)

    def post(self, request, report_type=None):
            
        from company_portal.tasks.report_tasks import generate_attendance_report, generate_department_report
        
        if report_type == 'attendance-summary':
            month = request.data.get('month')
            task = getattr(generate_attendance_report, 'delay')(month)
            return SuccessResponse(
                data={"task_id": task.id},
                message="Attendance report generation queued successfully",
                status=202
            )
        elif report_type == 'department-summary':
            task = getattr(generate_department_report, 'delay')()
            return SuccessResponse(
                data={"task_id": task.id},
                message="Department summary report generation queued successfully",
                status=202
            )
        else:
            return Response({
                "success": False,
                "message": "Async PDF generation is only supported for 'attendance-summary' and 'department-summary'."
            }, status=400)

    def execute_query(self, query):
        with connection.cursor() as cursor:
            cursor.execute(query)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]


# ================= TASK STATUS VIEW =================

class TaskStatusView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, task_id):
        from celery.result import AsyncResult
        try:
            res = AsyncResult(task_id)
            status_str = res.status
            result = res.result
            if isinstance(result, Exception):
                result = str(result)
        except Exception:
            status_str = "PENDING"
            result = None
            
        return Response({
            "task_id": task_id,
            "status": status_str,
            "result": result
        })


# ================= DASHBOARD STATISTICS VIEW =================

class DashboardStatsView(APIView):
    permission_classes = [IsAdmin | IsHR | IsManager]

    def get(self, request):
        stats = DashboardService.get_admin_dashboard_data()
        avg_salary = Employee.objects.filter(status='active').aggregate(avg_salary=Avg('salary'))['avg_salary'] or 0.0
        
        data = {
            "total_employees": stats.get("total_employees", 0),
            "active_employees": stats.get("active_employees", 0),
            "department_count": stats.get("total_departments", 0),
            "new_joiners": stats.get("joined_this_month", 0),
            "average_salary": float(avg_salary)
        }
        
        fmt = request.query_params.get('format')
        if fmt == 'excel':
            import openpyxl  # type: ignore[import-untyped]
            from openpyxl.styles import Font, Alignment, PatternFill  # type: ignore[import-untyped]
            from openpyxl.worksheet.worksheet import Worksheet  # type: ignore[import-untyped]
            wb = openpyxl.Workbook()
            ws = cast(Worksheet, wb.active)
            ws.title = "Dashboard Statistics"
            
            ws.merge_cells("A1:B1")
            ws['A1'] = "HRMS Dashboard Summary"
            ws['A1'].font = Font(name='Segoe UI', size=16, bold=True, color='FFFFFF')
            ws['A1'].fill = PatternFill(start_color='1F4E78', end_color='1F4E78', fill_type='solid')
            ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
            ws.row_dimensions[1].height = 40
            
            ws.cell(row=2, column=1, value="Metric").font = Font(name='Segoe UI', size=11, bold=True)
            ws.cell(row=2, column=2, value="Value").font = Font(name='Segoe UI', size=11, bold=True)
            
            metrics = [
                ("Total Employees", data["total_employees"]),
                ("Active Employees", data["active_employees"]),
                ("Total Departments", data["department_count"]),
                ("New Joiners (This Month)", data["new_joiners"]),
                ("Average Salary (INR)", f"INR {data['average_salary']:,.2f}")
            ]
            for idx, (m, val) in enumerate(metrics, 3):
                ws.cell(row=idx, column=1, value=m).font = Font(name='Segoe UI', size=10)
                ws.cell(row=idx, column=2, value=val).font = Font(name='Segoe UI', size=10)
                ws.row_dimensions[idx].height = 20
                
            ws.column_dimensions['A'].width = 25
            ws.column_dimensions['B'].width = 20
            
            import io
            from django.http import HttpResponse
            output = io.BytesIO()
            wb.save(output)
            output.seek(0)
            response = HttpResponse(output.read(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
            response['Content-Disposition'] = 'attachment; filename="Dashboard_Stats.xlsx"'
            return response
            
        elif fmt == 'pdf':
            import tempfile
            from django.http import FileResponse
            from reportlab.lib.pagesizes import letter  # type: ignore[import-untyped]
            from reportlab.lib import colors  # type: ignore[import-untyped]
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle  # type: ignore[import-untyped]
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # type: ignore[import-untyped]
            from reportlab.lib.units import inch  # type: ignore[import-untyped]
            
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                doc = SimpleDocTemplate(tmp.name, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
                story: list[Any] = []
                styles = getSampleStyleSheet()
                
                title_style = ParagraphStyle(
                    'DashTitle',
                    parent=styles['Heading1'],
                    fontName='Helvetica-Bold',
                    fontSize=22,
                    textColor=colors.HexColor('#1F4E78'),
                    spaceAfter=20
                )
                label_style = ParagraphStyle('DashLabel', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10)
                val_style = ParagraphStyle('DashVal', parent=styles['Normal'], fontSize=10)
                
                story.append(Paragraph("HRMS DASHBOARD METRICS SUMMARY", title_style))
                story.append(Spacer(1, 10))
                
                tbl_data = [
                    [Paragraph("<b>Metric Name</b>", label_style), Paragraph("<b>Value</b>", label_style)],
                    [Paragraph("Total Employees", val_style), Paragraph(str(data["total_employees"]), val_style)],
                    [Paragraph("Active Employees", val_style), Paragraph(str(data["active_employees"]), val_style)],
                    [Paragraph("Total Departments", val_style), Paragraph(str(data["department_count"]), val_style)],
                    [Paragraph("New Joiners (This Month)", val_style), Paragraph(str(data["new_joiners"]), val_style)],
                    [Paragraph("Average Salary", val_style), Paragraph(f"INR {data['average_salary']:,.2f}", val_style)]
                ]
                t = Table(tbl_data, colWidths=[3.0*inch, 2.0*inch])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#2C3E50')),
                    ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                    ('ALIGN', (0,0), (-1,-1), 'LEFT'),
                    ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BDC3C7')),
                    ('TOPPADDING', (0,0), (-1,-1), 8),
                    ('BOTTOMPADDING', (0,0), (-1,-1), 8),
                ]))
                story.append(t)
                doc.build(story)
                tmp_name = tmp.name
                
            response = FileResponse(open(tmp_name, 'rb'), content_type='application/pdf')
            response['Content-Disposition'] = 'attachment; filename="Dashboard_Stats.pdf"'
            return response
            
        return SuccessResponse(data=data, message="Dashboard statistics retrieved successfully")


class EmployeeVerificationView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, employee_id):
        try:
            employee = Employee.objects.get(employee_id=employee_id)
            return Response({
                "verified": True,
                "employee_id": employee.employee_id,
                "name": f"{employee.first_name} {employee.last_name}",
                "department": employee.department.name,
                "designation": employee.designation,
                "status": employee.status
            }, status=200)
        except Employee.DoesNotExist:
            return Response({
                "verified": False,
                "message": "Invalid Employee ID"
            }, status=404)
