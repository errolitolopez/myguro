"""How-to guides for the navigation chatbot. The steps are written here, by hand, and match the buttons
on the pages: the model only picks which guide fits the question, so it can never make up steps.
Keep them short, and change them when a button is renamed (no database, no Flask)."""

# key -> (title, what the guide is for (goes to the model), the page to start from (a TEACHER_PAGES
# key), the steps). Keys go to the model and into saved chats, so never rename one.
TEACHER_GUIDES = {
    "how-new-class": (
        "Create a class", "How to create a new class.", "classes",
        ["Open Classes.",
         "Tap New class.",
         "Type the class name (for example Grade 6 - Rizal) and, if you want, the subject.",
         "Tap Save."]),
    "how-add-students": (
        "Add students to a class", "How to put students in a class, or a whole section at once.", "classes",
        ["Open Classes, then open the class.",
         "Tap Add students.",
         "Search by name, or filter by grade and section.",
         "Tick the students, or tap Add all to add everyone shown.",
         "A student is not in the list? Only the admin can create student accounts, so ask the admin."]),
    "how-write-activity": (
        "Write an activity sheet", "How to write a new learning activity sheet with sections and questions.", "activities",
        ["Open Activities and tap New activity.",
         "Type the title and the subject, then tap Create and edit.",
         "Tap + Text section for reading material, or + Activity section for directions and questions.",
         "In an activity section add questions: multiple choice, true or false, identification, fill in the blank or short answer. Set the answer key and the points.",
         "Tap Preview to see it as students will, then Save (Ctrl+S)."]),
    "how-import-activity": (
        "Import an activity from Word", "How to make an activity sheet from a Word (.docx) file.", "activities",
        ["Open Activities and tap Import from Word.",
         "Download the Word template. Page 1 explains how to fill it in.",
         "Fill it in and keep the format, then choose your file.",
         "Check the preview. If there are problems, each one shows where it is, so fix them in Word and try again.",
         "Import it. It becomes a new draft that you can still edit."]),
    "how-give-activity": (
        "Give an activity to students", "How to assign an activity sheet to classes or to individual students, with a due date.", "activities",
        ["Open Activities and open the activity.",
         "Tap Assign.",
         "Choose the classes. Give it to everyone in the class or only to selected students, and set a due date if you want.",
         "To give it to students who are not in your classes, search for them in the same window.",
         "Tap Save. Students see it only after you open it (see the guide on opening an activity)."]),
    "how-open-activity": (
        "Open or close an activity", "How to let students start answering an activity, or stop them.", "classes",
        ["Open Classes, open the class, then open the activity to see its results page.",
         "Tap Open. Students can answer only while it is open.",
         "Tap Close when time is up. Closing submits every unfinished answer.",
         "You can open it again later."]),
    "how-check-answers": (
        "Check students' answers and release scores", "How to score short answers, change points, give another try, and show scores to students.", "classes",
        ["Open Classes, open the class, then open the activity to see its results.",
         "Tap a student to see their answers next to the answer key.",
         "Score short answers, or change the points of any question, then tap Save scores.",
         "Student did it on paper? Tap Enter paper score. Needs another try? Tap Give another try.",
         "Back on the results page, tap Release scores so students can see their scores."]),
    "how-check-by-question": (
        "Check one question for the whole class", "How to check faster: one question for every student at once, "
        "accept a spelling or another answer for everyone who wrote it, score all short answers of a question.", "classes",
        ["Open Classes, open the class, then open the activity to see its results.",
         "Tap Check by question, then pick a question.",
         "Identification and fill in the blank: answers that did not get full points are grouped, the same answers "
         "together; Close to the key marks a spelling slip. Type the points for a group (or tap Full points) to give "
         "them to every student in it.",
         "Short answer: type the points and a remark for each student. Or open Check with an AI tool: copy the "
         "answers (no names), paste them into Claude, ChatGPT or Gemini, paste its reply back and tap Fill in scores.",
         "Tap Save scores. Checking one student at a time still works the same."]),
    "how-exclude-student": (
        "Excuse an absent student from an activity", "How to exclude a student from one activity, for example when absent.", "classes",
        ["Open Classes, open the class, then open the activity to see its results.",
         "On the student's row tap Exclude. They no longer see the activity and are left out of the average.",
         "Tap Add back on that row to undo it. Their saved answers come back.",
         "A student who already submitted cannot be excluded."]),
    "how-gradebook": (
        "See the gradebook", "How to see all scores of a class in one table and download them.", "classes",
        ["Open Classes, then open the class.",
         "Tap Gradebook.",
         "Tap Export Excel or Export PDF to download it."]),
    "how-attendance": (
        "Take attendance", "How to mark present, late, absent or excused for a class, and export the record.", "classes",
        ["Open Classes, then open the class.",
         "Tap Attendance and pick the day.",
         "Mark each student, or tap All present first and change the exceptions.",
         "Tap Export to download the record for a range of days."]),
    "how-print-activity": (
        "Print or download an activity", "How to print an activity sheet, print the answer key, or download it as Word.", "activities",
        ["Open Activities and open the activity.",
         "Tap Print and choose Student copy or Answer key. It opens as a PDF to print or save.",
         "To keep or edit it, choose Word (.docx) under Download with answers. You can import that file again later."]),
    "how-delete-activity": (
        "Delete or restore an activity", "How to delete an activity sheet and how to bring a deleted one back.", "activities",
        ["Open the activity and tap Delete this activity, then confirm.",
         "A sheet nobody was given is erased. One that was given to students is archived: students lose access, but their work is kept.",
         "To bring an archived one back, open Activities and tap Deleted, then restore it. It comes back not started."]),
    "how-recovery-code": (
        "Use a recovery code", "How to make a recovery code, and how to reset a forgotten password with it.", "recovery-code",
        ["Make a code now: open Settings from the account menu, then Account, then Recovery code, and type your password. Write the code down, it is shown only once.",
         "Forgot your password later? On the login page tap Forgot your password?",
         "Type your username, the code and a new password.",
         "A code works 3 times. Make a new one after you use it."]),
    "how-school-year": (
        "Look at another school year", "How to switch to a past school year, which can only be looked at.", "dashboard",
        ["Open Settings from the account menu at the top right.",
         "Under Account, choose the school year in the School year box.",
         "Past years are read-only. Choose the current year again to work."]),
    "how-rename-class": (
        "Rename a class or change its subject", "How to edit a class's name or subject.", "classes",
        ["Open Classes, then open the class.",
         "Tap Edit.",
         "Change the name or the subject.",
         "Tap Save."]),
    "how-remove-students": (
        "Remove students from a class", "How to take students out of a class. Their accounts are kept.", "classes",
        ["Open Classes, then open the class.",
         "Tick the students you want to remove.",
         "Tap Remove from this class, then Remove to confirm.",
         "Their accounts are kept, so you can add them back later."]),
    "how-copy-activity": (
        "Copy an activity", "How to make a copy of an activity sheet to reuse or change.", "activities",
        ["Open Activities and open the activity.",
         "Tap Make a copy.",
         "The copy is a new draft with the same sections and questions. Change it and Save."]),
    "how-question-types": (
        "Set up each question type", "How to write multiple choice, true or false, identification, fill in the blank and short answer questions, and set the answers and points.", "activities",
        ["Open an activity and add a question to an activity section, then choose its type.",
         "Multiple choice: tap + Add choice for each choice and mark the right one.",
         "True or False: pick the right answer.",
         "Identification: type every accepted answer in one box, separated by / (for example Taoism / Daoism). Capitals and extra spaces are ignored.",
         "Fill in the blank: type ___ in the question for each blank, then type the accepted answers for each blank. Each right blank gives part of the points.",
         "Short answer: you score it yourself after the student submits. You can add a guide for checking that only you see.",
         "Set the points of each question, then Save."]),
    "how-preview-activity": (
        "See an activity as students see it", "How to preview an activity sheet without the answer key.", "activities",
        ["Open Activities and open the activity.",
         "Tap Preview. You see it as students will, with no answers."]),
    "how-more-tries": (
        "Allow more tries", "How to let students submit an activity more than once, or as many times as they want.", "activities",
        ["Open Activities and open the activity.",
         "Choose a number from 1 to 10 in Submissions allowed, or Unlimited.",
         "You can change it even after students submitted.",
         "A student with tries left taps Try again. The latest submission counts."]),
    "how-due-date": (
        "Set or change a due date", "How to give an activity a due date or change it.", "activities",
        ["Open Activities and open the activity.",
         "Tap Assign.",
         "Set the due date next to the class or the students.",
         "Tap Save. Late work is still accepted, but it is marked late."]),
    "how-find-work-to-check": (
        "Find work waiting to be checked", "How to see which students' short answers still need a score.", "dashboard",
        ["Open the Dashboard.",
         "Look at the To check card. It lists the activities with answers waiting for your score.",
         "Tap one to open it, then score each student (see the guide on checking answers)."]),
    "how-export-results": (
        "Download results", "How to download an activity's results as Excel or PDF.", "classes",
        ["Open Classes, open the class, then open the activity to see its results.",
         "Tap Export Excel to compute grades, or Export PDF to print or send.",
         "For every activity of a class in one table, use the class Gradebook instead."]),
    "how-display": (
        "Change the theme, text size or menu bar", "How to change the theme (light or dark), text size, line spacing, or turn the bottom menu bar or the blur effects on or off.", "display",
        ["Open Settings from the account menu at the top right, then go to Appearance.",
         "Theme: choose Auto, Light or Dark.",
         "Reading: choose the text size, alignment and line spacing.",
         "Effects: turn off the glass blur and moving background if pages feel slow on a phone.",
         "Menu: turn the menu bar at the bottom of the phone on or off."]),
    "how-feedback": (
        "Send feedback about MyGuro", "How to rate MyGuro and send feedback.", "feedback",
        ["Open Settings from the account menu, then Account, then Feedback.",
         "Rate each question from 1 to 5 stars.",
         "Send it. Your answers are private, and you can send them only once."]),
    "how-change-password": (
        "Change your password", "How to change the account password.", "password",
        ["Open Settings from the account menu, then Account, then Password.",
         "Type your current password and then the new one.",
         "Save it. Make a recovery code too, in case you forget it."]),
}
