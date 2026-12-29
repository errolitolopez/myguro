"""Taglish for the messages the server sends (error answers). Each key is the English message exactly as the code
raises it, with {name} where an f-string puts a value in (the name is the variable's name). The same key is found
when the real message has any value in that place, so a raise site never needs to change.
Values of {where}, {label}, {class_label} and {verb} are translated too ("Section 2, question 3"); other values
(a title, a name, a number) are kept exactly."""

MESSAGES = {
    # --- Words and places that fill {where}, {label}, {class_label} ---
    "Section {number}, question {question}": "Section {number}, tanong {question}",
    "Individual students": "Mga individual na estudyante",
    "Last name": "Apelyido", "First name": "Pangalan", "Name": "Pangalan", "Class name": "Pangalan ng class",
    "Day": "Araw", "Period": "Period", "Periods a week": "Mga period sa isang linggo", "Subject": "Subject",
    "Section": "Section", "Section name": "Pangalan ng section", "Teacher": "Teacher", "Teacher name": "Pangalan ng teacher",
    "Adviser": "Adviser", "Room": "Room", "Grade": "Grade", "Longest gap": "Pinakamahabang gap",
    "Most periods a day": "Pinakamaraming period sa isang araw", "Account": "Account",
    "close": "isara", "open": "buksan", "enable": "i-enable", "disable": "i-disable",
    # --- Sign-in, passwords, recovery ---
    "Please log in.": "Mag-login muna.",
    "Please change your password first.": "Palitan muna ang password mo.",
    "You don't have access to this.": "Wala kang access dito.",
    "Wrong username or password.": "Mali ang username o password.",
    "Enter your username and password.": "Ilagay ang username at password mo.",
    "Enter your username, your recovery code and a new password.": "Ilagay ang username, recovery code at bagong password mo.",
    "This account is deactivated. Ask the admin.": "Naka-deactivate ang account na ito. Magtanong sa admin.",
    "Too many wrong tries. Try again in {value} min, or ask the admin to reset your password.":
        "Napakaraming maling subok. Subukan ulit pagkalipas ng {value} min, o magtanong sa admin para i-reset ang password mo.",
    "Current password is wrong.": "Mali ang kasalukuyang password.",
    "New password can't be the same as your username.": "Hindi puwedeng kapareho ng username mo ang bagong password.",
    "New password must be at least {MIN_PASSWORD_LENGTH} characters.": "Ang bagong password ay dapat hindi bababa sa {MIN_PASSWORD_LENGTH} na characters.",
    "Password must be at least {MIN_PASSWORD_LENGTH} characters.": "Ang password ay dapat hindi bababa sa {MIN_PASSWORD_LENGTH} na characters.",
    "The recovery code is not right.": "Hindi tama ang recovery code.",
    "The username or the recovery code is not right.": "Hindi tama ang username o ang recovery code.",
    "You already have a recovery code. Confirm that you want to replace it.": "May recovery code ka na. Kumpirmahin kung gusto mo itong palitan.",
    "Username must be 3 to 30 letters, numbers, dots, dashes or underscores, with no spaces.":
        "Ang username ay dapat 3 hanggang 30 na letra, numero, tuldok, gitling o underscore, at walang espasyo.",
    "Type a password of at least {MIN_PASSWORD_LENGTH} characters for the file.": "Mag-type ng password na hindi bababa sa {MIN_PASSWORD_LENGTH} na characters para sa file.",
    "The file password can have at most {MAX_FILE_PASSWORD_LENGTH} characters.": "Ang password ng file ay hanggang {MAX_FILE_PASSWORD_LENGTH} na characters lang.",
    # --- Accounts ---
    "Account not found.": "Hindi nahanap ang account.",
    "Last name is required.": "Kailangan ang apelyido.",
    "{label} is required.": "Kailangan ang {label}.",
    "{label} can be at most {MAX_NAME_LENGTH} characters.": "Ang {label} ay hanggang {MAX_NAME_LENGTH} na characters lang.",
    "{label} can be at most {MAX_NAME_PART_LENGTH} characters.": "Ang {label} ay hanggang {MAX_NAME_PART_LENGTH} na characters lang.",
    "{label} can be at most {limit} characters.": "Ang {label} ay hanggang {limit} na characters lang.",
    "{label} must be a whole number from {low} to {high}.": "Ang {label} ay dapat buong numero mula {low} hanggang {high}.",
    "The middle initial must be a letter.": "Ang middle initial ay dapat isang letra.",
    "Unknown role.": "Hindi kilalang role.",
    "Unknown sort.": "Hindi kilalang sort.",
    "Choose a grade from the list.": "Pumili ng grade mula sa listahan.",
    "Choose grades from the list.": "Pumili ng mga grade mula sa listahan.",
    "Choose a grade, section or gender to change.": "Pumili ng grade, section o kasarian na babaguhin.",
    "Choose a gender.": "Pumili ng kasarian.",
    "A school year can have at most {MAX_TERMS_PER_YEAR} terms.": "Hanggang {MAX_TERMS_PER_YEAR} term lang ang isang school year.",
    "Choose a term from the list.": "Pumili ng term mula sa listahan.",
    "Term not found.": "Hindi nakita ang term.",
    "The days overlap with {value} ({value2} to {value3}).": "Nagsasapaw ang mga araw sa {value} ({value2} hanggang {value3}).",
    "There is already a term named {name}.": "May term na nang may pangalang {name}.",
    "Type the name of the term.": "I-type ang pangalan ng term.",
    "The name is missing.": "Walang pangalan.",
    "The same student as row {value}.": "Parehong estudyante ng row {value}.",
    "The file needs a column of names (\"Name\", \"Student\", or \"Last name\" and \"First name\") and a Gender column.":
        "Kailangan ng file ang isang column ng pangalan (\"Name\", \"Student\", o \"Last name\" at \"First name\") at isang Gender column.",
    "Gender must be Male or Female.": "Ang kasarian ay dapat Male o Female.",
    "{grade} is disabled. Choose another grade (Settings page).": "Naka-disable ang {grade}. Pumili ng ibang grade (Settings page).",
    "Section can be at most {MAX_SECTION_LENGTH} characters.": "Ang section ay hanggang {MAX_SECTION_LENGTH} na characters lang.",
    "Could not make a username for {name}. Type one in the file.": "Hindi makagawa ng username para kay {name}. Mag-type ng isa sa file.",
    "The username \"{username}\" is already taken.": "Gamit na ang username na \"{username}\".",
    "The username \"{username}\" is used twice in the file (rows {value} and {number}).": "Dalawang beses ginamit ang username na \"{username}\" sa file (mga row {value} at {number}).",
    "Write the name as Last name, First name (e.g. Bautista, Ana Marie).": "Isulat ang pangalan bilang Apelyido, Pangalan (hal. Bautista, Ana Marie).",
    "Only students can be {verb}d here.": "Mga estudyante lang ang puwedeng {verb} dito.",
    "Choose at least one student.": "Pumili ng kahit isang estudyante.",
    "Download at most {MAX_BATCH} students at a time.": "Hanggang {MAX_BATCH} na estudyante lang ang maida-download nang sabay.",
    "{value} at most {MAX_BATCH} students at a time.": "{value} hanggang {MAX_BATCH} na estudyante lang nang sabay.",
    "The login details are not valid.": "Hindi valid ang mga login details.",
    "There are no login details to download.": "Walang login details na maida-download.",
    "Choose an Excel file (.xlsx).": "Pumili ng Excel file (.xlsx).",
    "This is not an Excel .xlsx file. In Excel, use Save As → Excel Workbook (.xlsx).": "Hindi ito Excel .xlsx file. Sa Excel, gamitin ang Save As → Excel Workbook (.xlsx).",
    "Choose a Word (.docx) file.": "Pumili ng Word (.docx) file.",
    "This is not a Word .docx file. In Word, use Save As → Word Document (.docx).": "Hindi ito Word .docx file. Sa Word, gamitin ang Save As → Word Document (.docx).",
    "The file is too big (at most {megabytes} MB).": "Masyadong malaki ang file (hanggang {megabytes} MB lang).",
    "That account is already linked to another teacher.": "Naka-link na ang account na iyon sa ibang teacher.",
    "Choose one of the teacher accounts.": "Pumili ng isa sa mga teacher account.",
    # --- Classes and students in a class ---
    "Class not found.": "Hindi nahanap ang class.",
    "You already have a class with this name and subject.": "May class ka na na may ganitong pangalan at subject.",
    "No students to add.": "Walang estudyanteng idadagdag.",
    "This student is already in the class.": "Nasa class na ang estudyanteng ito.",
    "Student not found.": "Hindi nahanap ang estudyante.",
    "Student not found in this class.": "Hindi nahanap ang estudyante sa class na ito.",
    "One of the students is not in this class.": "Ang isa sa mga estudyante ay wala sa class na ito.",
    "A class is listed twice.": "Dalawang beses nakalista ang isang class.",
    # --- School years and settings ---
    "School year not found.": "Hindi nahanap ang school year.",
    "This school year already exists.": "Mayroon nang ganitong school year.",
    "Write the school year like \"2026-2027\".": "Isulat ang school year na gaya ng \"2026-2027\".",
    "Choose whether to copy last year's classes.": "Pumili kung kokopyahin ang mga class noong nakaraang taon.",
    "This school year is over. You can only look at it.": "Tapos na ang school year na ito. Matitingnan mo na lang ito.",
    "Add a link or a GCash number before turning the support link on.": "Maglagay ng link o GCash number bago i-on ang support link.",
    "Button text can be at most {MAX_LABEL_LENGTH} characters.": "Ang text ng button ay hanggang {MAX_LABEL_LENGTH} na characters lang.",
    "GCash name can be at most {MAX_GCASH_NAME_LENGTH} characters.": "Ang GCash name ay hanggang {MAX_GCASH_NAME_LENGTH} na characters lang.",
    "GCash number must be a mobile number like 0917 123 4567.": "Ang GCash number ay dapat mobile number na gaya ng 0917 123 4567.",
    "Link must be a web address starting with http:// or https://.": "Ang link ay dapat web address na nagsisimula sa http:// o https://.",
    "Message can be at most {MAX_MESSAGE_LENGTH} characters.": "Ang message ay hanggang {MAX_MESSAGE_LENGTH} na characters lang.",
    "Support link is not valid.": "Hindi valid ang support link.",
    "Choose teachers, students, or everyone.": "Pumili ng mga teacher, estudyante, o lahat.",
    "Choose on or off.": "Pumili ng on o off.",
    "Choose whether to show the support link.": "Pumili kung ipapakita ang support link.",
    "Choose when the feedback pop-up opens.": "Pumili kung kailan bubukas ang feedback pop-up.",
    "Choose when to show the pop-up from the list.": "Pumili mula sa listahan kung kailan ipapakita ang pop-up.",
    # --- Feedback ---
    "Only teachers and students give feedback.": "Mga teacher at estudyante lang ang nagbibigay ng feedback.",
    "Choose a rating for at least one question.": "Pumili ng rating para sa kahit isang tanong.",
    "Unknown question.": "Hindi kilalang tanong.",
    "A rating is a whole number from {MIN_RATING} to {MAX_RATING}.": "Ang rating ay buong numero mula {MIN_RATING} hanggang {MAX_RATING}.",
    "Please rate every question.": "Paki-rate ang bawat tanong.",
    "You already sent your feedback. Thank you!": "Naipadala mo na ang feedback mo. Salamat!",
    # --- Activities, sections and questions ---
    "Activity not found.": "Hindi nahanap ang activity.",
    "Part not found.": "Hindi nahanap ang part.",
    "Title is required.": "Kailangan ang title.",
    "Title can be at most {MAX_TITLE_LENGTH} characters.": "Ang title ay hanggang {MAX_TITLE_LENGTH} na characters lang.",
    "Subject is required.": "Kailangan ang subject.",
    "Subject can be at most 100 characters.": "Ang subject ay hanggang 100 characters lang.",
    "Subject can be at most {MAX_NAME_LENGTH} characters.": "Ang subject ay hanggang {MAX_NAME_LENGTH} na characters lang.",
    "Subject not found.": "Hindi nahanap ang subject.",
    "Sections must be a list.": "Dapat listahan ang mga section.",
    "An activity can have at most {MAX_SECTIONS} sections.": "Hanggang {MAX_SECTIONS} na section lang ang puwede sa isang activity.",
    "Section not found.": "Hindi nahanap ang section.",
    "Section {number} is not valid.": "Hindi valid ang Section {number}.",
    "Section {number}: unknown kind of section.": "Section {number}: hindi kilalang uri ng section.",
    "Section {number}: unknown text format.": "Section {number}: hindi kilalang text format.",
    "Section {number}: the title can be at most {MAX_TITLE_LENGTH} characters.": "Section {number}: ang title ay hanggang {MAX_TITLE_LENGTH} na characters lang.",
    "Section {number}: the text can be at most {MAX_DESCRIPTION_LENGTH} characters.": "Section {number}: ang text ay hanggang {MAX_DESCRIPTION_LENGTH} na characters lang.",
    "Section {number} is empty. Type a title or description, or delete it.": "Walang laman ang Section {number}. Mag-type ng title o description, o i-delete ito.",
    "Section {number}: the questions are not valid.": "Section {number}: hindi valid ang mga tanong.",
    "Section {number} is an activity with no questions. Add a question, or delete it.": "Ang Section {number} ay activity na walang tanong. Magdagdag ng tanong, o i-delete ito.",
    "Section {number}: at most {MAX_QUESTIONS_PER_SECTION} questions.": "Section {number}: hanggang {MAX_QUESTIONS_PER_SECTION} na tanong lang.",
    "Question not found.": "Hindi nahanap ang tanong.",
    "The student left this answer empty.": "Walang sagot ang estudyante dito.",
    "Nothing to save.": "Walang ise-save.",
    "Some answers changed since the page was loaded. Reload the page.": "May mga sagot na nagbago mula nang buksan ang page. I-reload ang page.",
    "Too many answers at once.": "Sobrang daming sagot nang sabay.",
    "The AI check is not available right now.": "Hindi available ang AI check ngayon.",
    "{where} is not valid.": "Hindi valid ang {where}.",
    "{where}: unknown question type.": "{where}: hindi kilalang uri ng tanong.",
    "{where}: type the question.": "{where}: i-type ang tanong.",
    "{where}: the question is too long.": "{where}: masyadong mahaba ang tanong.",
    "{where}: points must be a whole number from 1 to {MAX_POINTS}.": "{where}: ang points ay dapat buong numero mula 1 hanggang {MAX_POINTS}.",
    "{where}: the choices are not valid.": "{where}: hindi valid ang mga choice.",
    "{where}: give 2 to {maximum} choices.": "{where}: maglagay ng 2 hanggang {maximum} na choice.",
    "{where}: a choice is empty. Type it or remove it.": "{where}: walang laman ang isang choice. I-type ito o alisin.",
    "{where}: a choice can be at most {MAX_ANSWER_LENGTH} characters.": "{where}: ang choice ay hanggang {MAX_ANSWER_LENGTH} na characters lang.",
    "{where}: choose the correct answer.": "{where}: piliin ang tamang sagot.",
    "{where}: choose True or False as the correct answer.": "{where}: piliin ang True o False bilang tamang sagot.",
    "{where}: the answer is not valid.": "{where}: hindi valid ang sagot.",
    "{where}: type the correct answer.": "{where}: i-type ang tamang sagot.",
    "{where}: type the answer for each blank.": "{where}: i-type ang sagot sa bawat blank.",
    "{where}: put ___ (three underscores) where the blank goes.": "{where}: ilagay ang ___ (tatlong underscore) kung saan ang blank.",
    "{where}: an answer can be at most {MAX_ANSWER_LENGTH} characters.": "{where}: ang sagot ay hanggang {MAX_ANSWER_LENGTH} na characters lang.",
    "{where}: the guide for checking is too long.": "{where}: masyadong mahaba ang guide sa pag-check.",
    "{where}: the items are not valid.": "{where}: hindi valid ang mga item.",
    "{where}: give 2 to {MAX_MATCH_ITEMS} items to match.": "{where}: maglagay ng 2 hanggang {MAX_MATCH_ITEMS} na item na ima-match.",
    "{where}: item {number} is empty. Type it or remove it.": "{where}: walang laman ang item {number}. I-type ito o alisin.",
    "{where}: an item can be at most {MAX_ANSWER_LENGTH} characters.": "{where}: ang item ay hanggang {MAX_ANSWER_LENGTH} na characters lang.",
    "{where}: choose the match of item {number}.": "{where}: piliin ang match ng item {number}.",
    "Write a shorter question.": "Gumawa ng mas maikling tanong.",
    "Submissions allowed must be 1 to {MAX_ATTEMPTS_CHOICE}, or unlimited.": "Ang pinapayagang submissions ay 1 hanggang {MAX_ATTEMPTS_CHOICE}, o walang limit.",
    "A student already submitted this activity, so it can't be changed anymore (their scores must stay fair).":
        "May estudyanteng nakapag-submit na ng activity na ito, kaya hindi na ito mababago (para manatiling patas ang mga score).",
    "Add at least one section before giving this activity to a class.": "Magdagdag ng kahit isang section bago ibigay ang activity na ito sa class.",
    "This activity has no questions to score.": "Walang tanong sa activity na ito na i-score.",
    "There is already a section with this name.": "May section na may ganitong pangalan.",
    # --- Giving, opening, closing ---
    "Assignments must be a list.": "Dapat listahan ang mga assignment.",
    "An assignment is not valid.": "Hindi valid ang assignment.",
    "{label}: a chosen student is not in this class.": "{label}: ang napiling estudyante ay wala sa class na ito.",
    "{label}: choose at least one student, or give it to everyone.": "{label}: pumili ng kahit isang estudyante, o ibigay sa lahat.",
    "{DIRECT_CLASS_NAME} are not valid.": "Hindi valid ang {DIRECT_CLASS_NAME}.",
    "{DIRECT_CLASS_NAME}: a chosen student was not found or is deactivated.": "{DIRECT_CLASS_NAME}: ang napiling estudyante ay hindi nahanap o naka-deactivate.",
    "{DIRECT_CLASS_NAME}: choose at least one student.": "{DIRECT_CLASS_NAME}: pumili ng kahit isang estudyante.",
    "{class_label}: the due date is not valid.": "{class_label}: hindi valid ang due date.",
    "Choose a valid date.": "Pumili ng valid na date.",
    "You are already timed in.": "Naka-time in ka na.",
    "You are not timed in.": "Hindi ka naka-time in.",
    "The last day is before the first day.": "Mas maaga ang huling araw kaysa sa unang araw.",
    "Choose at most 62 days.": "Pumili ng hindi hihigit sa 62 araw.",
    "Choose open or closed.": "Pumili ng open o closed.",
    "Choose publish or unpublish.": "Pumili ng publish o unpublish.",
    "Open the activity before closing it.": "Buksan muna ang activity bago ito isara.",
    "Open the activity first: students can't answer while it is closed.": "Buksan muna ang activity: hindi makakasagot ang mga estudyante habang sarado ito.",
    "Students in {name} already submitted, so it can't be taken back.": "May mga estudyante sa {name} na nakapag-submit na, kaya hindi na ito mababawi.",
    "Students you gave it to directly already submitted, so it can't be taken back.": "May mga estudyanteng direkta mong binigyan na nakapag-submit na, kaya hindi na ito mababawi.",
    "This activity is closed. You can read it, but you can't change your answers.": "Sarado na ang activity na ito. Mababasa mo ito, pero hindi mo na mababago ang mga sagot mo.",
    # --- Checking, results, paper scores ---
    "Not found.": "Hindi nahanap.",
    "Page not found.": "Hindi nahanap ang page.",
    "Paper score not found.": "Hindi nahanap ang paper score.",
    "Answers are not valid.": "Hindi valid ang mga sagot.",
    "An answer is not valid.": "Hindi valid ang sagot.",
    "An answer is too long (at most {MAX_ANSWER_LENGTH} characters).": "Masyadong mahaba ang sagot (hanggang {MAX_ANSWER_LENGTH} na characters lang).",
    "An answer is too long (at most {limit} characters).": "Masyadong mahaba ang sagot (hanggang {limit} na characters lang).",
    "A remark is not valid.": "Hindi valid ang remark.",
    "A remark is too long (at most {MAX_FEEDBACK_LENGTH} characters).": "Masyadong mahaba ang remark (hanggang {MAX_FEEDBACK_LENGTH} na characters lang).",
    "Points are not valid.": "Hindi valid ang points.",
    "Points must be a whole number from 0 to {value}.": "Ang points ay dapat buong numero mula 0 hanggang {value}.",
    "The score must be a whole number from 0 to {possible}.": "Ang score ay dapat buong numero mula 0 hanggang {possible}.",
    "The note can be at most {MAX_NOTE_LENGTH} characters.": "Ang note ay hanggang {MAX_NOTE_LENGTH} na characters lang.",
    "This is a paper score: change its total instead.": "Paper score ito: palitan na lang ang total nito.",
    "Choose whether to release the scores.": "Pumili kung ilalabas ang mga score.",
    "Choose whether to exclude the student.": "Pumili kung ie-exclude ang estudyante.",
    "Add the student back first.": "Idagdag muna ulit ang estudyante.",
    "This student already submitted, so they can't be excluded.": "Nakapag-submit na ang estudyanteng ito, kaya hindi siya puwedeng i-exclude.",
    "This student doesn't have this activity.": "Wala sa estudyanteng ito ang activity na ito.",
    "The student hasn't started yet.": "Hindi pa nagsisimula ang estudyante.",
    "The student hasn't submitted this attempt yet.": "Hindi pa nakapag-submit ang estudyante ng attempt na ito.",
    "The student is already answering (not submitted yet).": "Nagsasagot na ang estudyante (hindi pa naka-submit).",
    "Submit this activity first.": "I-submit muna ang activity na ito.",
    "You already submitted this activity.": "Naka-submit ka na sa activity na ito.",
    "You have used all your tries for this activity.": "Naubos mo na ang lahat ng try mo sa activity na ito.",
    "Your teacher already scored this from your paper.": "Na-score na ito ng teacher mo mula sa paper mo.",
    # --- Attendance ---
    "Send the attendance as a list of students.": "Ipadala ang attendance bilang listahan ng mga estudyante.",
    "Each student must be present, late, absent or excused.": "Bawat estudyante ay dapat present, late, absent o excused.",
    "You can't take attendance for a day that has not come yet.": "Hindi ka puwedeng mag-attendance para sa araw na hindi pa dumarating.",
    "The From date must be before the To date.": "Ang From date ay dapat bago ang To date.",
    "The first day must not be after the last day.": "Ang unang araw ay hindi dapat lampas sa huling araw.",
    # --- Schedule ---
    "Add the sections, teachers and their subjects first.": "Idagdag muna ang mga section, teacher at ang mga subject nila.",
    "Build the schedule first.": "I-build muna ang schedule.",
    "Both periods are free.": "Libre ang dalawang period.",
    "Choose the unavailable periods again.": "Piliin ulit ang mga period na hindi available.",
    "Choose two different periods.": "Pumili ng dalawang magkaibang period.",
    "Choose two periods.": "Pumili ng dalawang period.",
    "Teacher not found.": "Hindi nahanap ang teacher.",
    "This teacher still has subjects. Remove or change those first.": "May mga subject pa ang teacher na ito. Alisin o palitan muna ang mga iyon.",
    # --- Schedule: days and sessions a day ---
    "The schedule can not be built, so nothing was changed. {reasons}": "Hindi ma-build ang schedule, kaya walang binago. {reasons}",
    "Choose the subjects again.": "Piliin ulit ang mga subject.",
    "{name} has {subject} twice in the list.": "Dalawang beses nasa listahan ang {subject} ng {name}.",
    "{name} already has {subject} with another teacher.": "Nasa ibang teacher na ang {subject} ng {name}.",
    "All the periods of this subject are already in the timetable.": "Nasa timetable na ang lahat ng period ng subject na ito.",
    "{value} already has a class then. Choose a free period.": "May class na ang {value} sa oras na iyan. Pumili ng libreng period.",
    "A day can have at most {MAX_PERIODS} periods.": "Hanggang {MAX_PERIODS} na period lang sa isang araw.",
    "Add at least one period.": "Magdagdag ng kahit isang period.",
    "Choose at least one school day.": "Pumili ng kahit isang araw ng pasok.",
    "Every grade and every day must have the same class hours.": "Dapat pareho ang oras ng klase ng bawat grade at bawat araw.",
    "Not saved. These subjects are only on days or periods you removed: {names}. Change their days or periods first.": "Hindi na-save. Nasa mga araw o period lang na inalis mo ang mga subject na ito: {names}. Baguhin muna ang mga araw o period nila.",
    "The period {start} to {end} must end after it starts.": "Dapat matapos ang period na {start} hanggang {end} pagkatapos nitong magsimula.",
    "The periods {start} to {end} and {next_start} to {next_end} overlap.": "Nagsasapawan ang mga period na {start} hanggang {end} at {next_start} hanggang {next_end}.",
    "Write one official time, or {days} with a comma between them.": "Magsulat ng isang official time, o {days} na may comma sa pagitan.",
    "Write the class hours again.": "Isulat ulit ang oras ng klase.",
    "Write the start and end time of every period.": "Isulat ang simula at katapusan ng bawat period.",
    "{day} is not a school day in the Class hours sheet.": "Hindi araw ng pasok ang {day} sa Class hours sheet.",
    "{day} is not a school day in the Class hours sheet. It is not used.": "Hindi araw ng pasok ang {day} sa Class hours sheet. Hindi ito ginamit.",
    "Choose if students may have gaps.": "Piliin kung puwedeng may gap ang mga student.",
    "No timetable without gaps was found, so nothing was changed. Still with a gap: {where}. Build again, or loosen the days, periods or teacher limits.":
        "Walang nahanap na timetable na walang gap, kaya walang binago. May gap pa: {where}. I-build ulit, o luwagan ang mga araw, period o limit ng teacher.",
    "Choose the days again.": "Piliin ulit ang mga araw.",
    "{per_week} periods a week do not fit in the days and periods you chose.":
        "Hindi kasya ang {per_week} na period sa isang linggo sa mga araw at period na pinili mo.",
    "Choose at least {value} periods for {per_day} sessions a day.": "Pumili ng hindi bababa sa {value} period para sa {per_day} session sa isang araw.",
    "Periods: write period numbers from 1 to {period_count}, such as 1, 2 or 4-6.": "Periods: magsulat ng mga numero ng period mula 1 hanggang {period_count}, tulad ng 1, 2 o 4-6.",
    "{value} needs {value2} periods, but only {open_slots} of the days and periods chosen for it are open.":
        "Kailangan ng {value} ng {value2} na period, pero {open_slots} lang ang bukas sa mga araw at period na pinili para dito.",
    "{value} of {value2} needs at least {size} periods in the Section rules sheet for {value3} sessions a day.":
        "Kailangan ng {value} ng {value2} ng hindi bababa sa {size} period sa Section rules sheet para sa {value3} session sa isang araw.",
    "{value} of {value2} needs {value3} periods, but {name} can only teach {room} in its days and periods.":
        "Kailangan ng {value} ng {value2} ng {value3} na period, pero {room} lang ang kayang ituro ni {name} sa mga araw at period nito.",
    "Sessions a day must be a whole number from 1 to {period_count}.": "Ang mga session sa isang araw ay dapat buong numero mula 1 hanggang {period_count}.",
    "Not saved. {per_week} a week with {per_day} a day needs {value} days, but only {days} can be used. Choose a bigger number in A day, or more days.":
        "Hindi na-save. Ang {per_week} sa isang linggo na {per_day} sa isang araw ay nangangailangan ng {value} araw, pero {days} lang ang puwede. Pumili ng mas malaking numero sa Sa isang araw, o dagdagan ang mga araw.",
    "{value} of {value2}: {value3} sessions a week do not fit on {days} days with {value4} a day.":
        "{value} ng {value2}: hindi kasya ang {value3} na session sa isang linggo sa {days} araw kung {value4} sa isang araw.",
    "{value} is on {used} days a week, it should be on {needed}.": "Nasa {used} araw sa isang linggo ang {value}, dapat ay {needed} lang.",
    # --- Schedule side by side ---
    "Choose the periods again.":
        "Piliin ulit ang mga period.",
    "There is nothing to save.":
        "Walang ise-save.",
    "Choose a section or a teacher.":
        "Pumili ng section o teacher.",
    "Both are at the same time. Choose two different times.":
        "Pareho ang oras ng dalawa. Pumili ng dalawang magkaibang oras.",
    # --- Schedule Word files ---
    "This Word file has no header, so there is no letterhead to use.":
        "Walang header ang Word file na ito, kaya walang magagamit na letterhead.",
    "Choose a Word file (.docx).":
        "Pumili ng Word file (.docx).",
    "Write at most {MAX_CELL_LENGTH} characters in a cell.":
        "Hanggang {MAX_CELL_LENGTH} na characters lang sa isang cell.",
    "Keep the first column of this sheet as it is in the form.":
        "Huwag baguhin ang unang column ng sheet na ito.",
    # --- Schedule import from Excel ---
    "A name can be at most {MAX_NAME_LENGTH} characters.":
        "Ang pangalan ay hanggang {MAX_NAME_LENGTH} na characters lang.",
    "A period is {minutes} minutes. The minutes in this row are not used.":
        "{minutes} minutes ang isang period. Hindi ginamit ang minutes sa row na ito.",
    "A subject can be at most {MAX_SHORT_LENGTH} characters. Use a shorter name.":
        "Ang subject ay hanggang {MAX_SHORT_LENGTH} na characters lang. Gumamit ng mas maikling pangalan.",
    "Choose Must or Prefer.":
        "Pumili ng Must o Prefer.",
    "Grade, strand and room can be at most {MAX_SHORT_LENGTH} characters.":
        "Ang grade, strand at room ay hanggang {MAX_SHORT_LENGTH} na characters lang.",
    "Most periods a day and longest gap must be whole numbers up to {periods_a_day}.":
        "Dapat buong numero hanggang {periods_a_day} ang pinakamaraming period sa isang araw at pinakamahabang gap.",
    "Sessions a week must be a whole number from 1 to {slots}.":
        "Dapat buong numero mula 1 hanggang {slots} ang sessions sa isang linggo.",
    "The file has no \"{title}\" sheet. Download the form and fill it in.":
        "Walang \"{title}\" na sheet ang file. I-download ang form at sagutan ito.",
    "The number of sections is {value} but {value2} are listed.":
        "{value} ang bilang ng section pero {value2} ang nakalista.",
    "The sheet \"{title}\" does not have the columns of the form. Download the form again and copy your rows into it.":
        "Wala sa sheet na \"{title}\" ang mga column ng form. I-download ulit ang form at kopyahin doon ang mga row mo.",
    "The sheet \"{title}\" has more than {MAX_SHEET_ROWS} rows.":
        "Mahigit {MAX_SHEET_ROWS} ang row ng sheet na \"{title}\".",
    "The username {username} is used twice.":
        "Dalawang beses ginamit ang username na {username}.",
    "There are no sections of that grade.":
        "Walang section sa grade na iyon.",
    "There are no sections.":
        "Walang mga section.",
    "There are no subjects.":
        "Walang mga subject.",
    "There is no active teacher account with the username {username}.":
        "Walang active na teacher account na may username na {username}.",
    "This sheet is not read. Use Teacher limits or Section rules.":
        "Hindi binabasa ang sheet na ito. Gamitin ang Teacher limits o Section rules.",
    "Write the days like Mon, Tue, Wed or Mon to Wed.":
        "Isulat ang mga araw nang ganito: Mon, Tue, Wed o Mon to Wed.",
    "Write the section name.":
        "Isulat ang pangalan ng section.",
    "Write the section or strand and the subject.":
        "Isulat ang section o strand at ang subject.",
    "Write the subject.":
        "Isulat ang subject.",
    "Write the teacher's name.":
        "Isulat ang pangalan ng teacher.",
    "Write which sections.":
        "Isulat kung aling mga section.",
    "{name} already has a rule for {subject}.":
        "May rule na ang {name} para sa {subject}.",
    "{name} already has {subject}, with {value}.":
        "May {subject} na ang {name}, kay {value}.",
    "{name} has {total} periods a week but only {slots} fit.":
        "May {total} na period sa isang linggo ang {name} pero {slots} lang ang kasya.",
    "{name} has {total} periods a week to teach but can only teach {room}.":
        "May {total} na period sa isang linggo na ituturo si {name} pero {room} lang ang kaya niya.",
    "{name} is not in the Sections sheet.":
        "Wala ang {name} sa Sections sheet.",
    "{name} is not in the Teaching load sheet.":
        "Wala si {name} sa Teaching load sheet.",
    "{name} is written twice.":
        "Dalawang beses nakasulat ang {name}.",
    "{name} takes {subject}, but no teacher has it in the Teaching load sheet.":
        "May {subject} ang {name}, pero walang teacher nito sa Teaching load sheet.",
    "{subject} is not in the subjects of {name} in the Sections sheet.":
        "Wala ang {subject} sa mga subject ng {name} sa Sections sheet.",
    "{target} does not have {subject}.":
        "Walang {subject} ang {target}.",
    "{target} is not a section or a strand in the Sections sheet.":
        "Hindi section o strand sa Sections sheet ang {target}.",
    "{value} of {value2} needs {value3} periods on its days, but {name} can only teach {room} then.":
        "Kailangan ng {value} ng {value2} ng {value3} na period sa mga araw nito, pero {room} lang ang kayang ituro ni {name} sa mga iyon.",
    "{day}: write period numbers from 1 to {periods_a_day}, such as 6 or 4-6, or All.":
        "{day}: magsulat ng numero ng period mula 1 hanggang {periods_a_day}, gaya ng 6 o 4-6, o All.",
    "{other} and {name} look alike. Check if they are the same.":
        "Magkahawig ang {other} at {name}. I-check kung iisa lang sila.",
    # --- Log, chat, others ---
    "Choose day, category or role.": "Pumili ng araw, category o role.",
    "Unknown category.": "Hindi kilalang category.",
    "Write what you are looking for.": "Isulat ang hinahanap mo.",
    "You reached today's limit. Try again tomorrow.": "Naabot mo na ang limit ngayong araw. Subukan ulit bukas.",
    "This chat is full ({MAX_QUESTIONS_PER_CHAT} questions). Delete it and start a new chat.": "Puno na ang chat na ito ({MAX_QUESTIONS_PER_CHAT} na tanong). I-delete ito at magsimula ng bagong chat.",
    "The chatbot is not available right now.": "Hindi available ang chatbot ngayon.",
    # --- Error pages ---
    "Not allowed": "Hindi pinapayagan",
    "This address does not accept that kind of request.": "Hindi tumatanggap ang address na ito ng ganoong request.",
    "This is not allowed here.": "Hindi ito pinapayagan dito.",
    "Page not found": "Hindi nahanap ang page",
    "The page you are looking for does not exist, or the address is wrong.": "Wala ang page na hinahanap mo, o mali ang address.",
    "Not found": "Hindi nahanap",
    "Something went wrong": "May nangyaring mali",
    "Please try again in a moment. If it keeps happening, tell your admin.": "Subukan ulit pagkalipas ng sandali. Kung patuloy itong nangyayari, sabihin sa admin mo.",
    "Something went wrong. Please try again.": "May nangyaring mali. Subukan ulit.",
    # --- Game mode ---
    "Choose how many seconds each question has.": "Piliin kung ilang segundo ang bawat tanong.",
    "Students already started this activity, so it can't be changed to or from a game.":
        "May mga estudyanteng nagsimula na sa activity na ito, kaya hindi na ito mapapalitan papunta o mula sa game.",
    "A game can't have short answer questions. Remove them, or play it as a sheet.":
        "Hindi puwedeng may short answer na tanong ang game. Alisin ang mga ito, o laruin ito bilang sheet.",
    "This activity is a game. Play it from My activities.": "Game ang activity na ito. Laruin ito mula sa My activities.",
    "This question is no longer on your screen.": "Wala na sa screen mo ang tanong na ito.",
    # --- Maintenance mode ---
    "MyGuro is down for maintenance. Please try again in a little while.":
        "Naka-maintenance ang MyGuro ngayon. Subukan ulit pagkalipas ng ilang sandali.",
    "The message is too long (at most {MAX_MESSAGE_LENGTH} characters).":
        "Masyadong mahaba ang mensahe (hanggang {MAX_MESSAGE_LENGTH} na characters lang).",
}
