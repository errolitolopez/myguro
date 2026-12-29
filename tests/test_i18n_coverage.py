"""Every English sentence in the pages that are translated has a Taglish entry, with the same {placeholders}."""

import re

import pytest

from myguro.i18n.tl import CLIENT_TEXT, TAGLISH

# The files whose text is translated so far. Each translating task adds its files here.
TRANSLATED_FILES = [
    # Shared and sign-in pages
    "myguro/templates/_navbar.html", "myguro/templates/base.html", "myguro/templates/_language_select.html",
    "myguro/templates/_theme_select.html", "myguro/templates/login.html", "myguro/templates/forgot_password.html",
    "myguro/templates/login_help.html",
    "myguro/templates/change_password.html", "myguro/templates/recovery_code.html",
    "myguro/static/js/login.js", "myguro/static/js/forgot-password.js", "myguro/static/js/change-password.js",
    "myguro/static/js/recovery-code.js", "myguro/static/js/password-toggle.js", "myguro/static/js/palette.js",
    "myguro/static/js/common.js",
    # Student dashboard
    "myguro/templates/dashboard.html", "myguro/templates/_dashboard_chart.html",
    "myguro/static/js/student-widgets.js", "myguro/static/js/notifications.js", "myguro/templates/time_clock.html", "myguro/static/js/time-clock.js", "myguro/templates/time_records.html", "myguro/static/js/time-records.js", "myguro/static/js/dashboard-chart.js", "myguro/static/js/tips.js",
    # My activities
    "myguro/templates/my_activities.html", "myguro/static/js/my-activities.js",
    "myguro/templates/my_record.html", "myguro/static/js/my-record.js",
    # The answer page
    "myguro/templates/answer.html", "myguro/static/js/answer.js",
    # Game mode: the student's game page and the teacher's leaderboard
    "myguro/templates/play.html", "myguro/static/js/play.js",
    "myguro/templates/leaderboard.html", "myguro/static/js/leaderboard.js",
    # Feedback and Display
    "myguro/templates/feedback.html", "myguro/static/js/feedback.js",
    "myguro/templates/_reading_settings.html",
    # The error page (its title and message come from errors.py and are translated there)
    "myguro/templates/error.html",
    # Teacher pages: Activities list and the Word import window
    "myguro/templates/activities.html", "myguro/templates/_import_sheet_modal.html",
    "myguro/static/js/activities.js", "myguro/static/js/activity-import.js",
    # Activity editor
    "myguro/templates/activity_editor.html", "myguro/static/js/activity-editor.js",
    # Assign window, checking one student
    "myguro/static/js/assign.js", "myguro/static/js/check.js", "myguro/templates/check.html",
    "myguro/templates/check_questions.html", "myguro/static/js/check-questions.js",
    # Classes, results, gradebook, attendance
    "myguro/templates/classes.html", "myguro/templates/_class_modal.html", "myguro/static/js/classes.js",
    "myguro/templates/class.html", "myguro/static/js/class.js", "myguro/templates/results.html",
    "myguro/static/js/results.js", "myguro/templates/gradebook.html", "myguro/static/js/gradebook.js",
    "myguro/templates/students.html", "myguro/static/js/students.js",
    "myguro/templates/student_record.html", "myguro/static/js/student-record.js",
    "myguro/templates/attendance.html", "myguro/static/js/attendance.js",
    # Teacher dashboard, schedule view, GuroBot, shared bits
    "myguro/templates/my_schedule.html", "myguro/static/js/dashboard.js", "myguro/static/js/dashboard-chart.js",
    "myguro/static/js/chat.js", "myguro/static/js/my-schedule.js", "myguro/static/js/schedule-grid.js",
    # Admin: users, batch windows, student import
    "myguro/templates/users.html", "myguro/templates/_batch_delete_modal.html", "myguro/templates/_batch_edit_modal.html",
    "myguro/templates/_batch_password_modal.html", "myguro/templates/_import_students_modal.html",
    "myguro/templates/_gender_field.html",
    "myguro/templates/_login_details_modal.html", "myguro/templates/_person_name_fields.html",
    "myguro/templates/_grade_section_fields.html", "myguro/static/js/users.js", "myguro/static/js/batch-edit.js",
    "myguro/static/js/student-import.js", "myguro/static/js/gender-import.js", "myguro/templates/_gender_import_modal.html",
    # Admin: settings, schedule, log, feedback totals
    "myguro/templates/settings.html", "myguro/templates/system_settings.html", "myguro/static/js/settings.js", "myguro/static/js/terms-settings.js", "myguro/static/js/teacher-settings.js", "myguro/templates/maintenance.html", "myguro/templates/schedule.html",
    "myguro/static/js/schedule.js", "myguro/static/js/schedule-import.js", "myguro/templates/_schedule_import_modal.html",
    "myguro/static/js/schedule-parts.js", "myguro/static/js/schedule-week.js",
    "myguro/static/js/schedule-trade.js", "myguro/templates/_schedule_trade_modal.html",
    "myguro/static/js/schedule-word.js", "myguro/templates/_schedule_word_modal.html",
    "myguro/templates/log.html", "myguro/static/js/log.js",
    "myguro/static/js/log-chart.js", "myguro/templates/calendar.html", "myguro/static/js/calendar.js", "myguro/static/js/calendar-image.js", "myguro/static/js/dashboard-holidays.js", "myguro/templates/_holidays_widget.html", "myguro/templates/feedback_results.html", "myguro/static/js/feedback-results.js",
]

PLACEHOLDER = re.compile(r"\{(\w+)\}")
QUOTED = r'"((?:[^"\\]|\\.)*)"'
TEMPLATE_CALL = re.compile(r"\b_\(\s*" + QUOTED)  # _("To do") in a template
SCRIPT_CALL = re.compile(r"\bt\(\s*" + QUOTED)  # t("To do") in JavaScript


def english_sentences(text, pattern):
    """The English sentences a file asks for, with the backslash escapes of the quotes taken out."""
    return {match.replace('\\"', '"').replace("\\\\", "\\") for match in pattern.findall(text)}


def sentences_of(path):
    pattern = SCRIPT_CALL if path.endswith(".js") else TEMPLATE_CALL
    return english_sentences(open(path).read(), pattern)


def test_the_helper_reads_a_sentence_with_an_escaped_quote():
    assert english_sentences('_("He said \\"hi\\"") _("To do")', TEMPLATE_CALL) == {'He said "hi"', "To do"}
    assert english_sentences("t(\"You're all caught up.\", {})", SCRIPT_CALL) == {"You're all caught up."}


@pytest.mark.parametrize("path", TRANSLATED_FILES)
def test_every_sentence_has_a_taglish_entry(path):
    # A script only gets CLIENT_TEXT in the browser (not the messages only the server says)
    known = CLIENT_TEXT if path.endswith(".js") else TAGLISH
    missing = sorted(sentence for sentence in sentences_of(path) if sentence not in known)
    assert not missing, f"{path} has no Taglish for: {missing}"


def test_taglish_keeps_the_same_placeholders():
    for english, taglish in TAGLISH.items():
        assert set(PLACEHOLDER.findall(english)) == set(PLACEHOLDER.findall(taglish)), english


def test_no_sentence_is_wrapped_twice():
    # A template sentence wrapped inside another (_("{{ _("To do") }}")) draws as broken text and fails the page.
    for path in [p for p in TRANSLATED_FILES if p.endswith(".html")]:
        assert '_("{{' not in open(path).read(), path


def test_every_feedback_question_has_a_taglish_entry():
    # The questions live on the server (domain/feedback.py), so the regex over the pages cannot see them.
    from myguro.domain.feedback import QUESTIONS

    missing = [text for _, text in QUESTIONS if text not in TAGLISH]
    assert not missing, f"no Taglish for the feedback questions: {missing}"


def test_translated_text_is_never_compared_or_used_as_a_key():
    # t("Enter") === event.key would break a page: text for people is shown, never compared against.
    import glob

    for path in glob.glob("myguro/static/js/*.js"):
        code = open(path).read()
        assert not re.search(r'(===|!==|==|!=)\s*t\(|\bt\([^)]*\)\s*(===|!==)|case\s+t\(', code), path


def test_template_sentences_have_no_html_entities():
    # _("Save &amp; next") would be shown as "&amp;amp;": write the plain & (the template escapes it)
    for path in [p for p in TRANSLATED_FILES if p.endswith(".html")]:
        for sentence in sentences_of(path):
            assert not re.search(r"&[a-z#0-9]+;", sentence), f"{path}: {sentence}"
