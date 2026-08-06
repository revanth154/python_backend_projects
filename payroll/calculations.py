from decimal import Decimal


class PayrollCalculator:

    @staticmethod
    def gross_salary(salary_structure):
        return (
            salary_structure.basic_salary
            + salary_structure.house_rent_allowance
            + salary_structure.special_allowance
            + salary_structure.travel_allowance
            + salary_structure.medical_allowance
        )

    @staticmethod
    def fixed_deductions(salary_structure):
        return (
            salary_structure.provident_fund
            + salary_structure.professional_tax
            + salary_structure.income_tax
            + salary_structure.other_deductions
        )

    @staticmethod
    def lwp_deduction(gross_salary, working_days, leave_without_pay):
        if working_days <= 0:
            return Decimal("0.00")

        daily_salary = gross_salary / Decimal(working_days)

        return daily_salary * Decimal(leave_without_pay)

    @staticmethod
    def net_salary(gross_salary, deductions):
        salary = gross_salary - deductions

        if salary < 0:
            return Decimal("0.00")

        return salary