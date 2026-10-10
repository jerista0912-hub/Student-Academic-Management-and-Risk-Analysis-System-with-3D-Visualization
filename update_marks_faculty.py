import pandas as pd

# Load the Excel file
file_path = "Semester1_College_ERP_Dataset.xlsx"

# Read the Subjects and Marks sheets
subjects_df = pd.read_excel(file_path, sheet_name="Subjects")
marks_df = pd.read_excel(file_path, sheet_name="Marks")

# Create a mapping: subject_code -> faculty_id
subject_faculty_map = dict(
    zip(subjects_df["subject_code"], subjects_df["faculty_id"])
)

# Update faculty_id in Marks sheet based on subject_code
marks_df["faculty_id"] = marks_df["subject_code"].map(subject_faculty_map)

# Save the updated Marks sheet back to the same Excel file
with pd.ExcelWriter(file_path, engine="openpyxl", mode="a", if_sheet_exists="replace") as writer:
    marks_df.to_excel(writer, sheet_name="Marks", index=False)

print("Marks sheet faculty IDs updated successfully!")