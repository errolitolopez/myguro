"""The schedule as Word files: the teachers' program (a page per teacher) and the class program (a page per section),
in the school's format, on the letterhead the admin uploaded.

Only the drawing is here; services/schedule_word.py gives the data. Anything not known yet is a [placeholder].
"""

import copy
import io
import os
import zipfile

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor

from myguro.domain.schedule_week import LONGEST_HEALTH_BREAK, twelve_hour
from myguro.errors import ValidationError

FONT = "Times New Roman"
PHOTO = os.path.join(os.path.dirname(__file__), "images", "photo-placeholder.png")
SHORT_DAYS = ("MON", "TUE", "WED", "THUR", "FRI", "SAT", "SUN")
LETTERHEAD_PLACEHOLDER = "[School letterhead]"
WIDTH = 7.3  # inches: the tables are a little wider than the text, as in the school's file
LEFT, CENTER, RIGHT = WD_ALIGN_PARAGRAPH.LEFT, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT
# What a page needs from an uploaded letterhead. The rest (photos, comments, links in the text) is thrown away.
KEPT_PARTS = {"styles", "stylesWithEffects", "settings", "webSettings", "fontTable", "theme", "numbering", "header", "footer",
              "footnotes", "endnotes"}


# --- the letterhead ------------------------------------------------------------------------------------

def clean_letterhead(content):
    """Only the page setup, header and footer of a .docx file (bytes): its text and photos are not kept."""
    try:
        document = Document(io.BytesIO(content))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, ValueError, OSError):
        raise ValidationError("This is not a Word .docx file. In Word, use Save As → "
                              "Word Document (.docx).") from None
    if all(section.header.is_linked_to_previous for section in document.sections):
        raise ValidationError("This Word file has no header, so there is no letterhead to use.")
    page = copy.deepcopy(document.sections[0]._sectPr)
    body = document.element.body
    for child in list(body):
        body.remove(child)
    body.append(page)
    for key, relation in list(document.part.rels.items()):
        if relation.reltype.rsplit("/", 1)[-1] not in KEPT_PARTS:
            del document.part.rels[key]
    document.core_properties.author = document.core_properties.last_modified_by = ""
    return saved(document)


def new_document(letterhead):
    """An empty document on the letterhead (bytes), or on plain A4 with a placeholder in the header."""
    if letterhead:
        return Document(io.BytesIO(letterhead))
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin = section.right_margin = Inches(0.8)
    write(section.header.paragraphs[0], LETTERHEAD_PLACEHOLDER, align=CENTER)
    return document


def saved(document):
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


# --- small helpers -------------------------------------------------------------------------------------

def write(paragraph, text, size=10, bold=False, underline=False, align=LEFT):
    """Text in the school's font. A [placeholder] is grey, so what is still missing is easy to see."""
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1
    # Word sizes an empty line by its paragraph mark, so the mark gets the size too (or empty cells grow the row)
    mark = paragraph._p.get_or_add_pPr().find(qn("w:rPr"))
    if mark is None:
        mark = OxmlElement("w:rPr")
        for tag in ("w:sz", "w:szCs"):
            line = OxmlElement(tag)
            line.set(qn("w:val"), str(int(size * 2)))
            mark.append(line)
        paragraph._p.pPr.append(mark)
    run = paragraph.add_run(str(text))
    run.font.name, run.font.size, run.bold, run.underline = FONT, Pt(size), bold, underline
    if str(text).startswith("[") and str(text).endswith("]"):
        run.font.color.rgb = RGBColor(0x80, 0x80, 0x80)
    return paragraph


def known(value, placeholder):
    return value if value not in (None, "") else f"[{placeholder}]"


def new_table(document, widths, border=True):
    table = document.add_table(rows=0, cols=len(widths))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    if border:
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            line = OxmlElement(f"w:{side}")
            for name, value in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", "000000")):
                line.set(qn(f"w:{name}"), value)
            borders.append(line)
        # Word wants these in a fixed order: the borders, the layout, then the margins
        layout = table._tbl.tblPr.find(qn("w:tblLayout"))
        layout.addprevious(borders)
        margins = OxmlElement("w:tblCellMar")  # narrow, so a section and its room fit on one line
        for side in ("left", "right"):
            line = OxmlElement(f"w:{side}")
            line.set(qn("w:w"), "50")
            line.set(qn("w:type"), "dxa")
            margins.append(line)
        layout.addnext(margins)
    for column, width in zip(table.columns, widths):
        column.width = Inches(width)
    return table


def add_row(table, widths, cells):
    """One row from [(text, columns it covers, {how to write it})]. Returns the cells."""
    row = table.add_row()
    cannot_split = OxmlElement("w:cantSplit")
    row._tr.get_or_add_trPr().append(cannot_split)
    made, column = [], 0
    for text, span, style in cells:
        cell = row.cells[column]
        if span > 1:
            cell = cell.merge(row.cells[column + span - 1])
        cell.width = Inches(sum(widths[column:column + span]))
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        write(cell.paragraphs[0], text, **{"align": CENTER, "size": 9, **style})
        made.append(cell)
        column += span
    return made


BOLD = {"bold": True}
TINY = {"bold": True, "size": 7}


def title(document, heading, info, first):
    paragraph = write(document.add_paragraph(), heading, bold=True, align=CENTER)
    paragraph.paragraph_format.page_break_before = not first
    write(document.add_paragraph(), f"({info['term']})" if info["term"] else "[Term]", bold=True, align=CENTER)
    write(document.add_paragraph(), f"S.Y. {info['year']}", bold=True, align=CENTER)


def gap(document, size=6):
    write(document.add_paragraph(), "", size=size).paragraph_format.line_spacing = Pt(size)


# --- the parts of a page ---------------------------------------------------------------------------------

def clock_text(start, end):
    """("12:10", "13:00") -> "12:10 - 1:00pm"."""
    (first, _), (last, half) = twelve_hour(start), twelve_hour(end)
    return f"{first} - {last}{half.lower()}"


def week_table(document, week, cells, note):
    """The timetable. week = the school's Week, cells = {(day, period): (first line, second line)}; note = a row under it, or ""."""
    widths = [1.1, 0.4] + [(WIDTH - 1.5) / week.day_count] * week.day_count
    table = new_table(document, widths)
    add_row(table, widths, [("TIME", 1, BOLD), ("MIN", 1, BOLD)] + [(day.upper(), 1, BOLD) for day in week.day_names])
    for period, (start, end) in enumerate(week.times):
        found = [cells.get((day, period), ("", "")) for day in range(week.day_count)]
        top = add_row(table, widths, [(clock_text(start, end), 1, BOLD), (week.lengths[period], 1, BOLD)]
                      + [(cell[0], 1, {"bold": True, "size": 9 if len(cell[0]) <= 12 else 7}) for cell in found])
        below = add_row(table, widths, [("", 1, {}), ("", 1, {})] + [(cell[1], 1, {"size": 8 if len(cell[1]) <= 15 else 6.5}) for cell in found])
        for index in (0, 1):  # the time covers both lines
            merged = top[index].merge(below[index])
            for extra in merged.paragraphs[1:]:
                extra._p.getparent().remove(extra._p)
        pause = week.pause_after(period)
        if pause:
            add_row(table, widths, [(clock_text(end, week.times[period + 1][0]), 1, BOLD), (pause, 1, BOLD),
                                    ("BREAK" if pause > LONGEST_HEALTH_BREAK else "HEALTH BREAK", week.day_count, BOLD)])
    if note:
        add_row(table, widths, [(note, len(widths), {})])


def signature(paragraph_of, name, position, name_hint, size=9):
    write(paragraph_of(), known(name, name_hint), size=size, bold=True, underline=True, align=CENTER)
    write(paragraph_of(), known(position, "Position"), size=size - 1, align=CENTER)


def signatures(document, info, left):
    """The last part of a page: left(cell) fills the first column, the approvals are on the right."""
    widths = [4.1, 3.2]
    table = new_table(document, widths, border=False)
    first, second = add_row(table, widths, [("", 1, {}), ("", 1, {})])
    first.vertical_alignment = second.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    left(first)
    for index, (label, key) in enumerate((("Prepared:", "prepared"), ("Noted:", "noted"),
                                          ("Recommending Approval:", "recommending"))):
        write(second.paragraphs[0] if index == 0 else second.add_paragraph(), label, size=8)
        write(second.add_paragraph(), "", size=8)
        signature(second.add_paragraph, *info[key], "Name")
    bottom = add_row(table, widths, [("Approved:", 2, {"bold": True})])[0]
    write(bottom.add_paragraph(), "", size=8)
    signature(bottom.add_paragraph, *info["approved"], "Name")


# --- the two files -----------------------------------------------------------------------------------------

def teachers_docx_bytes(letterhead, info, teachers):
    """The teachers' program.

    info: {"week", "term", "year", "note", "prepared", "noted", "recommending", "approved"} (a signatory is (name, position)).
    teachers: [{"name", "position", "eligibility", "prc", "years", "status", "employee", "official": [a time for each school day],
        "cells", "load": [(subject name, abbreviation, sections, sessions, minutes)], "other": [(name, minutes or None)]}]
    """
    document = new_document(letterhead)
    for index, teacher in enumerate(teachers):
        title(document, "SENIOR HIGH SCHOOL TEACHERS PROGRAM", info, index == 0)
        week_table(document, info["week"], teacher["cells"], info["note"])
        gap(document)
        teacher_load(document, info["week"], teacher)
        gap(document)
        signatures(document, info, lambda cell, teacher=teacher: conforme(cell, teacher))
    return saved(document)


def teacher_load(document, week, teacher):
    # OFFICIAL TIME, the school days, then the columns of the subject's numbers
    count = week.day_count
    widths = [1.3] + [3.25 / count] * count + [1.3, 0.45, 0.5, 0.5]
    table = new_table(document, widths)
    add_row(table, widths, [("TEACHING LOAD", count + 1, BOLD), ("Subj. Abbv", 1, BOLD), ("No. of load", 1, TINY),
                            ("No. of session", 1, TINY), ("No. of mins", 1, TINY)])
    for name, short, sections, sessions, minutes in teacher["load"]:
        add_row(table, widths, [(name, count + 1, {"align": LEFT}), (short, 1, {"size": 9 if len(short) <= 12 else 7}),
                                (sections, 1, {}), (sessions, 1, {}), (minutes, 1, {})])
    teaching = sum(item[4] for item in teacher["load"])
    add_row(table, widths, [("Total Teaching load", count + 3, {"bold": True, "align": RIGHT}), (teaching, 2, BOLD)])
    add_row(table, widths, [("OTHER TEACHING LOAD", count + 3, BOLD), ("No. of mins", 2, BOLD)])
    for name, minutes in teacher["other"] or [("[Other teaching load]", "[mins]")]:
        add_row(table, widths, [(name, count + 3, {"align": LEFT}), ("" if minutes is None else minutes, 2, {})])
    # With no other load written yet the totals can't be known, so they are placeholders too
    other = sum(minutes or 0 for _, minutes in teacher["other"]) if teacher["other"] else None
    top = add_row(table, widths, [("OFFICIAL TIME", 1, BOLD)] + [(day, 1, BOLD) for day in (SHORT_DAYS[number] for number in week.days)]
                  + [("Total other teaching load", 2, {"bold": True, "size": 8, "align": RIGHT}), (known(other, "mins"), 2, {})])
    below = add_row(table, widths, [("", 1, {})] + [(known(text, "time"), 1, TINY) for text in teacher["official"]]
                    + [("TOTAL", 2, {"bold": True, "align": RIGHT}),
                       (known(None if other is None else teaching + other, "mins"), 2, BOLD)])
    merged = top[0].merge(below[0])
    for extra in merged.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


def conforme(cell, teacher):
    """The photo (a placeholder: in Word, right-click it and choose Change Picture) and the teacher's details."""
    widths = [1.45, 2.6]
    inner = cell.add_table(rows=0, cols=2)
    inner.autofit = False
    photo, details = add_row(inner, widths, [("", 1, {}), ("Conforme:", 1, {"align": LEFT})])
    details.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    photo.paragraphs[0].add_run().add_picture(PHOTO, width=Inches(1.25))
    write(details.add_paragraph(), "", size=8)
    signature(details.add_paragraph, teacher["name"], teacher["position"], "Name")
    for label, key in (("C.S. Eligibility", "eligibility"), ("PRC NO.", "prc"), ("Years in Service", "years"),
                       ("Civil Service Status", "status"), ("Employee Number", "employee")):
        line = write(details.add_paragraph(), f"{label}: ", size=8, bold=key == "eligibility")
        write(line, known(teacher[key], label), size=8)
    cell._tc.remove(cell.paragraphs[0]._p)  # the empty line above the inner table; Word needs one after it
    if cell._tc[-1].tag != qn("w:p"):
        cell.add_paragraph()


def sections_docx_bytes(letterhead, info, sections):
    """The class program. sections: [{"name", "room", "adviser", "cells", "load": [(subject name, abbreviation, teacher,
    sessions, minutes)]}]; info as in teachers_docx_bytes()."""
    document = new_document(letterhead)
    for index, section in enumerate(sections):
        title(document, "SENIOR HIGH SCHOOL CLASS PROGRAM", info, index == 0)
        heading = write(document.add_paragraph(), section["name"], size=12, bold=True, align=CENTER)
        write(heading, f"   Room {known(section['room'], 'Room')}", size=10, align=CENTER)
        write(document.add_paragraph(), f"Adviser: {known(section['adviser'], 'Adviser')}", align=CENTER)
        week_table(document, info["week"], section["cells"], info["note"])
        gap(document)
        widths = [2.6, 1.4, 2.1, 0.6, 0.6]
        table = new_table(document, widths)
        add_row(table, widths, [("SUBJECT", 1, BOLD), ("Subj. Abbv", 1, BOLD), ("TEACHER", 1, BOLD),
                                ("No. of session", 1, TINY), ("No. of mins", 1, TINY)])
        for name, short, teacher, sessions, minutes in section["load"]:
            add_row(table, widths, [(name, 1, {"align": LEFT}), (short, 1, {"size": 9 if len(short) <= 12 else 7}),
                                    (teacher, 1, {}), (sessions, 1, {}), (minutes, 1, {})])
        add_row(table, widths, [("Total", 3, {"bold": True, "align": RIGHT}), (sum(i[3] for i in section["load"]), 1, BOLD),
                                (sum(i[4] for i in section["load"]), 1, BOLD)])
        gap(document)

        def left(cell, section=section):
            write(cell.paragraphs[0], "Conforme:", size=8)
            write(cell.add_paragraph(), "", size=8)
            write(cell.add_paragraph(), known(section["adviser"], "Adviser"), size=9, bold=True, underline=True, align=CENTER)
            write(cell.add_paragraph(), "Class Adviser", size=8, align=CENTER)

        signatures(document, info, left)
    return saved(document)
