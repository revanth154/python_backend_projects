from django.test import TestCase
from django.utils import timezone

from departments.models import Department
from employees.models import Employee
from attendance.models import Attendance
from attendance.services import AttendanceService


class DummySerializer:
    def __init__(self, instance):
        self.instance = instance

    def save(self):
        return self.instance


class AttendanceServiceTest(TestCase):

    def setUp(self):

        self.department = Department.objects.create(
            name="Information Technology",
            code="IT001",
            manager="Subhash",
            description="IT Department",
        )

        self.employee = Employee.objects.create(
            employee_id="EMP001",
            first_name="Subhash",
            last_name="Kumar",
            email="subhash@gmail.com",
            phone="9876543210",
            dob="2000-01-01",
            gender="MALE",
            department=self.department,
            designation="Python Developer",
            salary=50000,
            joining_date="2025-01-01",
            status=True,
        )

        self.attendance = Attendance.objects.create(
            employee=self.employee,
            date="2026-07-23",
            check_in="09:00:00",
            check_out="18:00:00",
            status=Attendance.AttendanceStatus.PRESENT,
        )

    # =====================================================
    # CRUD
    # =====================================================

    def test_create_attendance(self):

        serializer = DummySerializer(self.attendance)

        attendance = AttendanceService.create_attendance(
            serializer
        )

        self.assertEqual(
            attendance,
            self.attendance,
        )

    def test_update_attendance(self):

        self.attendance.status = Attendance.AttendanceStatus.HALF_DAY

        serializer = DummySerializer(self.attendance)

        attendance = AttendanceService.update_attendance(
            serializer
        )

        self.assertEqual(
            attendance.status,
            Attendance.AttendanceStatus.HALF_DAY,
        )

    def test_delete_attendance(self):

        AttendanceService.delete_attendance(
            self.attendance
        )

        self.assertEqual(
            Attendance.objects.count(),
            0,
        )

    # =====================================================
    # REPORT
    # =====================================================

    def test_monthly_report(self):

        report = AttendanceService.monthly_report(
            month=7,
            year=2026,
        )

        self.assertEqual(report.count(), 1)
        self.assertEqual(report.first(), self.attendance)

    # =====================================================
    # SUMMARY
    # =====================================================

    def test_attendance_summary(self):

        summary = AttendanceService.attendance_summary(
            self.employee
        )

        self.assertEqual(
            summary["total_days"],
            1,
        )

        self.assertEqual(
            summary["present_days"],
            1,
        )

        self.assertEqual(
            summary["absent_days"],
            0,
        )

        self.assertEqual(
            summary["leave_days"],
            0,
        )

        self.assertEqual(
            summary["half_days"],
            0,
        )

        self.assertEqual(
            summary["work_from_home_days"],
            0,
        )

    # =====================================================
    # STATISTICS
    # =====================================================

    def test_attendance_statistics(self):

        statistics = AttendanceService.attendance_statistics()

        self.assertEqual(
            statistics.count(),
            1,
        )

        self.assertEqual(
            statistics[0]["status"],
            Attendance.AttendanceStatus.PRESENT,
        )

        self.assertEqual(
            statistics[0]["total"],
            1,
        )

    # =====================================================
    # DASHBOARD
    # =====================================================

    def test_dashboard_statistics(self):

        Attendance.objects.all().delete()

        Attendance.objects.create(
            employee=self.employee,
            date=timezone.localdate(),
            check_in="09:00:00",
            check_out="18:00:00",
            status=Attendance.AttendanceStatus.PRESENT,
        )

        stats = AttendanceService.dashboard_statistics()

        self.assertEqual(
            stats["today_present"],
            1,
        )

        self.assertEqual(
            stats["today_absent"],
            0,
        )

        self.assertEqual(
            stats["pending_checkout"],
            0,
        )

    # =====================================================
    # DEPARTMENT ANALYTICS
    # =====================================================

    def test_department_statistics(self):

        data = AttendanceService.department_statistics()

        self.assertEqual(
            len(data),
            1,
        )

        self.assertEqual(
            data[0]["department"],
            "Information Technology",
        )

        self.assertEqual(
            data[0]["present"],
            1,
        )

        self.assertEqual(
            data[0]["absent"],
            0,
        )

    # =====================================================
    # EMPLOYEE PERFORMANCE
    # =====================================================

    def test_employee_performance(self):

        performance = AttendanceService.employee_performance(
            self.employee
        )

        self.assertEqual(
            performance["employee_id"],
            "EMP001",
        )

        self.assertEqual(
            performance["attendance_percentage"],
            100.0,
        )

        self.assertEqual(
            performance["late_arrivals"],
            0,
        )

        self.assertEqual(
            performance["employee_name"],
            self.employee.full_name,
        )