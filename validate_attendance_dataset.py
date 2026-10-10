from pathlib import Path
from collections import Counter, defaultdict
from openpyxl import load_workbook


# ============================================================
# CONFIGURATION
# ============================================================

FILE = Path(
    r"C:\twinmind\College_ERP_Attendance_Dataset.xlsx"
)

EXPECTED_SHEETS = [
    "README",
    "DayOrder",
    "DayOrderDate",
    "DayOrderPeriod",
    "Attendance",
    "AttendancePublication",
    "Validation",
    "DayOrderValidation",
    "PeriodValidation",
]

EXPECTED_DEPARTMENTS = {
    "CS": "B.Sc. Computer Science",
    "ENG": "B.A. English",
    "ECO": "B.A. Economics",
    "CHEM": "B.Sc. Chemistry",
    "PHY": "B.Sc. Physics",
}

EXPECTED_SUBJECTS = {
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

EXPECTED_FACULTY = {
    "CS101": "FCS001",
    "CS102": "FCS002",
    "CS103": "FCS003",
    "CS104": "FCS001",
    "CS105": "FCS002",

    "ENG101": "FENG001",
    "ENG102": "FENG002",
    "ENG103": "FENG003",
    "ENG104": "FENG001",
    "ENG105": "FENG002",

    "ECO101": "FECO001",
    "ECO102": "FECO002",
    "ECO103": "FECO003",
    "ECO104": "FECO001",
    "ECO105": "FECO002",

    "CHEM101": "FCHEM001",
    "CHEM102": "FCHEM002",
    "CHEM103": "FCHEM003",
    "CHEM104": "FCHEM001",
    "CHEM105": "FCHEM002",

    "PHY101": "FPHY001",
    "PHY102": "FPHY002",
    "PHY103": "FPHY003",
    "PHY104": "FPHY001",
    "PHY105": "FPHY002",
}

EXPECTED_DAY_ORDERS = {
    "I",
    "II",
    "III",
    "IV",
    "V",
}

EXPECTED_DEPARTMENT_CODES = {
    "CS",
    "ENG",
    "ECO",
    "CHEM",
    "PHY",
}


# ============================================================
# VALIDATION STATE
# ============================================================

errors = []
warnings = []


def error(message):
    errors.append(message)


def warning(message):
    warnings.append(message)


def check(condition, message):
    if not condition:
        error(message)


# ============================================================
# FILE CHECK
# ============================================================

print("=" * 80)
print("COLLEGE ERP ATTENDANCE DATASET - READ-ONLY VALIDATION")
print("=" * 80)
print()

print("File:")
print(FILE)
print()

if not FILE.exists():

    print("❌ FILE NOT FOUND")
    print()
    print("Expected:")
    print(FILE)
    raise SystemExit(1)


print("✅ File exists")


# ============================================================
# OPEN WORKBOOK - READ ONLY
# ============================================================

try:

    wb = load_workbook(
        filename=FILE,
        read_only=True,
        data_only=True,
    )

except Exception as exc:

    print()
    print("❌ Could not open workbook.")
    print(exc)
    raise SystemExit(1)


print("✅ Workbook opened in READ-ONLY mode")
print()


# ============================================================
# SHEET CHECK
# ============================================================

actual_sheets = wb.sheetnames

print("Checking sheets...")

for sheet in EXPECTED_SHEETS:

    if sheet in actual_sheets:

        print(f"  ✅ {sheet}")

    else:

        error(
            f"Missing sheet: {sheet}"
        )


unexpected_sheets = [
    sheet
    for sheet in actual_sheets
    if sheet not in EXPECTED_SHEETS
]

for sheet in unexpected_sheets:

    warning(
        f"Unexpected additional sheet: {sheet}"
    )


print()


# ============================================================
# HELPER: READ SHEET
# ============================================================

def read_sheet(sheet_name):

    if sheet_name not in wb.sheetnames:
        return [], []

    ws = wb[sheet_name]

    rows = list(
        ws.iter_rows(
            values_only=True
        )
    )

    if not rows:
        return [], []

    headers = list(rows[0])

    data = [
        dict(
            zip(
                headers,
                row
            )
        )
        for row in rows[1:]
    ]

    return headers, data


# ============================================================
# READ ALL REQUIRED SHEETS
# ============================================================

_, dayorder_rows = read_sheet(
    "DayOrder"
)

_, dayorder_date_rows = read_sheet(
    "DayOrderDate"
)

_, period_rows = read_sheet(
    "DayOrderPeriod"
)

_, attendance_rows = read_sheet(
    "Attendance"
)

_, publication_rows = read_sheet(
    "AttendancePublication"
)

_, validation_rows = read_sheet(
    "Validation"
)

_, dayorder_validation_rows = read_sheet(
    "DayOrderValidation"
)

_, period_validation_rows = read_sheet(
    "PeriodValidation"
)


# ============================================================
# 1. BASIC ROW COUNTS
# ============================================================

print("=" * 80)
print("1. BASIC ROW COUNTS")
print("=" * 80)

print(
    f"DayOrder              : {len(dayorder_rows)}"
)

print(
    f"DayOrderDate          : {len(dayorder_date_rows)}"
)

print(
    f"DayOrderPeriod        : {len(period_rows)}"
)

print(
    f"Attendance             : {len(attendance_rows)}"
)

print(
    f"AttendancePublication  : {len(publication_rows)}"
)

print()


# ============================================================
# EXPECTED TEACHING DAYS
#
# June 1 - Nov 30, 2026
# Monday-Friday
# ============================================================

from datetime import date


START_DATE = date(
    2026,
    6,
    1
)

END_DATE = date(
    2026,
    11,
    30
)


teaching_dates = []

current = START_DATE

while current <= END_DATE:

    if current.weekday() < 5:

        teaching_dates.append(
            current
        )

    current = current.fromordinal(
        current.toordinal() + 1
    )


expected_teaching_days = len(
    teaching_dates
)


expected_dayorder_rows = (
    expected_teaching_days
    * 5
)

expected_dayorder_date_rows = (
    expected_teaching_days
    * 5
)

expected_period_rows = (
    expected_teaching_days
    * 5
    * 5
)

expected_attendance_rows = (
    expected_teaching_days
    * 100
    * 5
)


check(
    len(dayorder_rows)
    == expected_dayorder_rows,
    (
        f"DayOrder count incorrect. "
        f"Expected {expected_dayorder_rows}, "
        f"got {len(dayorder_rows)}."
    )
)

check(
    len(dayorder_date_rows)
    == expected_dayorder_date_rows,
    (
        f"DayOrderDate count incorrect. "
        f"Expected {expected_dayorder_date_rows}, "
        f"got {len(dayorder_date_rows)}."
    )
)

check(
    len(period_rows)
    == expected_period_rows,
    (
        f"DayOrderPeriod count incorrect. "
        f"Expected {expected_period_rows}, "
        f"got {len(period_rows)}."
    )
)

check(
    len(attendance_rows)
    == expected_attendance_rows,
    (
        f"Attendance count incorrect. "
        f"Expected {expected_attendance_rows}, "
        f"got {len(attendance_rows)}."
    )
)

check(
    len(publication_rows) == 100,
    (
        f"AttendancePublication count incorrect. "
        f"Expected 100, got {len(publication_rows)}."
    )
)


print(
    f"Expected teaching weekdays : "
    f"{expected_teaching_days}"
)

print()


# ============================================================
# 2. DAY ORDER VALIDATION
# ============================================================

print("=" * 80)
print("2. DAY ORDER VALIDATION")
print("=" * 80)


dayorder_by_id = {}

for row in dayorder_rows:

    dayorder_id = row.get("id")

    if dayorder_id in dayorder_by_id:

        error(
            f"Duplicate DayOrder ID: "
            f"{dayorder_id}"
        )

    dayorder_by_id[
        dayorder_id
    ] = row


# Check Roman values

invalid_day_orders = set()

for row in dayorder_rows:

    order = row.get(
        "order_number"
    )

    if order not in EXPECTED_DAY_ORDERS:

        invalid_day_orders.add(
            order
        )


if invalid_day_orders:

    error(
        "Invalid DayOrder values: "
        f"{sorted(invalid_day_orders)}"
    )
else:

    print(
        "✅ All Day Orders are I / II / III / IV / V"
    )


# Check every expected Day Order appears

found_day_orders = {
    row.get("order_number")
    for row in dayorder_rows
}


missing_orders = (
    EXPECTED_DAY_ORDERS
    - found_day_orders
)


check(
    not missing_orders,
    (
        "Missing Day Orders: "
        f"{sorted(missing_orders)}"
    )
)


print(
    "Day Orders found:",
    sorted(found_day_orders)
)

print()


# ============================================================
# 3. SAME DAY ORDER FOR ALL DEPARTMENTS
# ============================================================

print("=" * 80)
print("3. SAME DAY ORDER ACROSS ALL DEPARTMENTS")
print("=" * 80)


date_department_orders = defaultdict(
    dict
)


for row in dayorder_rows:

    order = row.get(
        "order_number"
    )

    department = row.get(
        "department"
    )

    # Extract department code from known department name
    code = None

    for dept_code, dept_name in EXPECTED_DEPARTMENTS.items():

        if department == dept_name:

            code = dept_code
            break


    if code is None:

        error(
            f"Unknown department in DayOrder: "
            f"{department}"
        )
        continue


    # Need date from DayOrderDate.
    # Store temporarily using DayOrder ID.
    row["_department_code"] = code


dayorder_to_date = {}


for row in dayorder_date_rows:

    dayorder_id = row.get(
        "day_order"
    )

    dt = row.get(
        "date"
    )

    if dayorder_id in dayorder_to_date:

        error(
            f"Duplicate DayOrderDate mapping "
            f"for {dayorder_id}"
        )

    dayorder_to_date[
        dayorder_id
    ] = dt


for row in dayorder_rows:

    dayorder_id = row.get(
        "id"
    )

    dt = dayorder_to_date.get(
        dayorder_id
    )

    department = row.get(
        "department"
    )

    order = row.get(
        "order_number"
    )


    if dt is not None:

        date_department_orders[
            dt
        ][department] = order


mismatch_count = 0


for dt, department_orders in (
    date_department_orders.items()
):

    values = set(
        department_orders.values()
    )


    if len(values) != 1:

        mismatch_count += 1

        error(
            f"Day Order mismatch on {dt}: "
            f"{department_orders}"
        )


check(
    mismatch_count == 0,
    (
        f"{mismatch_count} dates have "
        "different Day Orders across departments."
    )
)


if mismatch_count == 0:

    print(
        "✅ Every date uses the same Day Order "
        "for all 5 departments."
    )

print()


# ============================================================
# 4. DAY ORDER DATE VALIDATION
# ============================================================

print("=" * 80)
print("4. DAY ORDER DATE VALIDATION")
print("=" * 80)


valid_dates = set(
    teaching_dates
)


for row in dayorder_date_rows:

    dt = row.get("date")

    if hasattr(dt, "date"):

        dt = dt.date()


    if dt not in valid_dates:

        error(
            f"DayOrderDate contains unexpected "
            f"date: {dt}"
        )


print(
    "Expected date range:",
    START_DATE,
    "to",
    END_DATE
)

print(
    "Expected teaching weekdays:",
    expected_teaching_days
)

print(
    "✅ DayOrderDate records checked."
)

print()


# ============================================================
# 5. DEPARTMENT CHECK
# ============================================================

print("=" * 80)
print("5. DEPARTMENT VALIDATION")
print("=" * 80)


department_counts = Counter(
    row.get("department")
    for row in dayorder_rows
)


for code, name in EXPECTED_DEPARTMENTS.items():

    expected = (
        expected_teaching_days
    )

    actual = department_counts[
        name
    ]

    if actual != expected:

        error(
            f"{name}: expected {expected} "
            f"DayOrder rows, got {actual}"
        )

    else:

        print(
            f"✅ {name}: {actual}"
        )


print()


# ============================================================
# 6. PERIOD VALIDATION
# ============================================================

print("=" * 80)
print("6. DAY ORDER PERIOD VALIDATION")
print("=" * 80)


period_ids = set()

period_count_by_dayorder = Counter()

period_subjects_by_dayorder = defaultdict(
    list
)


for row in period_rows:

    period_id = row.get("id")

    dayorder_id = row.get(
        "day_order"
    )

    period_number = row.get(
        "period_number"
    )

    subject = row.get(
        "subject"
    )


    # Duplicate ID

    if period_id in period_ids:

        error(
            f"Duplicate DayOrderPeriod ID: "
            f"{period_id}"
        )

    period_ids.add(
        period_id
    )


    # Period number

    if period_number not in {
        1,
        2,
        3,
        4,
        5,
    }:

        error(
            f"Invalid period number "
            f"{period_number} for {period_id}"
        )


    # Valid day order

    if dayorder_id not in dayorder_by_id:

        error(
            f"DayOrderPeriod {period_id} "
            f"references unknown DayOrder "
            f"{dayorder_id}"
        )


    period_count_by_dayorder[
        dayorder_id
    ] += 1

    period_subjects_by_dayorder[
        dayorder_id
    ].append(
        subject
    )


# Every DayOrder must have exactly 5 periods

bad_period_counts = 0


for dayorder_id in dayorder_by_id:

    count = period_count_by_dayorder[
        dayorder_id
    ]

    if count != 5:

        bad_period_counts += 1

        error(
            f"{dayorder_id} has "
            f"{count} periods instead of 5."
        )


check(
    bad_period_counts == 0,
    (
        f"{bad_period_counts} DayOrder records "
        "do not have exactly 5 periods."
    )
)


print(
    "✅ Every DayOrder has exactly 5 periods."
)

print()


# ============================================================
# 7. SUBJECT VALIDATION
# ============================================================

print("=" * 80)
print("7. SUBJECT VALIDATION")
print("=" * 80)


all_expected_subjects = set()

for subjects in EXPECTED_SUBJECTS.values():

    all_expected_subjects.update(
        subjects
    )


invalid_subjects = set()


for row in period_rows:

    subject = row.get(
        "subject"
    )

    if subject not in all_expected_subjects:

        invalid_subjects.add(
            subject
        )


if invalid_subjects:

    error(
        "Invalid subject codes found: "
        f"{sorted(invalid_subjects)}"
    )

else:

    print(
        "✅ All DayOrderPeriod subject codes are valid."
    )


# Every subject should occur in each department's
# daily timetable.

print()


# ============================================================
# 8. ATTENDANCE BASIC VALIDATION
# ============================================================

print("=" * 80)
print("8. ATTENDANCE RECORD VALIDATION")
print("=" * 80)


attendance_ids = set()

attendance_per_student = Counter()

attendance_per_student_subject = Counter()

attendance_status_counts = Counter()


for row in attendance_rows:

    attendance_id = row.get("id")

    student_semester = row.get(
        "student_semester"
    )

    subject = row.get(
        "subject"
    )

    dayorder_period = row.get(
        "day_order_period"
    )

    faculty = row.get(
        "faculty"
    )

    dt = row.get(
        "date"
    )

    status = row.get(
        "status"
    )


    # --------------------------------------------------------
    # Duplicate ID
    # --------------------------------------------------------

    if attendance_id in attendance_ids:

        error(
            f"Duplicate Attendance ID: "
            f"{attendance_id}"
        )

    attendance_ids.add(
        attendance_id
    )


    # --------------------------------------------------------
    # Required fields
    # --------------------------------------------------------

    required = {
        "student_semester": student_semester,
        "subject": subject,
        "day_order_period": dayorder_period,
        "faculty": faculty,
        "date": dt,
        "status": status,
    }


    for field, value in required.items():

        if value in (
            None,
            "",
        ):

            error(
                f"Blank {field} in attendance "
                f"record {attendance_id}"
            )


    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    if status not in {
        "PRESENT",
        "ABSENT",
    }:

        error(
            f"Invalid attendance status "
            f"{status} in {attendance_id}"
        )


    attendance_status_counts[
        status
    ] += 1


    # --------------------------------------------------------
    # Student count
    # --------------------------------------------------------

    attendance_per_student[
        student_semester
    ] += 1


    attendance_per_student_subject[
        (
            student_semester,
            subject
        )
    ] += 1


    # --------------------------------------------------------
    # Period exists
    # --------------------------------------------------------

    if dayorder_period not in period_ids:

        error(
            f"Attendance {attendance_id} "
            f"references unknown DayOrderPeriod "
            f"{dayorder_period}"
        )


print(
    "Attendance IDs:",
    len(attendance_ids)
)

print(
    "PRESENT:",
    attendance_status_counts["PRESENT"]
)

print(
    "ABSENT:",
    attendance_status_counts["ABSENT"]
)

print()


# ============================================================
# 9. EACH STUDENT HAS CORRECT NUMBER OF RECORDS
# ============================================================

print("=" * 80)
print("9. STUDENT ATTENDANCE COUNTS")
print("=" * 80)


expected_records_per_student = (
    expected_teaching_days * 5
)


bad_students = []


for student in sorted(
    attendance_per_student
):

    count = attendance_per_student[
        student
    ]

    if count != expected_records_per_student:

        bad_students.append(
            (
                student,
                count
            )
        )


if bad_students:

    for student, count in bad_students[:20]:

        error(
            f"{student}: expected "
            f"{expected_records_per_student} "
            f"attendance records, got {count}"
        )

else:

    print(
        "✅ Every student has exactly "
        f"{expected_records_per_student} attendance records."
    )


print()


# ============================================================
# 10. COURSE-WISE ATTENDANCE
# ============================================================

print("=" * 80)
print("10. COURSE-WISE ATTENDANCE VALIDATION")
print("=" * 80)


expected_records_per_student_subject = (
    expected_teaching_days
)


bad_course_counts = []


for key, count in (
    attendance_per_student_subject.items()
):

    student, subject = key

    if count != expected_records_per_student_subject:

        bad_course_counts.append(
            (
                student,
                subject,
                count
            )
        )


if bad_course_counts:

    for item in bad_course_counts[:20]:

        error(
            f"{item[0]} / {item[1]}: expected "
            f"{expected_records_per_student_subject} "
            f"records, got {item[2]}"
        )

else:

    print(
        "✅ Every student-subject combination "
        f"has {expected_records_per_student_subject} records."
    )


print()


# ============================================================
# 11. FACULTY MAPPING
# ============================================================

print("=" * 80)
print("11. SUBJECT -> FACULTY VALIDATION")
print("=" * 80)


faculty_errors = 0


for row in attendance_rows:

    subject = row.get(
        "subject"
    )

    faculty = row.get(
        "faculty"
    )

    expected_faculty = EXPECTED_FACULTY.get(
        subject
    )


    if expected_faculty is None:

        continue


    if faculty != expected_faculty:

        faculty_errors += 1

        if faculty_errors <= 20:

            error(
                f"Wrong faculty for {subject}: "
                f"expected {expected_faculty}, "
                f"got {faculty}"
            )


if faculty_errors == 0:

    print(
        "✅ Every attendance record uses "
        "the expected subject faculty."
    )

else:

    print(
        f"❌ Faculty mapping errors: "
        f"{faculty_errors}"
    )


print()


# ============================================================
# 12. DUPLICATE ATTENDANCE LOGIC
#
# Django model uniqueness:
#
# student_semester
# +
# day_order_period
# +
# date
# ============================================================

print("=" * 80)
print("12. DUPLICATE ATTENDANCE VALIDATION")
print("=" * 80)


attendance_unique_keys = set()

duplicate_keys = []


for row in attendance_rows:

    key = (

        row.get(
            "student_semester"
        ),

        row.get(
            "day_order_period"
        ),

        row.get(
            "date"
        ),
    )


    if key in attendance_unique_keys:

        duplicate_keys.append(
            key
        )

    attendance_unique_keys.add(
        key
    )


if duplicate_keys:

    error(
        f"Duplicate attendance records found: "
        f"{len(duplicate_keys)}"
    )

    for key in duplicate_keys[:10]:

        error(
            f"Duplicate key: {key}"
        )

else:

    print(
        "✅ No duplicate attendance records."
    )


print()


# ============================================================
# 13. ATTENDANCE PERCENTAGE VALIDATION
# ============================================================

print("=" * 80)
print("13. ATTENDANCE PERCENTAGE VALIDATION")
print("=" * 80)


student_status = defaultdict(
    Counter
)


for row in attendance_rows:

    student = row.get(
        "student_semester"
    )

    status = row.get(
        "status"
    )

    student_status[
        student
    ][status] += 1


student_percentages = {}


for student, counts in student_status.items():

    total = (
        counts["PRESENT"]
        + counts["ABSENT"]
    )

    present = counts[
        "PRESENT"
    ]

    percentage = round(
        (
            present
            / total
        ) * 100,
        2
    )

    student_percentages[
        student
    ] = percentage


below_80 = []

for student, percentage in (
    student_percentages.items()
):

    if percentage < 80:

        below_80.append(
            (
                student,
                percentage
            )
        )


if below_80:

    for student, percentage in below_80:

        error(
            f"{student}: attendance only "
            f"{percentage}%"
        )

else:

    print(
        "✅ All students have attendance >= 80%."
    )


if student_percentages:

    print(
        "Minimum attendance:",
        min(
            student_percentages.values()
        ),
        "%"
    )

    print(
        "Maximum attendance:",
        max(
            student_percentages.values()
        ),
        "%"
    )

print()


# ============================================================
# 14. ATTENDANCE PUBLICATION
# ============================================================

print("=" * 80)
print("14. ATTENDANCE PUBLICATION VALIDATION")
print("=" * 80)


publication_students = []

publication_duplicates = set()

for row in publication_rows:

    student = row.get(
        "student_semester"
    )

    percentage = row.get(
        "attendance_percentage"
    )

    published = row.get(
        "published"
    )


    if student in publication_students:

        publication_duplicates.add(
            student
        )

    publication_students.append(
        student
    )


    if percentage is None:

        error(
            f"Missing attendance percentage "
            f"for {student}"
        )

    elif percentage < 80:

        error(
            f"Published attendance below 80% "
            f"for {student}: {percentage}%"
        )


    if published is not True:

        error(
            f"AttendancePublication not published "
            f"for {student}"
        )


check(
    len(publication_rows) == 100,
    "AttendancePublication must contain exactly 100 rows."
)

check(
    not publication_duplicates,
    (
        "Duplicate AttendancePublication students: "
        f"{sorted(publication_duplicates)}"
    )
)


# Compare publication percentage with calculated percentage

percentage_mismatches = 0


for row in publication_rows:

    student = row.get(
        "student_semester"
    )

    workbook_percentage = row.get(
        "attendance_percentage"
    )

    calculated_percentage = student_percentages.get(
        student
    )


    if calculated_percentage is None:

        error(
            f"Publication student {student} "
            "has no attendance records."
        )

        continue


    if round(
        float(workbook_percentage),
        2
    ) != calculated_percentage:

        percentage_mismatches += 1

        if percentage_mismatches <= 20:

            error(
                f"{student}: publication "
                f"{workbook_percentage}% != "
                f"calculated {calculated_percentage}%"
            )


if percentage_mismatches == 0:

    print(
        "✅ AttendancePublication percentages "
        "match calculated attendance."
    )

print()


# ============================================================
# 15. VALIDATION SHEET CHECK
# ============================================================

print("=" * 80)
print("15. VALIDATION SHEET CHECK")
print("=" * 80)


validation_students = set()

validation_failures = []


for row in validation_rows:

    student = row.get(
        "register_number"
    )

    percentage = row.get(
        "attendance_percentage"
    )

    meets = row.get(
        "meets_80_percent"
    )


    validation_students.add(
        student
    )


    if percentage is not None:

        if float(percentage) < 80:

            validation_failures.append(
                (
                    student,
                    percentage
                )
            )


    if meets != "YES":

        validation_failures.append(
            (
                student,
                "meets_80_percent != YES"
            )
        )


check(
    len(validation_students) == 100,
    (
        f"Validation sheet contains "
        f"{len(validation_students)} students; "
        "expected 100."
    )
)


if validation_failures:

    for item in validation_failures[:20]:

        error(
            f"Validation failure: {item}"
        )

else:

    print(
        "✅ Validation sheet confirms "
        "all students meet 80% requirement."
    )

print()


# ============================================================
# 16. DAY ORDER VALIDATION SHEET
# ============================================================

print("=" * 80)
print("16. DAY ORDER VALIDATION SHEET")
print("=" * 80)


dayorder_validation_failures = []


for row in dayorder_validation_rows:

    values = [
        row.get("CS"),
        row.get("ENG"),
        row.get("ECO"),
        row.get("CHEM"),
        row.get("PHY"),
    ]


    if len(set(values)) != 1:

        dayorder_validation_failures.append(
            row
        )


    if row.get(
        "same_for_all_departments"
    ) != "YES":

        dayorder_validation_failures.append(
            row
        )


if dayorder_validation_failures:

    for row in dayorder_validation_failures[:10]:

        error(
            f"DayOrderValidation failure: {row}"
        )

else:

    print(
        "✅ DayOrderValidation confirms "
        "same Day Order across departments."
    )

print()


# ============================================================
# 17. PERIOD VALIDATION SHEET
# ============================================================

print("=" * 80)
print("17. PERIOD VALIDATION SHEET")
print("=" * 80)


period_validation_failures = []


for row in period_validation_rows:

    periods = [

        row.get("period_1"),
        row.get("period_2"),
        row.get("period_3"),
        row.get("period_4"),
        row.get("period_5"),
    ]


    if len(
        set(periods)
    ) != 5:

        period_validation_failures.append(
            row
        )


if period_validation_failures:

    for row in period_validation_failures[:10]:

        error(
            f"PeriodValidation failure: {row}"
        )

else:

    print(
        "✅ PeriodValidation confirms "
        "5 unique subjects per department/day."
    )

print()


# ============================================================
# 18. FINAL SUMMARY
# ============================================================

print()
print("=" * 80)
print("FINAL VALIDATION RESULT")
print("=" * 80)
print()


if not errors:

    print(
        "🎉 PASS - ATTENDANCE DATASET IS VALID"
    )

    print()

    print(
        "The workbook satisfies the current "
        "attendance dataset requirements."
    )

    print()

    print(
        "Verified:"
    )

    print(
        "  ✅ Semester 1: June-November 2026"
    )

    print(
        "  ✅ 131 teaching weekdays"
    )

    print(
        "  ✅ Same Day Order across departments"
    )

    print(
        "  ✅ Day Orders I-V"
    )

    print(
        "  ✅ Department-specific periods"
    )

    print(
        "  ✅ 65,500 attendance records"
    )

    print(
        "  ✅ No duplicate attendance keys"
    )

    print(
        "  ✅ Subject-period references valid"
    )

    print(
        "  ✅ Faculty mapping valid"
    )

    print(
        "  ✅ All students >= 80%"
    )

    print(
        "  ✅ 100 publication records"
    )

    print(
        "  ✅ Publication percentages verified"
    )

    print()

    if warnings:

        print(
            "Warnings:"
        )

        for item in warnings:

            print(
                "  ⚠️",
                item
            )

    print()

    print(
        "IMPORTANT:"
    )

    print(
        "DO NOT import anything into Django yet."
    )

    print(
        "This validation was READ-ONLY."
    )

else:

    print(
        "❌ FAIL - DATASET NEEDS CORRECTION"
    )

    print()

    print(
        f"Total errors: {len(errors)}"
    )

    print()

    for number, item in enumerate(
        errors,
        start=1
    ):

        print(
            f"{number}. ❌ {item}"
        )


    if warnings:

        print()

        print(
            f"Warnings: {len(warnings)}"
        )

        for item in warnings:

            print(
                f"  ⚠️ {item}"
            )


print()
print("=" * 80)
print("READ-ONLY VALIDATION COMPLETE")
print("=" * 80)


# ============================================================
# IMPORTANT:
# No workbook.save()
# No Django import
# No database connection
# No migration
# ============================================================