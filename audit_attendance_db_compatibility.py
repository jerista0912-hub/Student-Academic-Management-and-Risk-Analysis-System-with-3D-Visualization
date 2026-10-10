
import os
import django
from pathlib import Path
from openpyxl import load_workbook


# ============================================================
# DJANGO SETUP
# ============================================================

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "digital_twin_erp.settings"
)

django.setup()


# ============================================================
# IMPORT MODELS
# ============================================================

from academics.models import (
    AcademicYear,
    Semester,
    Department,
    BatchSemester,
    StudentSemester,
    Subject,
)

from students.models import Student
from faculty.models import Faculty


# ============================================================
# FILE
# ============================================================

FILE_PATH = Path(
    r"C:\twinmind\College_ERP_Attendance_Dataset.xlsx"
)


print("=" * 80)
print("COLLEGE ERP - ATTENDANCE / DATABASE COMPATIBILITY AUDIT")
print("=" * 80)

print()
print("Mode: READ-ONLY")
print("Excel:")
print(FILE_PATH)
print()


# ============================================================
# SAFETY NOTE
# ============================================================

print("⚠️ No database records will be created, updated or deleted.")
print("⚠️ No migrations will be executed.")
print()


# ============================================================
# OPEN EXCEL
# ============================================================

if not FILE_PATH.exists():
    print("❌ FAIL - Excel file not found.")
    raise SystemExit(1)

wb = load_workbook(
    FILE_PATH,
    read_only=True,
    data_only=True
)

print("✅ Attendance workbook opened")


# ============================================================
# EXPECTED DEPARTMENTS
# ============================================================

EXPECTED_DEPARTMENTS = {
    "CS": "B.Sc. Computer Science",
    "ENG": "B.A. English",
    "ECO": "B.A. Economics",
    "CHEM": "B.Sc. Chemistry",
    "PHY": "B.Sc. Physics",
}


# ============================================================
# 1. DATABASE COUNTS
# ============================================================

print()
print("=" * 80)
print("1. CURRENT DATABASE COUNTS")
print("=" * 80)

print("Academic Years :", AcademicYear.objects.count())
print("Semesters      :", Semester.objects.count())
print("Departments    :", Department.objects.count())
print("Batch Semesters:", BatchSemester.objects.count())
print("Students       :", Student.objects.count())
print("StudentSemester:", StudentSemester.objects.count())
print("Subjects       :", Subject.objects.count())
print("Faculty        :", Faculty.objects.count())


# ============================================================
# 2. SEMESTER 1 CHECK
# ============================================================

print()
print("=" * 80)
print("2. SEMESTER 1 DATABASE CHECK")
print("=" * 80)

semester = Semester.objects.filter(
    semester_number=1
).first()

if semester is None:
    print("❌ FAIL - Semester 1 not found.")
    raise SystemExit(1)

print("Semester number:", semester.semester_number)
print("Start date     :", semester.start_date)
print("End date       :", semester.end_date)
print("Status         :", semester.status)

if semester.start_date is None or semester.end_date is None:
    print("❌ FAIL - Semester 1 dates are missing.")
    raise SystemExit(1)

print("✅ Semester 1 exists with dates")


# ============================================================
# 3. DEPARTMENT CHECK
# ============================================================

print()
print("=" * 80)
print("3. DEPARTMENT COMPATIBILITY")
print("=" * 80)

department_map = {}

department_errors = []

for code, expected_name in EXPECTED_DEPARTMENTS.items():

    department = Department.objects.filter(
        department_name=expected_name
    ).first()

    if department is None:
        department_errors.append(
            f"{code}: {expected_name} not found"
        )
    else:
        department_map[code] = department
        print(f"✅ {code}: {expected_name}")

if department_errors:

    print()
    print("❌ FAIL - Department problems:")

    for error in department_errors:
        print("   ", error)

    raise SystemExit(1)


# ============================================================
# 4. STUDENT REGISTER NUMBER CHECK
# ============================================================

print()
print("=" * 80)
print("4. STUDENT REGISTER NUMBER COMPATIBILITY")
print("=" * 80)

student_map = {}

student_errors = []

for department_code in EXPECTED_DEPARTMENTS:

    if department_code == "CS":
        prefix = "CS"

    elif department_code == "ENG":
        prefix = "ENG"

    elif department_code == "ECO":
        prefix = "ECO"

    elif department_code == "CHEM":
        prefix = "CHEM"

    elif department_code == "PHY":
        prefix = "PHY"

    for number in range(1, 21):

        register_number = f"{prefix}{number:03d}"

        student = Student.objects.filter(
            register_number=register_number
        ).first()

        if student is None:

            student_errors.append(
                f"Student {register_number} not found"
            )

        else:

            student_map[register_number] = student

            if student.department_id != department_map[
                department_code
            ].id:

                student_errors.append(
                    f"{register_number}: wrong department"
                )


if student_errors:

    print("❌ FAIL - Student compatibility problems:")

    for error in student_errors[:50]:
        print("   ", error)

    if len(student_errors) > 50:
        print(
            f"   ... and {len(student_errors) - 50} more"
        )

    raise SystemExit(1)

print("✅ All 100 expected students exist")
print("✅ All students belong to the correct department")


# ============================================================
# 5. STUDENT SEMESTER CHECK
# ============================================================

print()
print("=" * 80)
print("5. STUDENT SEMESTER COMPATIBILITY")
print("=" * 80)

student_semester_map = {}

student_semester_errors = []

for register_number, student in student_map.items():

    record = StudentSemester.objects.filter(
        student=student,
        semester=semester,
        is_current=True,
    ).first()

    if record is None:

        student_semester_errors.append(
            f"{register_number}: "
            f"current Semester 1 StudentSemester not found"
        )

    else:

        student_semester_map[
            register_number
        ] = record

        if record.semester_id != semester.id:

            student_semester_errors.append(
                f"{register_number}: wrong semester"
            )


if student_semester_errors:

    print("❌ FAIL - StudentSemester problems:")

    for error in student_semester_errors[:50]:
        print("   ", error)

    raise SystemExit(1)

print("✅ All 100 students have current Semester 1 records")


# ============================================================
# 6. SUBJECT CHECK
# ============================================================

print()
print("=" * 80)
print("6. SUBJECT COMPATIBILITY")
print("=" * 80)

expected_subjects = {
    "CS": [
        "CS101",
        "CS102",
        "CS103",
        "CS104",
        "CS105",
    ],

    "ENG": [
        "ENG101",
        "ENG102",
        "ENG103",
        "ENG104",
        "ENG105",
    ],

    "ECO": [
        "ECO101",
        "ECO102",
        "ECO103",
        "ECO104",
        "ECO105",
    ],

    "CHEM": [
        "CHEM101",
        "CHEM102",
        "CHEM103",
        "CHEM104",
        "CHEM105",
    ],

    "PHY": [
        "PHY101",
        "PHY102",
        "PHY103",
        "PHY104",
        "PHY105",
    ],
}

subject_map = {}

subject_errors = []

for department_code, subject_codes in expected_subjects.items():

    for subject_code in subject_codes:

        subject = Subject.objects.filter(
            subject_code=subject_code
        ).first()

        if subject is None:

            subject_errors.append(
                f"{subject_code}: subject not found"
            )

        else:

            subject_map[subject_code] = subject

            if subject.department_id != department_map[
                department_code
            ].id:

                subject_errors.append(
                    f"{subject_code}: wrong department"
                )

            if subject.semester_id != semester.id:

                subject_errors.append(
                    f"{subject_code}: wrong semester"
                )


if subject_errors:

    print("❌ FAIL - Subject compatibility problems:")

    for error in subject_errors[:50]:
        print("   ", error)

    raise SystemExit(1)

print("✅ All 25 subjects exist")
print("✅ All subjects belong to the correct department")
print("✅ All subjects belong to Semester 1")


# ============================================================
# 7. FACULTY CHECK
# ============================================================

print()
print("=" * 80)
print("7. FACULTY COMPATIBILITY")
print("=" * 80)

expected_faculty = {
    "CS": ["FCS001", "FCS002", "FCS003"],
    "ENG": ["FENG001", "FENG002", "FENG003"],
    "ECO": ["FECO001", "FECO002", "FECO003"],
    "CHEM": ["FCHEM001", "FCHEM002", "FCHEM003"],
    "PHY": ["FPHY001", "FPHY002", "FPHY003"],
}

faculty_map = {}

faculty_errors = []

for department_code, faculty_ids in expected_faculty.items():

    for faculty_id in faculty_ids:

        faculty = Faculty.objects.filter(
            faculty_id=faculty_id
        ).first()

        if faculty is None:

            faculty_errors.append(
                f"{faculty_id}: faculty not found"
            )

        else:

            faculty_map[faculty_id] = faculty

            if faculty.department_id != department_map[
                department_code
            ].id:

                faculty_errors.append(
                    f"{faculty_id}: wrong department"
                )


if faculty_errors:

    print("❌ FAIL - Faculty compatibility problems:")

    for error in faculty_errors:
        print("   ", error)

    raise SystemExit(1)

print("✅ All 15 expected faculty exist")
print("✅ All faculty belong to the correct department")


# ============================================================
# 8. SUBJECT -> FACULTY CHECK
# ============================================================

print()
print("=" * 80)
print("8. SUBJECT -> FACULTY ASSIGNMENT CHECK")
print("=" * 80)

subject_faculty_errors = []

for subject_code, subject in subject_map.items():

    if subject.faculty_id is None:

        subject_faculty_errors.append(
            f"{subject_code}: no faculty assigned"
        )

        continue

    faculty = subject.faculty

    if faculty is None:

        subject_faculty_errors.append(
            f"{subject_code}: assigned faculty does not exist"
        )

    elif faculty.department_id != subject.department_id:

        subject_faculty_errors.append(
            f"{subject_code}: faculty belongs to wrong department"
        )


if subject_faculty_errors:

    print("❌ FAIL - Subject/faculty assignment problems:")

    for error in subject_faculty_errors:
        print("   ", error)

    raise SystemExit(1)

print("✅ All 25 subjects have valid faculty assignments")


# ============================================================
# 9. EXCEL ATTENDANCE REFERENCE CHECK
# ============================================================

print()
print("=" * 80)
print("9. EXCEL ATTENDANCE REFERENCES")
print("=" * 80)

ws = wb["Attendance"]

rows = ws.iter_rows(values_only=True)

header = next(rows)

columns = {
    str(value).strip(): index
    for index, value in enumerate(header)
}

required_columns = {
    "id",
    "student_semester",
    "subject",
    "day_order_period",
    "faculty",
    "date",
    "status",
}

missing = required_columns - set(columns)

if missing:

    print("❌ FAIL - Missing Attendance columns:")

    for column in sorted(missing):
        print("   ", column)

    raise SystemExit(1)

print("✅ Attendance columns are compatible")


# ============================================================
# CHECK ATTENDANCE STUDENTS / SUBJECTS / FACULTY
# ============================================================

reference_errors = []
checked = 0

for row_number, row in enumerate(rows, start=2):

    checked += 1

    student_register = str(
        row[columns["student_semester"]]
    ).strip().upper()

    subject_code = str(
        row[columns["subject"]]
    ).strip().upper()

    faculty_id = str(
        row[columns["faculty"]]
    ).strip().upper()

    if student_register not in student_semester_map:

        reference_errors.append(
            f"Row {row_number}: "
            f"student {student_register} not found"
        )

    if subject_code not in subject_map:

        reference_errors.append(
            f"Row {row_number}: "
            f"subject {subject_code} not found"
        )

    if faculty_id not in faculty_map:

        reference_errors.append(
            f"Row {row_number}: "
            f"faculty {faculty_id} not found"
        )

    if len(reference_errors) >= 30:
        break


if reference_errors:

    print("❌ FAIL - Excel references do not match database:")

    for error in reference_errors:
        print("   ", error)

    raise SystemExit(1)

print(f"Attendance references checked: {checked}")
print("✅ Every Excel student reference exists in Django")
print("✅ Every Excel subject reference exists in Django")
print("✅ Every Excel faculty reference exists in Django")


# ============================================================
# FINAL RESULT
# ============================================================

wb.close()

print()
print("=" * 80)
print("FINAL DATABASE COMPATIBILITY RESULT")
print("=" * 80)

print()
print("🎉 PASS - ATTENDANCE DATASET IS COMPATIBLE WITH DJANGO")
print()
print("Verified:")
print("  ✅ Semester 1 exists")
print("  ✅ All 5 departments exist")
print("  ✅ All 100 students exist")
print("  ✅ All 100 current StudentSemester records exist")
print("  ✅ All 25 subjects exist")
print("  ✅ All 15 faculty exist")
print("  ✅ Subject departments are correct")
print("  ✅ Faculty departments are correct")
print("  ✅ Subject faculty assignments are valid")
print("  ✅ Excel student references are valid")
print("  ✅ Excel subject references are valid")
print("  ✅ Excel faculty references are valid")
print()
print("READ-ONLY AUDIT COMPLETE")
print("NO DATABASE CHANGES WERE MADE")
print("=" * 80)

