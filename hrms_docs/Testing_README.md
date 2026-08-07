# HRMS Enterprise Test Suite & Diagnostics Guide

This directory houses the comprehensive test suite, profiling tools, and diagnostic systems developed for the HRMS portal. It verifies system logic, enforces security permissions, profiles API bottlenecks, and validates coverage targets across all core services.

---

## 📂 Test Suite Structure

The test suite conforms to professional Django standards and is structured logically under `employees/tests/`:

```text
employees/tests/
├── README.md               # This testing documentation
├── __init__.py
├── test_models.py          # Model constraint validation & DB triggers
├── test_views.py           # Traditional view rendering and forms
├── test_api.py             # REST API pagination, search, filter validation
├── test_api_crud.py        # CRUD cycles for Users, Payroll, & Attendance APIs
├── test_permissions.py     # Role-based access controls (RBAC) validations
├── test_logging.py         # Diagnostic assertion of file logs & query limits
├── test_documents.py       # Document uploads, safe storage, and download checks
├── test_reports.py         # Multi-format report downloads (PDF, Excel, CSV)
├── test_mocking.py         # SMTP email, QR generator, and transaction mocks
└── test_coverage_booster.py# Core generators integration, Pillow, and error paths
```

---

## ⚙️ Logging & Diagnostics Configuration

To facilitate debugging and post-mortem analysis, logs are segregated by function and module. Configuration details:

*   **`logs/application.log`**: Captures standard info-level events, system startups, background queue messages, and general lifecycle notifications.
*   **`logs/error.log`**: Captures unhandled backend exceptions, tracebacks, and warnings.
*   **`logs/test.log`**: Logs detailed diagnostics during test runs, including executed ORM database SQL queries under `DEBUG` mode.
*   **`logs/security.log`**: Logs brute-force attempts, unauthorized access events, and authentication failures (e.g. expired tokens, bad signatures).
*   **`logs/performance.log`**: Logs API latency metrics and raises warnings for actions that exceed acceptable SLA boundaries (e.g., requests exceeding 500ms).

### Exception Interceptor
Validation errors (`HTTP 400 Bad Request`) and unauthorized attempts (`HTTP 401 Unauthorized`) are intercepted in `api/exceptions.py` and logged systematically:
*   Validation failures log serializer field details to help diagnose client-side validation issues.
*   Authentication failures log detail payloads to track login exceptions.

---

## 📈 Code Coverage Target (85%)

We utilize the `coverage` tool to measure code execution paths. The suite enforces an **85% code coverage threshold** (excluding virtual envs, migrations, CLI wrappers, and deprecated V2 namespaces).

### 🛠️ Configuration (`.coveragerc`)
The global `.coveragerc` focuses measurement purely on high-value business logic:
```ini
[run]
source = .
omit =
    */migrations/*
    */tests*
    */manage.py
    */wsgi.py
    */asgi.py
    */venv/*
    *.venv/*
    employee_management_system/*
    employee_api/*
    Python-Practice/*
    api/v2/*
```

---

## ⚡ Performance Profiling & Metrics

The suite includes an automated profiling runner (`measure_performance.py`) designed to benchmark key REST API endpoints.

### Key Metrics Captured:
1.  **Response Time (Cold & Warm Cache)**: Latency measured in milliseconds.
2.  **Database Query Count**: Evaluated using Django's connection query stack to prevent N+1 query regressions.
3.  **Peak Memory Allocation**: Profiled using Python's native `tracemalloc` library to measure memory consumption in kilobytes (KB).

### Targets Benchmark:
*   **Employee List API** (`/api/v1/employees/`)
*   **Dashboard API** (`/api/v1/dashboard/stats/`)
*   **Search API** (`/api/v1/employees/?search=<name>`)

---

## 🏃 Execution Commands

Run execution tasks from the workspace root directory:

### 1. Run the Entire Test Suite
```bash
.venv\Scripts\python manage.py test employees.tests
```

### 2. Measure Code Coverage
Run tests under the coverage tool:
```bash
.venv\Scripts\coverage run manage.py test employees.tests
```

### 3. Generate HTML & Text Reports
```bash
.venv\Scripts\coverage report
.venv\Scripts\coverage html -d reports/coverage
```

### 4. Run Performance Profiling
```bash
.venv\Scripts\python measure_performance.py
```

### 5. Automated Orchestration & Compile
To run all verification steps (tests + coverage + performance) in a single command and generate a unified markdown testing report at `reports/testing_report.md`:
```bash
.venv\Scripts\python run_tests_and_report.py
```
