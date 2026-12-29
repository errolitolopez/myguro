"""The schedule generator's Excel file: reading an uploaded one, and making the blank form or a filled copy.

Only the reading and writing is here; what the rows mean is in domain/schedule_import.py.
"""

import io
import re
import zipfile
from datetime import time

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

from myguro.config import GENERATED_BY
from myguro.domain.schedule_week import DAY_NAMES, DEFAULT_WEEK
from myguro.errors import ValidationError
from myguro.imports import cell_text

MAX_SHEET_ROWS = 1000
HEADER_SEARCH_ROWS = 10  # the title and a note are above the column names

# key -> (sheet title, needed, note, [(column name, field, width)]). The reader finds a column by its name.
SHEETS = {
    "load": ("1. Teaching load", True,
             "One row per teacher and subject. If a teacher has more than one subject, use the next rows; the name can be "
             "left blank there. Sessions a week = how many times ONE section meets for that subject. "
             "For every section you can write ALL GRADE 12 SECTIONS. Sessions a day: 2 a week with 2 a day = one day only.",
             [("Teacher", "teacher", 28), ("Subject", "subject", 28), ("Grade", "grade", 9),
              ("Number of sections", "count", 12), ("Sessions a week (per section)", "per_week", 16),
              ("Minutes per session", "minutes", 12), ("Total sessions a week", None, 13),
              ("Which sections", "sections", 58), ("Sessions a day (if any)", "per_day", 13)]),
    "sections": ("2. Sections", True,
                 "One row per section. List ALL the subjects the section takes, with a comma between them, spelled as in "
                 "the Teaching load sheet.",
                 [("Section", "section", 24), ("Grade", "grade", 9), ("Strand", "strand", 14), ("Room", "room", 12),
                  ("Adviser", "adviser", 30), ("Subjects (separate with commas)", "subjects", 62)]),
    "hours": ("3. Class hours", False,
              "The school days and class hours, the same for every section. Importing changes them on the Schedule page. One row per "
              "period, in order; the time left between two periods is a break. Empty: the ones on the page stay.",
              [("Grade", "grade", 11), ("Days", "days", 18), ("Period or break", "period", 24),
               ("Start time", "start", 14), ("End time", "end", 14), ("Notes", None, 40)]),
    "limits": ("4. Teacher limits", False,
               "One row per teacher with a limit. Under each day, write the period numbers they CANNOT teach: 6, or 4-6, or "
               "1, 2, or All. The MyGuro username lets the teacher see their own schedule.",
               [("Teacher", "teacher", 28), *((f"Cannot teach {day}", f"day{index}", 13) for index, day in enumerate(DAY_NAMES)),
                ("Most periods a day (if any)", "max_per_day", 14), ("Longest gap in periods (if any)", "max_gap", 14),
                ("MyGuro username (if any)", "username", 20)]),
    "rules": ("5. Section rules", False,
              "Only for subjects that belong on certain days or in certain periods. Periods: 1, 2 or 4-6; empty = any. Must = on no other day. Prefer = those days are filled first, "
              "then the other days. A rule for a section wins over a rule for its strand.",
              [("Section or strand", "target", 34), ("Subject", "subject", 30), ("Days", "days", 22),
               ("Must or Prefer", "mode", 14), ("Only in periods (if any)", "periods", 14)]),
}
# The details the Word files need, in a file of their own: uploading it never changes the timetable.
WORD_SHEETS = {
    "people": ("1. Teachers", True,
               "One row per teacher; the first column is the name in the teaching load. Official time: one time for every "
               "day, or one for each school day with a comma between them. Other load: name: minutes, with a ; between them, such as "
               "Adviser 12-A; Preparation of Teaching & Learning Materials: 600. Empty cells become placeholders.",
               [("Teacher", "teacher", 18), ("Full name", "name", 30), ("Position", "position", 24),
                ("C.S. eligibility", "eligibility", 12), ("PRC no.", "prc", 13), ("Years in service", "years", 12),
                ("Civil service status", "status", 20), ("Employee no.", "employee", 13), ("Official time", "official", 24),
                ("Other load", "other", 56)]),
    "items": ("2. Heading and signatories", True,
              "Keep the first column. The note is a row under the timetable; leave it empty for none.",
              [("Item", "item", 28), ("Text or name", "text", 60), ("Position", "position", 48)]),
    "subjects": ("3. Subject names", True, "The full name of each subject. Empty: the short name is used.",
                 [("Subject", "subject", 32), ("Full name", "name", 66)]),
}
README_SHEET = "Read first"
# Columns that older copies of the form do not have; Saturday and Sunday are only there when they are school days
OPTIONAL_FIELDS = {"per_day", "periods", "day5", "day6"}


def titles(sheets=SHEETS):
    return {key: sheet[0] for key, sheet in sheets.items()}


# --- reading -----------------------------------------------------------------------------------------

def plain_title(title):
    """"1. Teaching load" -> "teaching load", so a renumbered sheet is still found."""
    return re.sub(r"^\s*\d+\s*\.?\s*", "", title).strip().lower()


def read_schedule_file(content, sheets=SHEETS):
    """({sheet key: [(row number, {field: text})]}, [names of sheets that are not read]) from an .xlsx file (bytes)."""
    try:
        workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError, ValueError, OSError):
        raise ValidationError("This is not an Excel .xlsx file. In Excel, use Save As → "
                              "Excel Workbook (.xlsx).") from None
    pages = {plain_title(page.title): page for page in workbook.worksheets}
    rows = {}
    for key, (title, needed, _, columns) in sheets.items():
        page = pages.pop(plain_title(title), None)
        if page is None:
            if needed:
                raise ValidationError(f'The file has no "{title}" sheet. Download the form and fill it in.')
            rows[key] = []
            continue
        rows[key] = read_sheet(page, title, columns)
    pages.pop(plain_title(README_SHEET), None)
    ignored = [page.title for page in pages.values() if any(any(row) for row in page.iter_rows(max_row=20, values_only=True))]
    workbook.close()
    return rows, ignored


def read_sheet(page, title, columns):
    """The filled rows under the column names. A missing column is refused, so nothing is skipped quietly (only the ones
    added later, OPTIONAL_FIELDS, may be missing)."""
    wanted = {name.lower(): field for name, field, _ in columns if field}
    fields, records = None, []
    for number, values in enumerate(page.iter_rows(values_only=True), start=1):
        texts = [cell_text(value) for value in values]
        if fields is None:
            found = [wanted.get(" ".join(text.lower().split())) for text in texts]
            if set(wanted.values()) - OPTIONAL_FIELDS <= set(found):
                fields = found
            elif number >= HEADER_SEARCH_ROWS:
                break
            continue
        record = {field: "" for field in wanted.values()}
        record.update({field: text for field, text in zip(fields, texts) if field})
        if any(record.values()):
            records.append((number, record))
            if len(records) > MAX_SHEET_ROWS:
                raise ValidationError(f'The sheet "{title}" has more than {MAX_SHEET_ROWS} rows.')
    if fields is None:
        raise ValidationError(f'The sheet "{title}" does not have the columns of the form. Download the form again and copy '
                              "your rows into it.")
    return records


# --- writing -----------------------------------------------------------------------------------------

FONT = "Arial"
HEAD = PatternFill("solid", fgColor="1F4E78")
INPUT = PatternFill("solid", fgColor="FFFBE6")
EXAMPLE = PatternFill("solid", fgColor="E7E6E6")
LINE = Side(style="thin", color="BFBFBF")
BOX = Border(left=LINE, right=LINE, top=LINE, bottom=LINE)
CENTRED = {"grade", "count", "per_week", "per_day", "minutes", "room", "start", "end", "max_per_day", "max_gap", "mode", "periods", None,
           *(f"day{day}" for day in range(len(DAY_NAMES)))}
SPARE_ROWS = {"load": 60, "sections": 25, "hours": 8, "limits": 25, "rules": 20, "people": 5, "items": 0, "subjects": 5}

EXAMPLES = {
    "load": [{"teacher": "DELA CRUZ (example)", "subject": "PHILO", "grade": 12, "count": 2, "per_week": 5,
              "minutes": 50, "sections": "12-SAMPLE A, 12-SAMPLE B"},
             {"subject": "CPAR", "grade": 12, "count": 1, "per_week": 4, "minutes": 50, "sections": "12-SAMPLE A",
              "per_day": 2}],
    "sections": [{"section": "12-SAMPLE A (example)", "grade": 12, "strand": "HUMSS", "room": "101",
                  "adviser": "DELA CRUZ, JUAN", "subjects": "PHILO, CPAR"}],
    "limits": [{"teacher": "DELA CRUZ (example)", "day0": "6", "day4": "4-6", "max_per_day": 5}],
    "rules": [{"target": "HUMSS (example)", "subject": "PHILO", "days": "Mon to Wed", "mode": "Must", "periods": "1-3"}],
}


def class_hours(week):
    """The rows of the Class hours sheet: the school's periods and breaks."""
    clock = [tuple(time(*map(int, text.split(":"))) for text in pair) for pair in week.times]
    usual = week.days == DEFAULT_WEEK.days
    days = "Mon to Fri" if usual else ", ".join(name[:3] for name in week.day_names)
    rows = []
    for index, (start, end) in enumerate(clock):
        rows.append({"grade": "Both", "days": days, "period": f"Period {index + 1}", "start": start, "end": end})
        if week.pause_after(index):
            rows.append({"grade": "Both", "days": days, "period": "Break", "start": end, "end": clock[index + 1][0]})
    return rows


def schedule_xlsx_bytes(rows=None, week=DEFAULT_WEEK):
    """The form to fill in, with example rows; or, given {sheet key: [{field: value}]}, that data in the same form.
    week: the school's days and class hours."""
    workbook = Workbook()
    readme_sheet(workbook.active)
    for key, (title, _, note, columns) in SHEETS.items():
        # Monday to Friday always have a column, the weekend only when it has classes
        columns = [column for column in columns if column[1] not in ("day5", "day6") or int(column[1][3:]) in week.days]
        filled = class_hours(week) if key == "hours" else (EXAMPLES[key] if rows is None else rows[key])
        write_sheet(workbook.create_sheet(title), key, title, note, columns, filled, rows is None and key != "hours", week)
    return finished(workbook)


def word_details_xlsx_bytes(rows):
    """The form for the Word files' details, filled with what is saved ({sheet key: [{field: value}]})."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    for key, (title, _, note, columns) in WORD_SHEETS.items():
        write_sheet(workbook.create_sheet(title), key, title, note, columns, rows[key], False)
    return finished(workbook)


def finished(workbook):
    for page in workbook.worksheets:
        page.oddFooter.center.text = GENERATED_BY
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def readme_sheet(page):
    page.title = README_SHEET
    page.column_dimensions["A"].width = 100
    lines = ["Class schedule form", "",
             "Fill in the numbered sheets, then upload this file on the Schedule page (Import from Excel).",
             "Write in the light yellow cells. You can add more rows. Keep the column names and the sheet names.",
             "Rows marked (example) are skipped. You can delete them.",
             "Spell each subject, section and teacher the same way on every sheet (capitals do not matter).",
             "Teacher limits and Section rules can be left empty.",
             "Importing replaces all the sections, teachers, subjects and the timetable on the Schedule page.",
             "", GENERATED_BY]
    for number, line in enumerate(lines, start=1):
        cell = page.cell(number, 1, line)
        cell.font = Font(name=FONT, size=16 if number == 1 else 10, bold=number == 1)
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def write_sheet(page, key, title, note, columns, filled, examples, week=DEFAULT_WEEK):
    page["A1"], page["A2"] = title, note
    page["A1"].font, page["A2"].font = Font(name=FONT, size=14, bold=True), Font(name=FONT, size=10)
    page["A2"].alignment = Alignment(wrap_text=True, vertical="top")
    page.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(columns))
    page.row_dimensions[2].height, page.row_dimensions[4].height = 44, 44
    for index, (name, _, width) in enumerate(columns, start=1):
        cell = page.cell(4, index, name)
        cell.font, cell.fill, cell.border = Font(name=FONT, size=10, bold=True, color="FFFFFF"), HEAD, BOX
        cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        page.column_dimensions[cell.column_letter].width = width
    last = 4 + len(filled) + SPARE_ROWS[key]
    for number in range(5, last + 1):
        row = filled[number - 5] if number - 5 < len(filled) else {}
        for index, (_, field, _) in enumerate(columns, start=1):
            cell = page.cell(number, index, row.get(field) if field else None)
            if isinstance(cell.value, str):
                cell.data_type = "s"  # a name that starts with "=" stays text, it is never a formula
            if isinstance(cell.value, time):
                cell.number_format = "h:mm AM/PM"
            cell.border, cell.fill = BOX, EXAMPLE if row and examples else INPUT
            cell.font = Font(name=FONT, size=10, italic=bool(row and examples))
            cell.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center" if field in CENTRED else None)
        if key == "load":  # the total counts itself; it is not read back
            page.cell(number, 7).value = f'=IF(OR(D{number}="",E{number}=""),"",D{number}*E{number})'
            page.cell(number, 7).fill = PatternFill()
    if key == "load":
        add_check(page, f"D5:D{last}", type="whole", operator="between", formula1="1", formula2="100")
        add_check(page, f"E5:E{last}", type="whole", operator="between", formula1="1", formula2=str(week.slots))
        add_check(page, f"I5:I{last}", type="whole", operator="between", formula1="1", formula2=str(week.period_count))
    elif key == "limits":
        for index, (_, field, _) in enumerate(columns, start=1):
            if field in ("max_per_day", "max_gap"):
                letter = page.cell(4, index).column_letter
                add_check(page, f"{letter}5:{letter}{last}", type="whole", operator="between",
                          formula1="1" if field == "max_per_day" else "0", formula2=str(week.period_count))
    elif key == "rules":
        add_check(page, f"D5:D{last}", type="list", formula1='"Must,Prefer"')
    page.freeze_panes = "A5"
    page.print_title_rows = "4:4"
    page.page_setup.orientation, page.page_setup.paperSize = "landscape", 9  # A4
    page.page_setup.fitToWidth, page.page_setup.fitToHeight = 1, 0
    page.sheet_properties.pageSetUpPr.fitToPage = True


def add_check(page, cells, **rule):
    check = DataValidation(allow_blank=True, showErrorMessage=True, **rule)
    page.add_data_validation(check)
    check.add(cells)
