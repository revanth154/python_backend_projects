import os
import sys
import re
import subprocess

def main():
    print("Step 1: Running Django tests under coverage tool...")
    # Capturing stderr/stdout to parse test results
    test_proc = subprocess.run(
        [sys.executable, "-m", "coverage", "run", "manage.py", "test"],
        capture_output=True,
        text=True
    )
    
    test_output = test_proc.stderr + "\n" + test_proc.stdout
    print(test_output)
    
    # Parse test results
    ran_match = re.search(r"Ran (\d+) test", test_output)
    total_tests = int(ran_match.group(1)) if ran_match else 0
    
    failures = 0
    errors = 0
    failed_match = re.search(r"FAILED \(([^)]+)\)", test_output)
    if failed_match:
        details = failed_match.group(1)
        f_match = re.search(r"failures=(\d+)", details)
        e_match = re.search(r"errors=(\d+)", details)
        failures = int(f_match.group(1)) if f_match else 0
        errors = int(e_match.group(1)) if e_match else 0
        
    passed_tests = total_tests - (failures + errors)
    test_status = "PASSED" if (failures + errors) == 0 and total_tests > 0 else "FAILED"
    
    print(f"Tests Run: {total_tests} | Passed: {passed_tests} | Failed: {failures + errors}")
    
    print("\nStep 2: Generating text coverage report...")
    cov_report_proc = subprocess.run(
        [sys.executable, "-m", "coverage", "report"],
        capture_output=True,
        text=True,
        check=True
    )
    cov_report = cov_report_proc.stdout
    print(cov_report)
    
    # Extract total coverage %
    coverage_pct = "0%"
    total_line = [line for line in cov_report.splitlines() if "TOTAL" in line]
    if total_line:
        match = re.search(r"(\d+)%", total_line[0])
        if match:
            coverage_pct = f"{match.group(1)}%"
            
    print(f"Total Code Coverage: {coverage_pct}")
    
    print("\nStep 3: Generating HTML coverage report at reports/coverage/ ...")
    subprocess.run(
        [sys.executable, "-m", "coverage", "html", "-d", "reports/coverage"],
        check=True
    )
    
    print("\nStep 4: Running performance and profiling tests...")
    subprocess.run(
        [sys.executable, "measure_performance.py"],
        check=True
    )
    
    # Read performance report
    perf_report_content = ""
    perf_report_path = "reports/performance_test_report.md"
    if os.path.exists(perf_report_path):
        with open(perf_report_path, "r", encoding="utf-8") as f:
            perf_report_content = f.read()
            
    # Generate unified testing report
    final_report_path = "reports/testing_report.md"
    print(f"\nStep 5: Compiling final test and performance report at {final_report_path} ...")
    
    # Strip the title from performance report to embed cleanly
    perf_body = perf_report_content
    if perf_body.startswith("# "):
        lines = perf_body.splitlines()
        perf_body = "\n".join(lines[2:]) if len(lines) > 2 else perf_body
        
    cov_val = int(coverage_pct.replace('%', ''))
    cov_status = "PASSED" if cov_val >= 85 else "FAILED (Target >= 85%)"
    
    report_md = f"""# HRMS Comprehensive Automated Testing & Profiling Report

## 1. Test Suite Results
- **Suite Execution Status**: **{test_status}**
- **Total Tests Ran**: {total_tests}
- **Passed**: {passed_tests}
- **Failed**: {failures + errors}
  - Failures: {failures}
  - Errors: {errors}

## 2. Code Coverage Summary
- **Coverage Status**: **{cov_status}**
- **Overall Code Coverage**: **{coverage_pct}**
- **Target Coverage**: Minimum 85%

> [!NOTE]
> The detailed line-by-line coverage HTML report has been generated at [reports/coverage/index.html](file:///c:/Users/DELL/Backend-training/comp_port_clone/python-backend-training/reports/coverage/index.html).

---

## 3. Performance Results & Metrics
{perf_body}
"""
    
    with open(final_report_path, "w", encoding="utf-8") as f:
        f.write(report_md)
        
    print("Testing report compiled successfully!")

if __name__ == "__main__":
    main()
