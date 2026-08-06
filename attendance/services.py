from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from employees.models import Employee

from .models import Attendance
from .reports import AttendanceReportGenerator
from .validators import AttendanceValidator


class AttendanceService:
    """
    Enterprise Attendance Business Logic
    """

    # =====================================================
    # CRUD
    # =====================================================

    @staticmethod
    @transaction.atomic
    def create_attendance(serializer):

        attendance = serializer.save()

        return attendance

    @staticmethod
    @transaction.atomic
    def update_attendance(serializer):

        AttendanceValidator.validate_payroll_lock(
            serializer.instance
        )

        attendance = serializer.save()

        return attendance

    @staticmethod
    @transaction.atomic
    def delete_attendance(instance):

        AttendanceValidator.validate_payroll_lock(
            instance
        )

        instance.delete()

    # =====================================================
    # CHECK IN
    # =====================================================

    @staticmethod
    @transaction.atomic
    def check_in(
        employee,
        remarks="",
    ):

        today = timezone.localdate()

        AttendanceValidator.validate_employee_status(
            employee
        )

        AttendanceValidator.validate_attendance_date(
            today
        )

        AttendanceValidator.validate_duplicate_attendance(
            employee,
            today,
        )

        attendance = Attendance.objects.create(
            employee=employee,
            date=today,
            check_in=timezone.localtime().time(),
            remarks=remarks,
            status=Attendance.AttendanceStatus.PRESENT,
        )

        return attendance

    # =====================================================
    # CHECK OUT
    # =====================================================

    @staticmethod
    @transaction.atomic
    def check_out(
        employee,
        break_hours=0,
        remarks="",
    ):

        today = timezone.localdate()

        attendance = get_object_or_404(
            Attendance,
            employee=employee,
            date=today,
        )

        AttendanceValidator.validate_check_in(
            attendance
        )

        AttendanceValidator.validate_check_out(
            attendance
        )

        attendance.check_out = timezone.localtime().time()

        attendance.break_hours = Decimal(
            break_hours
        )

        attendance.remarks = remarks

        attendance.save()

        AttendanceValidator.validate_working_hours(
            attendance.working_hours
        )

        AttendanceValidator.validate_break_hours(
            attendance.break_hours
        )

        AttendanceValidator.validate_overtime(
            attendance.overtime_hours
        )

        return attendance

    # =====================================================
    # MONTHLY REPORT
    # =====================================================

    @staticmethod
    def monthly_report(
        month,
        year=None,
    ):

        queryset = Attendance.objects.select_related(
            "employee",
            "employee__department",
        )

        queryset = queryset.filter(
            date__month=month,
        )

        if year:
            queryset = queryset.filter(
                date__year=year,
            )

        return queryset.order_by(
            "employee__employee_id",
            "date",
        )

    # =====================================================
    # ATTENDANCE SUMMARY
    # =====================================================

    @staticmethod
    def attendance_summary(
        employee,
    ):

        queryset = Attendance.objects.filter(
            employee=employee,
        )

        total = queryset.count()

        present = queryset.filter(
            status=Attendance.AttendanceStatus.PRESENT
        ).count()

        absent = queryset.filter(
            status=Attendance.AttendanceStatus.ABSENT
        ).count()

        leave = queryset.filter(
            status=Attendance.AttendanceStatus.LEAVE
        ).count()

        half_day = queryset.filter(
            status=Attendance.AttendanceStatus.HALF_DAY
        ).count()

        wfh = queryset.filter(
            status=Attendance.AttendanceStatus.WORK_FROM_HOME
        ).count()

        working = queryset.aggregate(
            total=Sum("working_hours")
        )["total"] or 0

        overtime = queryset.aggregate(
            total=Sum("overtime_hours")
        )["total"] or 0

        return {
            "total_days": total,
            "present_days": present,
            "absent_days": absent,
            "leave_days": leave,
            "half_days": half_day,
            "work_from_home_days": wfh,
            "total_working_hours": float(working),
            "total_overtime_hours": float(overtime),
        }
    # =====================================================
    # ATTENDANCE STATISTICS
    # =====================================================

    @staticmethod
    def attendance_statistics():

        return Attendance.objects.values(
            "status"
        ).annotate(
            total=Count("id")
        ).order_by(
            "status"
        )

    # =====================================================
    # DASHBOARD
    # =====================================================

    @staticmethod
    def dashboard_statistics():

        today = timezone.localdate()

        today_queryset = Attendance.objects.filter(
            date=today
        )

        present = today_queryset.filter(
            status=Attendance.AttendanceStatus.PRESENT
        ).count()

        absent = today_queryset.filter(
            status=Attendance.AttendanceStatus.ABSENT
        ).count()

        late = today_queryset.filter(
            check_in__gt="09:30:00"
        ).count()

        pending_checkout = today_queryset.filter(
            check_out__isnull=True
        ).count()

        average = today_queryset.aggregate(
            avg=Avg("working_hours")
        )["avg"] or 0

        return {

            "today_present": present,

            "today_absent": absent,

            "late_employees": late,

            "pending_checkout": pending_checkout,

            "average_working_hours": round(
                float(average),
                2,
            ),

        }

    # =====================================================
    # DEPARTMENT ANALYTICS
    # =====================================================

    @staticmethod
    def department_statistics():

        queryset = Attendance.objects.select_related(
            "employee",
            "employee__department",
        )

        departments = {}

        for attendance in queryset:

            department = attendance.employee.department.name

            if department not in departments:

                departments[department] = {

                    "department": department,

                    "present": 0,

                    "absent": 0,

                    "percentage": 0,

                }

            if attendance.status == Attendance.AttendanceStatus.PRESENT:

                departments[department]["present"] += 1

            elif attendance.status == Attendance.AttendanceStatus.ABSENT:

                departments[department]["absent"] += 1

        for value in departments.values():

            total = value["present"] + value["absent"]

            if total:

                value["percentage"] = round(

                    value["present"] * 100 / total,

                    2,

                )

        return list(
            departments.values()
        )

    # =====================================================
    # EMPLOYEE PERFORMANCE
    # =====================================================

    @staticmethod
    def employee_performance(employee):

        queryset = Attendance.objects.filter(
            employee=employee
        )

        total_days = queryset.count()

        present_days = queryset.filter(
            status=Attendance.AttendanceStatus.PRESENT
        ).count()

        percentage = 0

        if total_days:

            percentage = round(

                present_days * 100 / total_days,

                2,

            )

        average = queryset.aggregate(
            avg=Avg("working_hours")
        )["avg"] or 0

        overtime = queryset.aggregate(
            total=Sum("overtime_hours")
        )["total"] or 0

        late = queryset.filter(
            check_in__gt="09:30:00"
        ).count()

        return {

            "employee_id": employee.employee_id,

            "employee_name": employee.full_name,

            "attendance_percentage": percentage,

            "average_working_hours": round(
                float(average),
                2,
            ),

            "total_overtime_hours": float(
                overtime
            ),

            "late_arrivals": late,

        }

    # =====================================================
    # EXPORT PDF
    # =====================================================

    @staticmethod
    def export_pdf(
        month=None,
        year=None,
    ):

        return AttendanceReportGenerator.export_pdf(
            month,
            year,
        )

    # =====================================================
    # EXPORT EXCEL
    # =====================================================

    @staticmethod
    def export_excel(
        month=None,
        year=None,
    ):

        return AttendanceReportGenerator.export_excel(
            month,
            year,
        )

    # =====================================================
    # EXPORT CSV
    # =====================================================

    @staticmethod
    def export_csv(
        month=None,
        year=None,
    ):

        return AttendanceReportGenerator.export_csv(
            month,
            year,
        )