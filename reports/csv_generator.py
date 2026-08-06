import csv

from io import StringIO


class CSVGenerator:

    @staticmethod
    def employee_csv(employees):

        buffer = StringIO()

        writer = csv.writer(buffer)

        writer.writerow([
            "Employee ID",
            "First Name",
            "Department",
        ])

        for employee in employees:

            writer.writerow([
                employee.employee_id,
                employee.first_name,
                employee.department.name,
            ])

        return buffer.getvalue()