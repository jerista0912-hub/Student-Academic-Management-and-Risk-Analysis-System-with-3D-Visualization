from openpyxl import Workbook
from random import randint

wb = Workbook()
wb.remove(wb.active)

# ---------------- Faculty Sheet ----------------
ws_faculty = wb.create_sheet("Faculty")
ws_faculty.append([
    "faculty_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "department_name",
    "designation",
    "profile_photo"
])

faculty_data = [
    ["FAC001","Arun","Kumar","arun.kumar@college.edu","9901609742","B.Sc.Computer Science","Assistant Professor",""],
    ["FAC002","Pandi","Usha","pandi.usha@college.edu","9870956490","B.Sc.Computer Science","Assistant Professor",""],
    ["FAC003","Harini","Raj","harini.raj@college.edu","9926216687","B.Sc.Psychology","Assistant Professor",""],
    ["FAC004","Ashmi","Devi","ashmi.devi@college.edu","9872366655","B.Sc.Psychology","Assistant Professor",""],
    ["FAC005","Vijay","Kannan","vijay.kannan@college.edu","9769119317","B.Sc.Chemistry","Assistant Professor",""],
    ["FAC006","Meena","Lakshmi","meena.lakshmi@college.edu","9688028925","B.Sc.Chemistry","Assistant Professor",""],
    ["FAC007","Suresh","Babu","suresh.babu@college.edu","9696343724","B.A.English","Assistant Professor",""],
    ["FAC008","Divya","Priya","divya.priya@college.edu","9111700067","B.A.English","Assistant Professor",""],
    ["FAC009","Karthik","Raman","karthik.raman@college.edu","9459796491","B.Sc.Physics","Assistant Professor",""],
    ["FAC010","Nisha","Selvi","nisha.selvi@college.edu","9779500286","B.Sc.Physics","Assistant Professor",""],
    ["FAC011","Ravi","Shankar","ravi.shankar@college.edu","9270802961","B.A.Economics","Assistant Professor",""],
    ["FAC012","Anitha","Mary","anitha.mary@college.edu","9640768263","B.A.Economics","Assistant Professor",""],
    ["FAC013","Punitha","Mary","punitha@college.edu","9456789836","B.Sc.Computer Science","Assistant Professor",""],
    ["FAC014","Anbila","Dafo","anbila@gmail.com","8765487698","B.Sc.Computer Science","Assistant Professor",""],
    ["FAC015","Magesh","Kumar","mage@gmail.com","7589345679","B.Sc.Psychology","Assistant Professor",""],
    ["FAC016","Farina","Gopal","farin@gmail.com","9875345678","B.Sc.Psychology","Assistant Professor",""],
    ["FAC017","Daniel","Sundharam","daniel@College.edu","8974648990","B.Sc.Chemistry","Assistant Professor",""],
    ["FAC018","Kanmani","Arockiyam","Kan.Aroc@College.edu","7895678763","B.Sc.Chemistry","Assistant Professor",""],
    ["FAC019","Marclin","Vincent","marc.vin@College.edu","8975674357","B.A.Economics","Assistant Professor",""],
    ["FAC020","Mistica","Delci","mist.spel@College.edu","8769873467","B.A.Economics","Assistant Professor",""],
    ["FAC021","Viyaan","Josh","viya.josh@College.edu","7689456789","B.Sc.Physics","Assistant Professor",""],
    ["FAC022","Bibiyana","Josh","bibi.josh@College.edu","9876980945","B.Sc.Physics","Assistant Professor",""],
    ["FAC023","Harsha","Rani","harsh.ra@College.edu","8790567890","B.A.English","Assistant Professor",""],
    ["FAC024","Jeya","Gopal","jeya.gop@College.edu","7890564349","B.A.English","Assistant Professor",""]
]

faculty_ids = []
for row in faculty_data:
    faculty_ids.append(row[0])
    ws_faculty.append(row)

# ---------------- Subjects Sheet ----------------
ws_subjects = wb.create_sheet("Subjects")
ws_subjects.append([
    "subject_code",
    "subject_name",
    "department_name",
    "semester_no",
    "credits",
    "faculty_id"
])

subject_data = {
    "B.Sc.Computer Science": [
        "Programming Fundamentals",
        "Mathematics I",
        "Computer Organization",
        "Digital Logic",
        "Communication Skills"
    ],
    "B.Sc.Psychology": [
        "Introduction to Psychology",
        "Cognitive Psychology",
        "Developmental Psychology",
        "Social Psychology",
        "Statistics for Psychology"
    ],
    "B.Sc.Chemistry": [
        "Inorganic Chemistry",
        "Organic Chemistry",
        "Physical Chemistry",
        "Analytical Chemistry",
        "Chemistry Lab"
    ],
    "B.A.English": [
        "English Literature",
        "Grammar",
        "Poetry",
        "Drama",
        "Communication English"
    ],
    "B.Sc.Physics": [
        "Mechanics",
        "Electricity",
        "Optics",
        "Thermodynamics",
        "Physics Lab"
    ],
    "B.A.Economics": [
        "Microeconomics",
        "Macroeconomics",
        "Statistics",
        "Indian Economy",
        "Banking"
    ]
}

subject_codes = {}
code = 101

for dept in subject_data:
    subject_codes[dept] = []
    dept_faculty = [f for f in faculty_ids if faculty_data[faculty_ids.index(f)][5] == dept]

    for idx, subject in enumerate(subject_data[dept]):
        subject_code = f"SUB{code}"
        code += 1
        subject_codes[dept].append(subject_code)

        ws_subjects.append([
            subject_code,
            subject,
            dept,
            1,
            4,
            dept_faculty[idx % len(dept_faculty)]
        ])

# ---------------- Marks Sheet ----------------
ws_marks = wb.create_sheet("Marks")
ws_marks.append([
    "student_register_number",
    "subject_code",
    "faculty_id",
    "internal_mark",
    "quiz_mark",
    "assignment_mark",
    "class_performance",
    "semester_mark",
    "maximum_marks"
])

student_counts = {
    "B.Sc.Computer Science": 30,
    "B.Sc.Psychology": 20,
    "B.Sc.Chemistry": 30,
    "B.A.English": 40,
    "B.Sc.Physics": 20,
    "B.A.Economics": 25
}

exam_report = []

for dept, count in student_counts.items():
    prefix = {
        "B.Sc.Computer Science": "CS",
        "B.Sc.Psychology": "PS",
        "B.Sc.Chemistry": "CH",
        "B.A.English": "EN",
        "B.Sc.Physics": "PH",
        "B.A.Economics": "EC"
    }[dept]

    dept_faculty = [f for f in faculty_ids if faculty_data[faculty_ids.index(f)][5] == dept]

    for i in range(1, count + 1):
        register_number = f"24{prefix}{i:03d}"
        total_marks = 0

        for idx, subject_code in enumerate(subject_codes[dept]):
            internal_mark = randint(20, 40)
            quiz_mark = randint(5, 10)
            assignment_mark = randint(3, 5)
            class_performance = randint(3, 5)
            semester_mark = randint(25, 60)

            internal_total = internal_mark + quiz_mark + assignment_mark + class_performance
            converted_internal = round((internal_total / 60) * 40, 2)
            final_total = round(converted_internal + semester_mark, 2)

            total_marks += final_total

            ws_marks.append([
                register_number,
                subject_code,
                dept_faculty[idx % len(dept_faculty)],
                internal_mark,
                quiz_mark,
                assignment_mark,
                class_performance,
                semester_mark,
                100
            ])

        exam_report.append([
            register_number,
            1,
            round(total_marks / 5, 2)
        ])

# ---------------- Exam Report Sheet ----------------
ws_exam = wb.create_sheet("Exam_Report")
ws_exam.append([
    "student_register_number",
    "semester",
    "percentage"
])

for row in exam_report:
    ws_exam.append(row)

# Save the workbook
wb.save("Semester1_College_ERP_Dataset.xlsx")
print("Dataset generated successfully!")