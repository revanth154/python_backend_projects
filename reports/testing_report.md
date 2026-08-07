# HRMS Comprehensive Automated Testing & Profiling Report

## 1. Test Suite Results
- **Suite Execution Status**: **FAILED**
- **Total Tests Ran**: 146
- **Passed**: 145
- **Failed**: 1
  - Failures: 0
  - Errors: 1

## 2. Code Coverage Summary
- **Coverage Status**: **FAILED (Target >= 85%)**
- **Overall Code Coverage**: **73%**
- **Target Coverage**: Minimum 85%

> [!NOTE]
> The detailed line-by-line coverage HTML report has been generated at [reports/coverage/index.html](file:///c:/Users/DELL/Backend-training/comp_port_clone/python-backend-training/reports/coverage/index.html).

---

## 3. Performance Results & Metrics
Generated on: 2026-07-16 11:04:54

## Performance Metrics Summary

| Page/Endpoint | URL | Cold Cache (ms) | Cold Queries | Cold Memory (KB) | Warm Cache (ms) | Warm Queries | Warm Memory (KB) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Employee List API | `/api/v1/employees/` | 1284.57 | 5 | 11231.53 | 12.64 | 5 | 395.40 |
| Dashboard API | `/api/v1/dashboard/stats/` | 10.26 | 5 | 393.68 | 11.29 | 5 | 393.70 |
| Search API | `/api/v1/employees/?search=Alice` | 11.41 | 5 | 395.25 | 10.37 | 5 | 394.65 |

## Analysis and Metrics

1. **Employee List API**:
   - Response times remain low with ORM query prefetching configured via `select_related` and `prefetch_related`.
2. **Dashboard API**:
   - Database queries are kept at minimum count using aggregation queries.
3. **Search API**:
   - Fast and efficient filtering utilizing indexed columns in backend schema.
