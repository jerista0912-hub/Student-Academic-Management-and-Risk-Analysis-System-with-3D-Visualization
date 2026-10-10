
from openpyxl import load_workbook
from pathlib import Path
from collections import defaultdict


# ============================================================
# CONFIGURATION
# ============================================================

FILE_PATH = Path(r"C:\twinmind\College_ERP_Attendance_Dataset.xlsx")

EXPECTED_DEPARTMENTS = {
    "CS": "B.Sc. Computer Science",
    "ENG": "B.A. English",
    "ECO": "B.A. Economics",
    "CHEM": "B.Sc. Chemistry",
    "PHY": "B.Sc. Physics",
}

EXPECTED_SUBJECTS = {
    "CS": {"CS101", "CS102", "CS103", "CS104", "CS105"},
    "ENG": {"ENG101", "ENG102", "ENG103", "ENG104", "ENG105"},
    "ECO": {"ECO101", "ECO102", "ECO103", "ECO104", "ECO105"},
    "CHEM": {"CHEM101", "CHEM102", "CHEM103", "CHEM104", "CHEM105"},
    "PHY": {"PHY101", "PHY102", "PHY103", "PHY104", "PHY105"},
}


# ============================================================
# HELPER
# ============================================================

def get_department_from_register(register_number):
    register_number = str(register_number).strip().upper()

    if register_number.startswith("CHEM"):
        return "CHEM"

    if register_number.startswith("ENG"):
        return "ENG"

    if register_number.startswith("ECO"):
        return "ECO"

    if register_number.startswith("PHY"):
        return "PHY"

    if register_number.startswith("CS"):
        return "CS"

    return None


# ============================================================
# START
# ============================================================

print("=" * 80)
print("COLLEGE ERP ATTENDANCE DATASET - FINAL STRUCTURE VALIDATION")
print("=" * 80)

print()
print("File:")
print(FILE_PATH)
print()


# ============================================================
# FILE CHECK
# ============================================================

if not FILE_PATH.exists():
    print("❌ FAIL - Attendance dataset file not found.")
    raise SystemExit(1)

print("✅ File exists")


# ============================================================
# OPEN WORKBOOK READ-ONLY
# ============================================================

try:
    wb = load_workbook(
        FILE_PATH,
        read_only=True,
        data_only=True
    )
except Exception as exc:
    print("❌ FAIL - Could not open workbook.")
    print(exc)
    raise SystemExit(1)

print("✅ Workbook opened in READ-ONLY mode")


# ============================================================
# SHEET CHECK
# ============================================================

required_sheets = {
    "DayOrder",
    "DayOrderDate",
    "DayOrderPeriod",
    "Attendance",
}

print()
print("Checking required sheets...")

missing_sheets = required_sheets - set(wb.sheetnames)

if missing_sheets:
    print("❌ FAIL - Missing sheets:")

    for sheet in sorted(missing_sheets):
        print("   ", sheet)

    wb.close()
    raise SystemExit(1)

for sheet in sorted(required_sheets):
    print(f"  ✅ {sheet}")


# ============================================================
# 1. DAY ORDER PERIOD STRUCTURE
# ============================================================

print()
print("=" * 80)
print("1. BUILDING DAY ORDER PERIOD MAPPING")
print("=" * 80)

ws_period = wb["DayOrderPeriod"]

period_rows = ws_period.iter_rows(values_only=True)
period_header = next(period_rows)

period_columns = {
    str(value).strip(): index
    for index, value in enumerate(period_header)
}

required_period_columns = {
    "id",
    "day_order",
    "period_number",
    "subject",
}

missing_period_columns = (
    required_period_columns - set(period_columns.keys())
)

if missing_period_columns:
    print("❌ FAIL - Missing DayOrderPeriod columns:")

    for column in sorted(missing_period_columns):
        print("   ", column)

    wb.close()
    raise SystemExit(1)

print("✅ DayOrderPeriod columns are correct")


# ============================================================
# BUILD PERIOD -> SUBJECT MAPPING
# ============================================================

period_subject_map = {}
period_day_order_map = {}

period_errors = []
period_count = 0

for row_number, row in enumerate(period_rows, start=2):

    period_count += 1

    period_id = str(
        row[period_columns["id"]]
    ).strip()

    day_order_id = str(
        row[period_columns["day_order"]]
    ).strip()

    subject_code = str(
        row[period_columns["subject"]]
    ).strip().upper()

    if period_id in period_subject_map:
        period_errors.append(
            f"Row {row_number}: duplicate period ID {period_id}"
        )
        continue

    period_subject_map[period_id] = subject_code
    period_day_order_map[period_id] = day_order_id


if period_errors:
    print("❌ FAIL - Duplicate DayOrderPeriod IDs detected.")

    for error in period_errors[:20]:
        print("   ", error)

    wb.close()
    raise SystemExit(1)

print(f"DayOrderPeriod records checked: {period_count}")
print("✅ Every DayOrderPeriod ID is unique")
print("✅ Period → Subject mapping created")
print("✅ Period → DayOrder mapping created")


# ============================================================
# 2. ATTENDANCE SUBJECT -> PERIOD VALIDATION
# ============================================================

print()
print("=" * 80)
print("2. ATTENDANCE SUBJECT -> DAY ORDER PERIOD VALIDATION")
print("=" * 80)

ws_attendance = wb["Attendance"]

attendance_rows = ws_attendance.iter_rows(values_only=True)
attendance_header = next(attendance_rows)

attendance_columns = {
    str(value).strip(): index
    for index, value in enumerate(attendance_header)
}

required_attendance_columns = {
    "id",
    "student_semester",
    "subject",
    "day_order_period",
    "faculty",
    "date",
    "status",
}

missing_attendance_columns = (
    required_attendance_columns - set(attendance_columns.keys())
)

if missing_attendance_columns:
    print("❌ FAIL - Missing Attendance columns:")

    for column in sorted(missing_attendance_columns):
        print("   ", column)

    wb.close()
    raise SystemExit(1)

print("✅ Attendance columns are correct")


subject_period_errors = []
attendance_count = 0

for row_number, row in enumerate(attendance_rows, start=2):

    attendance_count += 1

    attendance_id = str(
        row[attendance_columns["id"]]
    ).strip()

    period_id = str(
        row[attendance_columns["day_order_period"]]
    ).strip()

    attendance_subject = str(
        row[attendance_columns["subject"]]
    ).strip().upper()

    expected_subject = period_subject_map.get(period_id)

    if expected_subject is None:

        subject_period_errors.append(
            f"Row {row_number}: "
            f"Attendance {attendance_id} references "
            f"unknown DayOrderPeriod {period_id}"
        )

    elif attendance_subject != expected_subject:

        subject_period_errors.append(
            f"Row {row_number}: "
            f"Attendance {attendance_id}: "
            f"subject={attendance_subject}, "
            f"but period={period_id} has "
            f"subject={expected_subject}"
        )

    if len(subject_period_errors) >= 20:
        break


if subject_period_errors:
    print("❌ FAIL - Subject/Period mismatch detected.")

    for error in subject_period_errors:
        print("   ", error)

    wb.close()
    raise SystemExit(1)

print(f"Attendance records checked: {attendance_count}")
print("✅ Every Attendance subject matches its DayOrderPeriod subject.")


# ============================================================
# 3. STUDENT DEPARTMENT -> SUBJECT VALIDATION
# ============================================================

print()
print("=" * 80)
print("3. STUDENT DEPARTMENT -> SUBJECT VALIDATION")
print("=" * 80)


subject_department_errors = []

# Attendance rows need to be read again because the previous iterator
# has already been consumed.
attendance_rows = wb["Attendance"].iter_rows(values_only=True)
attendance_header = next(attendance_rows)

attendance_columns = {
    str(value).strip(): index
    for index, value in enumerate(attendance_header)
}


for row_number, row in enumerate(attendance_rows, start=2):

    attendance_id = str(
        row[attendance_columns["id"]]
    ).strip()

    student_register = str(
        row[attendance_columns["student_semester"]]
    ).strip().upper()

    subject_code = str(
        row[attendance_columns["subject"]]
    ).strip().upper()

    department_code = get_department_from_register(
        student_register
    )

    if department_code is None:

        subject_department_errors.append(
            f"Row {row_number}: "
            f"Unknown student register number "
            f"{student_register}"
        )

    else:

        valid_subjects = EXPECTED_SUBJECTS[
            department_code
        ]

        if subject_code not in valid_subjects:

            subject_department_errors.append(
                f"Row {row_number}: "
                f"Student {student_register} belongs to "
                f"{department_code}, but has subject "
                f"{subject_code}"
            )

    if len(subject_department_errors) >= 20:
        break


if subject_department_errors:
    print("❌ FAIL - Student/Subject department mismatch detected.")

    for error in subject_department_errors:
        print("   ", error)

    wb.close()
    raise SystemExit(1)

print("✅ Every student is attending only subjects from their own department.")


# ============================================================
# 4. PERIOD -> SUBJECT -> DEPARTMENT VALIDATION
# ============================================================

print()
print("=" * 80)
print("4. PERIOD SUBJECT -> DEPARTMENT VALIDATION")
print("=" * 80)


period_department_errors = []

for period_id, subject_code in period_subject_map.items():

    matched_department = None

    for department_code, subject_codes in EXPECTED_SUBJECTS.items():

        if subject_code in subject_codes:
            matched_department = department_code
            break

    if matched_department is None:

        period_department_errors.append(
            f"Period {period_id}: "
            f"unknown subject {subject_code}"
        )

    if len(period_department_errors) >= 20:
        break


if period_department_errors:
    print("❌ FAIL - Invalid subject/department mapping detected.")

    for error in period_department_errors:
        print("   ", error)

    wb.close()
    raise SystemExit(1)

print("✅ Every DayOrderPeriod subject belongs to a valid department.")


# ============================================================
# 5. STUDENT PERIOD DEPARTMENT CONSISTENCY
# ============================================================

print()
print("=" * 80)
print("5. STUDENT -> PERIOD DEPARTMENT CONSISTENCY")
print("=" * 80)

# Because the DayOrderPeriod sheet contains only:
# id, day_order, period_number, subject
#
# The department is derived from the subject code.
# Example:
# CS101 -> CS
# ENG101 -> ENG
# CHEM101 -> CHEM
# etc.

student_period_errors = []

attendance_rows = wb["Attendance"].iter_rows(values_only=True)
attendance_header = next(attendance_rows)

attendance_columns = {
    str(value).strip(): index
    for index, value in enumerate(attendance_header)
}


for row_number, row in enumerate(attendance_rows, start=2):

    attendance_id = str(
        row[attendance_columns["id"]]
    ).strip()

    student_register = str(
        row[attendance_columns["student_semester"]]
    ).strip().upper()

    period_id = str(
        row[attendance_columns["day_order_period"]]
    ).strip()

    period_subject = period_subject_map.get(period_id)

    student_department = get_department_from_register(
        student_register
    )

    subject_department = None

    if period_subject:

        for department_code, subject_codes in EXPECTED_SUBJECTS.items():

            if period_subject in subject_codes:
                subject_department = department_code
                break

    if student_department is None:

        student_period_errors.append(
            f"Row {row_number}: "
            f"Unknown student register {student_register}"
        )

    elif subject_department is None:

        student_period_errors.append(
            f"Row {row_number}: "
            f"Period {period_id} has unknown subject "
            f"{period_subject}"
        )

    elif student_department != subject_department:

        student_period_errors.append(
            f"Row {row_number}: "
            f"Student {student_register} belongs to "
            f"{student_department}, but period {period_id} "
            f"belongs to {subject_department}"
        )

    if len(student_period_errors) >= 20:
        break


if student_period_errors:
    print("❌ FAIL - Student/Period department mismatch detected.")

    for error in student_period_errors:
        print("   ", error)

    wb.close()
    raise SystemExit(1)

print("✅ Every student's attendance period belongs to the student's department.")


# ============================================================
# FINAL RESULT
# ============================================================

wb.close()

print()
print("=" * 80)
print("FINAL STRUCTURE VALIDATION RESULT")
print("=" * 80)

print()
print("🎉 PASS - ATTENDANCE STRUCTURE IS VALID")
print()
print("Verified:")
print("  ✅ DayOrderPeriod columns match Django structure")
print("  ✅ Attendance columns match Django structure")
print("  ✅ Every Attendance subject matches its DayOrderPeriod subject")
print("  ✅ Every student has subjects only from their department")
print("  ✅ Every DayOrderPeriod subject belongs to a valid department")
print("  ✅ Every student's attendance period belongs to their department")
print("  ✅ No invalid DayOrderPeriod references detected")
print()
print("IMPORTANT:")
print("  This validation was READ-ONLY.")
print("  No Django database records were changed.")
print("  No migrations were created.")
print("  No existing ERP data was modified.")
print()
print("=" * 80)
print("READ-ONLY STRUCTURE VALIDATION COMPLETE")
print("=" * 80)

