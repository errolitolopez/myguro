"""Reading students from an uploaded Excel file, and the template to fill in; and reading a class list to update
the students' gender.

Students: Last name, First name, Middle initial (optional) columns, or one Name column, and Gender.

Only the reading is here (rows of text by column); the rules for each student are in
services/accounts.py (AccountService.import_students, AccountService.import_genders). Activity sheets use Word, not Excel (docx_files.py).
"""

import io
import zipfile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from myguro.config import GENERATED_BY
from myguro.domain.accounts import GENDER_WORDS, GRADES
from myguro.errors import ValidationError

MAX_ROWS = 1000
COLUMNS = ["Last name", "First name", "Middle initial", "Gender", "Username", "Grade", "Section", "Password"]
# Column names people may use, lowercased -> the field. Instead of the three name columns, one
# "Name" column written "Last, First" also works.
HEADER_NAMES = {
    "last name": "last_name", "lastname": "last_name", "surname": "last_name", "family name": "last_name",
    "first name": "first_name", "firstname": "first_name", "given name": "first_name",
    "middle initial": "middle_initial", "mi": "middle_initial", "m.i.": "middle_initial", "m.i": "middle_initial",
    "middle name": "middle_initial",
    "name": "name", "full name": "name", "student name": "name",
    "gender": "gender", "sex": "gender",
    "username": "username", "user name": "username",
    "grade": "grade", "grade level": "grade",
    "section": "section",
    "password": "password", "temporary password": "password",
}


def cell_text(value):
    """A cell as text: 8.0 -> "8", None -> ""."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def read_table(content, header_names, header_ok, header_message, empty_message, max_rows, too_many_message):
    """[(row number, {field: text})] from the first sheet of an .xlsx file (bytes).
    Row numbers are as Excel shows them (the column names are row 1); empty rows are skipped.
    header_names maps a lowercased column name to its field; header_ok(fields) says if the
    columns are enough."""
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, ValueError, OSError):
        raise ValidationError("This is not an Excel .xlsx file. In Excel, use Save As → "
                              "Excel Workbook (.xlsx).") from None
    sheet = workbook.worksheets[0]
    rows = sheet.iter_rows(values_only=True)
    header = next(rows, None) or ()
    fields = [header_names.get(cell_text(value).lower()) for value in header]
    if not header_ok(set(fields)):
        raise ValidationError(header_message)

    records = []
    for number, values in enumerate(rows, start=2):
        record = {field: "" for field in set(header_names.values())}
        for field, value in zip(fields, values):
            if field:
                record[field] = cell_text(value)
        if any(record.values()):
            records.append((number, record))
            if len(records) > max_rows:
                raise ValidationError(too_many_message)
    workbook.close()
    if not records:
        raise ValidationError(empty_message)
    return records


def read_student_rows(content):
    """[(row number, {last_name, first_name, middle_initial, name, gender, username, grade, section,
    password})] from an .xlsx file (bytes). Gender is required, so a file without its column is refused at once
    (instead of one problem on every row)."""
    return read_table(
        content, HEADER_NAMES,
        lambda fields: ({"last_name", "first_name"} <= fields or "name" in fields) and "gender" in fields,
        'The first row must have the column names: "Last name", "First name" (or one "Name" column) and "Gender".',
        "The file has no students.",
        MAX_ROWS, f"The file has more than {MAX_ROWS} students. Split it into smaller files.")


def template_xlsx_bytes(grades=GRADES):
    """The file to fill in: the columns (Grade as a dropdown of the given grades) and a sheet explaining them."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Students"
    sheet.append(COLUMNS)
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill("solid", fgColor="E9ECEF")
    for letter, width in zip("ABCDEFGH", (20, 24, 15, 11, 18, 12, 16, 18)):
        sheet.column_dimensions[letter].width = width
    grade_list = DataValidation(type="list", formula1='"' + ",".join(grades) + '"', allow_blank=True)
    grade_list.add(f"F2:F{MAX_ROWS + 1}")
    sheet.add_data_validation(grade_list)
    gender_list = DataValidation(type="list", formula1='"Male,Female"', allow_blank=False)
    gender_list.add(f"D2:D{MAX_ROWS + 1}")
    sheet.add_data_validation(gender_list)
    sheet.freeze_panes = "A2"

    help_sheet = workbook.create_sheet("How to fill")
    for line in [
        ["One student per row on the Students sheet. Keep the first row (the column names)."],
        [],
        ["Last name", "Required, e.g. Bautista or Dela Cruz."],
        ["First name", "Required, e.g. Ana Marie."],
        ["Middle initial", "Optional, one letter, e.g. M."],
        ["Gender", "Required. Male or Female (M or F also works)."],
        ["Username", "Optional. Leave empty to make one from the name (Bautista, Ana Marie -> abautista)."],
        ["Grade", "Optional. Kinder or Grade 1 to Grade 12 (you can also type just 9)."],
        ["Section", "Optional. Leave empty for irregular students."],
        ["Password", "Optional, at least 6 characters. Leave empty to make one."],
        [],
        ["Students change their password the first time they log in."],
        ["Instead of the three name columns you can use one Name column: Bautista, Ana Marie, M"],
    ]:
        help_sheet.append(line)
    help_sheet.column_dimensions["A"].width = 14
    help_sheet.column_dimensions["B"].width = 80
    # Not a row of the Students sheet (that would be read as a student): the printed footer of both
    # sheets, and a last line on the help sheet.
    help_sheet.append([])
    help_sheet.append([GENERATED_BY])
    for page in (sheet, help_sheet):
        page.oddFooter.center.text = GENERATED_BY

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


# --- Gender from a class list ------------------------------------------------------------------

# Column names in a class list, lowercased -> the field. A class list from a gradebook or DepEd's SF1 often names the
# name column "Student" or "Learner", and may leave the gender column without a name (see gender_column).
GENDER_LIST_HEADERS = {
    "name": "name", "full name": "name", "student": "name", "student name": "name", "students": "name",
    "learner": "name", "learner's name": "name", "learners": "name", "name of learner": "name",
    "last name": "last_name", "lastname": "last_name", "surname": "last_name", "family name": "last_name",
    "first name": "first_name", "firstname": "first_name", "given name": "first_name",
    "middle initial": "middle_initial", "mi": "middle_initial", "m.i.": "middle_initial", "middle name": "middle_initial",
    "gender": "gender", "sex": "gender",
}
# The header can be below a title or the school's name: it is looked for in the first rows only.
HEADER_SEARCH_ROWS = 10
GENDER_LIST_HEADER_MESSAGE = ('The file needs a column of names ("Name", "Student", or "Last name" and "First name") '
                              'and a Gender column.')


def gender_column(rows, taken):
    """The column (index) of a class list whose filled cells are all a gender (Male, F, Babae...), for a file whose
    gender column has no name. None if there is no such column. taken = columns that are already something else."""
    width = max((len(row) for row in rows), default=0)
    for index in range(width):
        if index in taken:
            continue
        values = [cell_text(row[index]).lower().rstrip(".") for row in rows if index < len(row)]
        values = [value for value in values if value]
        if values and all(value in GENDER_WORDS for value in values):
            return index
    return None


def read_gender_rows(content):
    """[(row number, {name, last_name, first_name, middle_initial, gender})] from a class list (.xlsx, bytes): one
    student per row, the name in one column ("Last, First M.") or in Last name / First name columns, and the gender.
    Row numbers are as Excel shows them; rows with no name and no gender are skipped (blank lines, totals)."""
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, ValueError, OSError):
        raise ValidationError("This is not an Excel .xlsx file. In Excel, use Save As → "
                              "Excel Workbook (.xlsx).") from None
    rows = list(workbook.worksheets[0].iter_rows(values_only=True, max_row=MAX_ROWS + HEADER_SEARCH_ROWS + 1))
    workbook.close()

    # The header: the first row (of the first few) that names a column of names
    for header_index, header in enumerate(rows[:HEADER_SEARCH_ROWS]):
        columns = {}
        for index, value in enumerate(header):
            field = GENDER_LIST_HEADERS.get(cell_text(value).lower())
            if field and field not in columns:
                columns[field] = index
        if "name" in columns or {"last_name", "first_name"} <= set(columns):
            break
    else:
        raise ValidationError(GENDER_LIST_HEADER_MESSAGE)
    body = rows[header_index + 1:]
    if "gender" not in columns:
        found = gender_column(body, set(columns.values()))
        if found is None:
            raise ValidationError(GENDER_LIST_HEADER_MESSAGE)
        columns["gender"] = found

    records = []
    for number, values in enumerate(body, start=header_index + 2):
        record = {field: cell_text(values[index]) if index < len(values) else "" for field, index in columns.items()}
        record.setdefault("name", "")
        if any(record.values()):
            records.append((number, record))
            if len(records) > MAX_ROWS:
                raise ValidationError(f"The file has more than {MAX_ROWS} students. Split it into smaller files.")
    if not records:
        raise ValidationError("The file has no students.")
    return records
