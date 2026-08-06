from io import BytesIO

from openpyxl import Workbook


class ExcelGenerator:

    @staticmethod
    def employee_excel(employees):

        workbook = Workbook()

        sheet = workbook.active

        sheet.title = "Employees"

        sheet.append([
            "Employee ID",
            "First Name",
            "Department",
        ])

        for employee in employees:

            sheet.append([
                employee.employee_id,
                employee.first_name,
                employee.department.name,
            ])

        buffer = BytesIO()

        workbook.save(buffer)

        buffer.seek(0)

        return buffer