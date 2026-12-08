#!/usr/bin/env python3
"""Names the test files that cover the parts of the code a change touched.

The sanity stage of the smoke and sanity pipeline runs the tests marked `sanity`,
then these files in full, so a change is checked closely where it landed. A change
to shared code under `src/common/` reaches every handler, so it selects the whole
suite.

Reads changed paths, one per line, from standard input. Prints one of:
  ALL                 run the whole suite
  tests/a.py ...      run these files
  (nothing)           the change touched no Python code or test

Usage: git diff --name-only BASE HEAD | python scripts/select_sanity_tests.py
"""
import os
import sys

# Each prefix maps to the test files that exercise it. The integration tests for
# one service often drive another, so a service lists every file that calls it.
COVERAGE = {
    "src/common/": "ALL",
    "src/handlers/company_service/": [
        "tests/test_integration_company_jobs.py",
        "tests/test_integration_admin.py",
        "tests/test_integration_applications.py",
    ],
    "src/handlers/jobs_service/": [
        "tests/test_integration_company_jobs.py",
        "tests/test_integration_applicants.py",
        "tests/test_integration_interviews.py",
    ],
    "src/handlers/application_service/": [
        "tests/test_integration_applications.py",
        "tests/test_integration_applicants.py",
        "tests/test_integration_interviews.py",
    ],
    "src/handlers/auth_service/": ["tests/test_integration_applications.py"],
    "src/handlers/notification_service/": ["tests/test_integration_interviews.py"],
    "src/handlers/processor_service/": ["tests/test_integration_interviews.py"],
    "src/handlers/identity_service/": ["tests/test_identity_trigger.py"],
    "infrastructure/": ["tests/test_route_surface.py"],
    "frontend/src/api/": ["tests/test_route_surface.py"],
    "tests/conftest.py": "ALL",
    "pytest.ini": "ALL",
    "requirements": "ALL",
}


def select(paths):
    chosen = set()
    for path in paths:
        if path.startswith("tests/test_") and path.endswith(".py"):
            chosen.add(path)
            continue
        for prefix, files in COVERAGE.items():
            if path.startswith(prefix):
                if files == "ALL":
                    return "ALL"
                chosen.update(files)
    # A deleted test file has nothing left to run.
    return " ".join(sorted(f for f in chosen if os.path.exists(f)))


if __name__ == "__main__":
    changed = [line.strip() for line in sys.stdin if line.strip()]
    print(select(changed))
