#!/usr/bin/env python3
"""Audit script for FR-15.7 and FR-1.10 compliance."""
import sys
import os

sys.path.insert(0, 'src')

# Check 1: Migration script exists and has required constants
print("=== CHECK 1: Migration script constants ===")
with open('scripts/migrate_legacy_companies.py') as f:
    content = f.read()

has_legacy_group = 'LEGACY_GROUP' in content
has_company_group = 'COMPANY_GROUP' in content
has_owner = 'OWNER' in content
has_v2_cutoff = 'V2_CUTOFF' in content

print(f"  LEGACY_GROUP constant: {has_legacy_group}")
print(f"  COMPANY_GROUP constant: {has_company_group}")
print(f"  OWNER constant: {has_owner}")
print(f"  V2_CUTOFF constant: {has_v2_cutoff}")

# Check 2: Verify Organisation table exists
print("\n=== CHECK 2: Organisation table ===")
with open('infrastructure/persistence_stack.py') as f:
    content = f.read()

has_organisations_table = 'OrganisationsTable' in content
has_organisations = 'organisations_table' in content
print(f"  OrganisationsTable: {has_organisations_table}")
print(f"  organisations_table: {has_organisations}")

# Check 3: Verify team.py has lazy_migrate_company
print("\n=== CHECK 3: team.py lazy_migrate_company ===")
with open('src/common/team.py') as f:
    content = f.read()

has_lazy_migrate = 'lazy_migrate_company' in content
has_fr157_comment = 'FR-15.7' in content
print(f"  lazy_migrate_company: {has_lazy_migrate}")
print(f"  FR-15.7 comment: {has_fr157_comment}")

# Check 4: Verify FR-1.10 group migration
print("\n=== CHECK 4: FR-1.10 group migration ===")
has_recruiters_to_companies = 'Recruiters' in content and 'Companies' in content
print(f"  Recruiters->Companies migration: {has_recruiters_to_companies}")

# Check 5: Test results
print("\n=== CHECK 5: Test results ===")
import subprocess
result = subprocess.run(['python', '-m', 'pytest', 'tests/test_legacy_company_migration.py', '-v'],
                       capture_output=True, text=True)
print(f"  Migration test exit code: {result.returncode}")
print(f"  Migration tests passed: {result.returncode == 0}")

result2 = subprocess.run(['python', '-m', 'pytest', 'tests/test_domain_rules.py', '-v'],
                       capture_output=True, text=True)
print(f"  Domain rules test exit code: {result2.returncode}")

# Check 6: Search for any remaining "Recruiters" group references that should be "Companies"
print("\n=== CHECK 6: Search for Recruiters group references ===")
import subprocess
result = subprocess.run(['grep', '-r', '\"Recruiters\"', 'src/ --include="*.py"'],
                       capture_output=True, text=True, cwd='c:\\Users\\enowj\\OneDrive\\Desktop\\AWS Cloud and AI\\job-internship-tracker')
print(f"  Recruiters in src/: {bool(result.stdout.strip())}")
result2 = subprocess.run(['grep', '-r', '\"Recruiters\"', 'infrastructure/ --include="*.py"'],
                        capture_output=True, text=True, cwd='c:\\Users\\enowj\\OneDrive\\Desktop\\AWS Cloud and AI\\job-internship-tracker')
print(f"  Recruiters in infra/: {bool(result2.stdout.strip())}")

print("\n=== AUDIT COMPLETE ===")
