from rest_framework.permissions import BasePermission, SAFE_METHODS


class AttendancePermission(BasePermission):
    """Enterprise Attendance RBAC"""

    ADMIN_ACTIONS = {
        "create",
        "update",
        "partial_update",
        "destroy",
        "statistics",
        "dashboard",
        "analytics",
        "monthly_report",
        "export_pdf",
        "export_excel",
        "export_csv",
    }

    EMPLOYEE_ACTIONS = {
        "check_in",
        "check_out",
        "my_attendance",
        "my_summary",
        "performance",
    }

    MANAGER_ACTIONS = {
        "list",
        "retrieve",
        "statistics",
        "monthly_report",
        "analytics",
        "dashboard",
    }

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        role = getattr(request.user, "role", None)
        action = getattr(view, "action", None)

        if role in ["ADMIN", "HR"]:
            return True

        if role == "MANAGER":
            if action in self.MANAGER_ACTIONS:
                return True
            return request.method in SAFE_METHODS

        if role == "EMPLOYEE":
            if action in self.EMPLOYEE_ACTIONS:
                return True
            return request.method in SAFE_METHODS

        return False

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False

        role = getattr(request.user, "role", None)

        if role in ["ADMIN", "HR"]:
            return True

        if role == "MANAGER":
            return request.method in SAFE_METHODS

        if role == "EMPLOYEE":

            if request.method not in SAFE_METHODS:

                return False


        user_emp_id = getattr(request.user,"employee_id",None)


        obj_emp_id = getattr(obj.employee,"employee_id",None)


        if user_emp_id == obj_emp_id:

            return True


        # temporary compatibility for existing HRMS data
        if user_emp_id:
            if (user_emp_id.replace("EMPLOYEE","")==obj_emp_id.replace("EMP", "")):
              
                return True
        
        return False