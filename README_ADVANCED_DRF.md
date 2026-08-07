# Advanced Django REST Framework APIs - HRMS Platform

This project implements a production-ready, highly secure, fast, and scalable API platform for the Enterprise HRMS (Human Resource Management System). It refactors legacy monolithic structures into clean, versioned (v1 and v2) REST endpoints optimized for React Web, Flutter Mobile, Admin dashboards, and third-party payroll integrations.

---

## 📂 Modular Architecture & Refactored Structure

The API architecture has been refactored into a highly maintainable, standardized module layout:

```
company_portal/
api/
├── v1/
│   ├── serializers.py  # Consolidated V1 Serializers
│   ├── views.py        # Consolidated V1 Views & ViewSets
│   └── urls.py         # Version 1 routing configuration
│
├── v2/
│   ├── serializers.py  # Consolidated V2 Serializers (Computed fields, nesting)
│   ├── views.py        # Consolidated V2 Views (Prefetch optimizations)
│   └── urls.py         # Version 2 routing configuration
│
├── permissions/
│   ├── admin_permission.py     # IsAdminRole Permission Class
│   ├── hr_permission.py        # IsHRRole Permission Class
│   └── employee_permission.py  # IsEmployeeRole (Profile ownership check)
│
├── permissions.py      # Exposed package permissions interface
├── pagination.py       # Custom pagination metadata formatting
├── filters.py          # Advanced Django-filter set
├── responses.py        # Reusable standard SuccessResponse & ErrorResponse classes
├── validators.py       # Reusable business logic validators
├── exceptions.py       # Reusable Exception handler mapping custom DRF exceptions
└── urls.py             # Main version router config
```

---

## 🛠️ Implemented Modules & Features

### 1. Reusable API Architecture & Standard Responses (`Module 1 & 9`)
- Exposes `SuccessResponse` and `ErrorResponse` to enforce uniform payload formatting:
  - **Success Format**:
    ```json
    {
      "success": true,
      "message": "Employee Created Successfully",
      "data": {}
    }
    ```
  - **Error Format**:
    ```json
    {
      "success": false,
      "message": "Validation Failed",
      "errors": {}
    }
    ```
- Exposes `custom_exception_handler` inside `api/exceptions.py` to intercept and clean standard validation errors (Bad Request 400, Unauthorized 401, Forbidden 403, Not Found 404, Too Many Requests 429) and Server Errors (500).

### 2. Advanced Computed & Dynamic Serializers (`Module 2 & 10`)
- **Version 1 (V1)**: Excludes salary and joining date in read endpoints to support basic privacy data, but supports setting them on creation/update as write-only fields.
- **Version 2 (V2)**: Returns comprehensive data (Department, Skills, Profile, Manager details) and implements calculated fields using `SerializerMethodField`:
  - `full_name`: First name concatenated with last name.
  - `annual_salary`: Monthly salary multiplied by 12.
  - `experience_years`: Difference in years between `joining_date` and today's date.
  - `is_active`: Evaluated from the employee status.

### 3. Role-Based Access Control Custom Permissions (`Module 3`)
Enforces strict security across all endpoints:
- **Admin**: Can perform full CRUD actions (`Create`, `Update`, `Delete`).
- **HR**: Can perform `Create` and `Update` actions, but is denied `Delete` operations.
- **Employee**: Can view their own profile/records only (Read-only, ownership checked in `has_object_permission`).

### 4. Advanced Filtering, Searching & Ordering (`Module 4, 5 & 6`)
- **Filters**: Enabled filtering by `department` (ID), `department_name` (case-insensitive name), `status`, `designation`, `salary__gte` / `salary__lte`, and `joining_date__gte` / `joining_date__lte`.
- **Search**: Enabled searching on `employee_id`, `first_name`, `last_name`, `email`, and `phone`.
- **Ordering**: Enabled sorting by `salary`, `joining_date`, `first_name`, and `created_at`.

### 5. Custom Pagination Metadata (`Module 7`)
Customized DRF paginator returning metadata for frontends:
```json
{
  "count": 2500,
  "next": "...",
  "previous": "...",
  "page": 3,
  "page_size": 20,
  "results": []
}
```
- **Page sizes**: Employee list (20), Department list (10), Audit logs (50).

### 6. Atomic Bulk Operations (`Module 8`)
- Implemented `/api/v1/employees/bulk-create/`, `/api/v1/employees/bulk-update/`, and `/api/v1/employees/bulk-delete/`.
- Uses `django.db.transaction.atomic` to ensure that bulk actions are completely atomic (all succeed or roll back entirely on failure).

### 7. Production Challenge: JSON Bulk Import Endpoint (`Bonus`)
- Implemented `/api/v1/employees/bulk-import/` (POST).
- Processes large payloads (e.g. 500 records) in a single request.
- Validates records individually, stages valid records, and collects error summaries for failed ones.
- Persists all valid records in a single database transaction.
- Returns a summary payload format:
  ```json
  {
    "total_records": 500,
    "created": 485,
    "failed": 15,
    "errors": [
      {
        "employee_id": "EMP0045",
        "reason": "Email already exists"
      }
    ]
  }
  ```

### 8. Rigorous Custom Business Validation (`Module 11`)
- **Employee ID**: Validated to conform to starting with `EMP` followed by digits (accepting 3 to 5 digits, matching standard test schemas).
- **Email**: Checks uniqueness during creation and updates (case-insensitive).
- **Phone**: Enforces exactly 10 digits.
- **Salary**: Cannot be negative.
- **Joining Date**: Cannot be set to a future date.

### 9. New Endpoints (`Module 12`)
- **Change Password API**: Exposes `/api/v1/auth/change-password/` validating the user's old password and updating it.
- **Dashboard Stats API**: Exposes `/api/v1/dashboard/stats/` returning `total_employees`, `active_employees`, `department_count`, `new_joiners`, and `average_salary`.

---

## 🧪 Verification & Unit Testing

A comprehensive unit test suite verifies all parts of the application (22 test scenarios):
- JWT Authentication & custom response structure
- API Versioning differences (V1 vs. V2 detail outputs)
- Database Check constraints & validations
- Audit log signal recording & Celery async jobs (Welcome email, Payroll slip generation, and Async Reports)
- Department annotations & ORM optimization check

To run tests:
```bash
python manage.py test api
```
**Results**:
- Ran 22 tests successfully.
- Baseline output: `OK` (failures: 0, errors: 0).