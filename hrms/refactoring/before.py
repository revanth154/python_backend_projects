"""
hrms.refactoring.before
=========================

Five representative "badly written" functions pulled from a typical
legacy HRMS codebase, kept here (deliberately still broken/smelly) so
they can be diffed against `after.py`. See PYTHON_ADVANCED_REFACTORING.md
for the full before/problem/refactoring/after/performance write-up.

DO NOT use these as-is; they exist for the refactoring exercise only.
"""


# 1. Deeply nested, no error handling, mixes concerns, magic numbers.
def calc_salary(emp):
    if emp is not None:
        if emp["status"] == "active":
            if emp["type"] == "full_time":
                base = emp["base_salary"]
                if emp["years"] > 5:
                    base = base * 1.1
                else:
                    if emp["years"] > 2:
                        base = base * 1.05
                tax = base * 0.2
                final = base - tax
                return final
            else:
                if emp["type"] == "part_time":
                    hours = emp["hours_worked"]
                    rate = emp["hourly_rate"]
                    pay = hours * rate
                    tax = pay * 0.2
                    return pay - tax
    return 0


# 2. O(n^2) nested loop for something that should be an O(n) lookup.
def find_matching_employees(employees, department_ids):
    result = []
    for emp in employees:
        for dept_id in department_ids:
            if emp["department_id"] == dept_id:
                result.append(emp)
    return result


# 3. Giant multi-purpose function doing validation + calculation + I/O + formatting.
def process_leave(emp_id, start, end, leave_type, db, mailer):
    emp = db.get_employee(emp_id)
    if emp == None:
        print("error: no employee")
        return None
    days = (end - start).days + 1
    if leave_type == "annual":
        bal = db.get_balance(emp_id, "annual")
    elif leave_type == "sick":
        bal = db.get_balance(emp_id, "sick")
    else:
        bal = 0
    if days > bal:
        print("error: not enough balance")
        return None
    db.deduct_balance(emp_id, leave_type, days)
    db.save_leave_request(emp_id, start, end, leave_type)
    msg = "Dear " + emp["name"] + ", your leave from " + str(start) + " to " + str(end) + " of type " + leave_type + " has been approved for " + str(days) + " days."
    mailer.send(emp["email"], "Leave Approved", msg)
    return {"employee": emp["name"], "days": days, "type": leave_type}


# 4. Loads an entire (potentially huge) table into memory just to sum one column.
def total_payroll_cost(db, month, year):
    all_payslips = db.get_all_payslips()  # returns EVERY payslip ever, unfiltered
    total = 0
    for p in all_payslips:
        if p["month"] == month and p["year"] == year:
            total = total + p["net_pay"]
    return total


# 5. Bare except swallowing all errors, unclear return contract, repeated code.
def assign_asset(asset_id, emp_id, db):
    try:
        asset = db.get_asset(asset_id)
        emp = db.get_employee(emp_id)
        if asset["assigned_to"] is not None:
            return False
        asset["assigned_to"] = emp_id
        db.save_asset(asset)
        log = open("asset_log.txt", "a")
        log.write("Asset " + str(asset_id) + " assigned to " + str(emp_id) + "\n")
        log.close()
        return True
    except:
        return False
