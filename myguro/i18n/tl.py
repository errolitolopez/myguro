"""Taglish: Tagalog with the everyday English words kept, the way people really talk.

Each key is the English sentence exactly as it is written in a page; the value is its Taglish. {name} is a
value the page fills in, and must be in both. A sentence with no entry here shows in English.
Keep in English: activity, score, submit, due, class, subject, teacher, password, login, and other words
people say in English. "po" only where a message speaks politely to the person, and only a little.
"""

TAGLISH = {
    # --- Shared: navbar, footer, quick jump ---
    "Dashboard": "Dashboard",
    "Users": "Users",
    "Schedule": "Schedule",
    "Log": "Log",
    "Activities": "Activities",
    "Classes": "Classes",
    "Language": "Language",
    "Theme": "Theme",
    "Change theme": "Palitan ang theme",
    "Account menu": "Account menu",
    "Notifications": "Mga notification",
    "Mark all as read": "Markahan lahat bilang nabasa",
    "No notifications yet.": "Wala pang notification.",
    "Unread": "Hindi pa nabasa",
    "Just now": "Ngayon lang",
    "{count} min ago": "{count} min ang nakalipas",
    "{count} h ago": "{count} oras ang nakalipas",
    "{title} is now open. You can answer it.": "Bukas na ang {title}. Puwede mo na itong sagutan.",
    "{title} is closed. You can still read it, but not answer it.": "Sarado na ang {title}. Mababasa mo pa ito, pero hindi mo na ito masasagutan.",
    "{title} is open again, but what you submit now is marked late.": "Bukas ulit ang {title}, pero mamarkahang late ang isa-submit mo ngayon.",
    "Your score for {title} is ready.": "Handa na ang score mo sa {title}.",
    "School year": "School year",
    "(current)": "(ngayon)",
    "Display": "Display",
    "Feedback": "Feedback",
    "Settings": "Settings",
    "Password": "Password",
    "Recovery code": "Recovery code",
    "Logout": "Mag-logout",
    "You are looking at the school year {year}. It is over, so nothing can be changed.":
        "Tinitingnan mo ang school year {year}. Tapos na ito, kaya wala nang mababago.",
    "Quick jump (Ctrl+K)": "Mabilis na lipat (Ctrl+K)",
    "Quick jump": "Mabilis na lipat",
    "Jump to...": "Lumipat sa...",
    "Search pages, classes and activities": "Maghanap ng pages, classes at activities",
    "Arrow keys to move · Enter to open · Esc to close": "Arrow keys para gumalaw · Enter para buksan · Esc para isara",
    "Page": "Page",
    "Class": "Class",
    "Activity": "Activity",
    "Nothing found.": "Walang nahanap.",
    "MyGuro is a free, non-profit tool for schools.": "Ang MyGuro ay libre at non-profit na tool para sa mga school.",
    # --- Login, forgot password, change password ---
    "Login": "Login",
    "Learning Management System": "Learning Management System",
    "Username": "Username",
    "e.g. jdelacruz": "hal. jdelacruz",
    # The Trouble logging in page
    "Trouble logging in?": "Hirap mag-log in?",
    "Find your problem below.": "Hanapin sa ibaba ang problema mo.",
    "Forgot your username?": "Nakalimutan mo ba ang username mo?",
    "It is usually the first letter of your first name and your last name, with no spaces:":
        "Kadalasan, ito ang unang letra ng first name mo at ang last name mo, nang walang space:",
    "Some have a number at the end, like jdelacruz2. Capital letters don't matter in a username. Still not sure? Ask your teacher.":
        "May iba na may numero sa dulo, gaya ng jdelacruz2. Hindi mahalaga ang malalaking letra sa username. Hindi pa rin sigurado? Magtanong sa teacher mo.",
    "If you made a recovery code, use it to choose a new password.":
        "Kung gumawa ka ng recovery code, gamitin ito para pumili ng bagong password.",
    "Use my recovery code": "Gamitin ang recovery code ko",
    "No recovery code? Ask your teacher or the admin to reset your password. You will choose your own when you log in.":
        "Walang recovery code? Hilingin sa teacher mo o sa admin na i-reset ang password mo. Pipili ka ng sarili mong password pagka-log in mo.",
    "Password not accepted?": "Hindi tinatanggap ang password?",
    "Passwords care about capital letters: check that Caps Lock is off. Tap the eye button to see what you typed.":
        "Mahalaga ang malalaking letra sa password: siguraduhing naka-off ang Caps Lock. I-tap ang mata para makita ang na-type mo.",
    "Too many wrong tries?": "Sobrang daming maling try?",
    "After {tries} wrong tries, you have to wait {minutes} minutes before trying again.":
        "Pagkatapos ng {tries} maling try, maghintay ng {minutes} minuto bago sumubok ulit.",
    "Account deactivated, or no account?": "Naka-deactivate ang account, o wala kang account?",
    "Only the admin makes accounts and turns them on. Ask your teacher or the admin.":
        "Ang admin lang ang gumagawa at nag-a-activate ng mga account. Magtanong sa teacher mo o sa admin.",
    "Remember my username on this device": "Tandaan ang username ko sa device na ito",
    "Show password": "Ipakita ang password",
    "Hide password": "Itago ang password",
    "Forgot your password?": "Nakalimutan mo ba ang password mo?",
    "Forgot password": "Nakalimutan ang password",
    "No account? Ask the admin to create one.": "Wala pang account? Magtanong sa admin para gumawa ng account.",
    "Enter your username and password.": "Ilagay ang username at password mo.",
    "Login failed.": "Hindi nakapag-login.",
    "Cannot reach the server. Check your connection.": "Hindi maabot ang server. Tingnan ang connection mo.",
    "Type your username and your recovery code, then choose a new password.":
        "I-type ang username at recovery code mo, tapos pumili ng bagong password.",
    "New password": "Bagong password",
    "Type the new password again": "I-type ulit ang bagong password",
    "Change my password": "Palitan ang password ko",
    "Go to login": "Pumunta sa login",
    "No recovery code? Ask the admin to reset your password.":
        "Walang recovery code? Magtanong sa admin para i-reset ang password mo.",
    "Back to login": "Balik sa login",
    "Enter your username and your recovery code.": "Ilagay ang username at recovery code mo.",
    "New password must be at least {min} characters.": "Ang bagong password ay dapat hindi bababa sa {min} na characters.",
    "The two new passwords don't match.": "Hindi magkatugma ang dalawang bagong password.",
    "Could not change the password.": "Hindi napalitan ang password.",
    "Your password was changed. Your recovery code can be used 1 more time.":
        "Napalitan na ang password mo. Magagamit mo pa ang recovery code mo ng 1 beses.",
    "Your password was changed. Your recovery code can be used {count} more times.":
        "Napalitan na ang password mo. Magagamit mo pa ang recovery code mo ng {count} beses.",
    "Your password was changed. Your recovery code is used up now: log in and make a new one.":
        "Napalitan na ang password mo. Ubos na ang gamit ng recovery code mo: mag-login at gumawa ng bago.",
    "Change password": "Palitan ang password",
    "Hi {name}! You're using a temporary password. Choose your own to continue.":
        "Hi {name}! Temporary password ang gamit mo. Pumili ng sarili mong password para magpatuloy.",
    "Current password": "Kasalukuyang password",
    "At least 6 characters.": "Hindi bababa sa 6 na characters.",
    "Save password": "I-save ang password",
    "Back to dashboard": "Balik sa dashboard",
    "Enter your current password.": "Ilagay ang kasalukuyang password mo.",
    "Could not save the password.": "Hindi na-save ang password.",
    # --- Recovery code ---
    "Your password is set. One more step: make a recovery code, so you can reset your password yourself if you forget it.":
        "Naka-set na ang password mo. Isang hakbang na lang: gumawa ng recovery code, para ikaw mismo ang makapag-reset ng password kapag nakalimutan mo ito.",
    "If you forget your password, this code lets you choose a new one without asking the admin. It is long and random, so nobody can guess it, and it works 3 times; after that you make a new one. Save it somewhere safe, like your phone's notes or a password manager. Anyone who has it can reset your password, so don't share it.":
        "Kapag nakalimutan mo ang password mo, gamit ang code na ito ay makakapili ka ng bago nang hindi na nagtatanong sa admin. Mahaba at random ito, kaya walang makakahula, at 3 beses lang itong gumagana; pagkatapos, gagawa ka ng bago. I-save ito sa ligtas na lugar, gaya ng notes sa phone mo o password manager. Kahit sino na may hawak nito ay makakapag-reset ng password mo, kaya huwag mo itong ibigay sa iba.",
    "Make a new code": "Gumawa ng bagong code",
    "Make a recovery code": "Gumawa ng recovery code",
    "Your current password": "Ang kasalukuyang password mo",
    "Making a new code stops the old one from working.": "Kapag gumawa ka ng bagong code, hindi na gagana ang luma.",
    "Replace your recovery code?": "Papalitan ba ang recovery code mo?",
    "Close": "Isara",
    "Your old code will stop working right away. If you saved it somewhere, that copy will not work any more. You will get a new code to save.":
        "Titigil agad ang pag-gana ng lumang code mo. Kung may na-save kang kopya, hindi na ito gagana. Bibigyan ka ng bagong code na isi-save.",
    "Keep my old code": "Panatilihin ang lumang code",
    "Replace it": "Palitan ito",
    "Could not load your recovery code.": "Hindi na-load ang recovery code mo.",
    "Could not make the code.": "Hindi nagawa ang code.",
    "You have a recovery code (made {day}). It can be used 1 more time to reset your password.":
        "May recovery code ka (ginawa noong {day}). Magagamit pa ito ng 1 beses para i-reset ang password mo.",
    "You have a recovery code (made {day}). It can be used {count} more times to reset your password.":
        "May recovery code ka (ginawa noong {day}). Magagamit pa ito ng {count} beses para i-reset ang password mo.",
    "Your recovery code is used up. Make a new one.": "Ubos na ang gamit ng recovery code mo. Gumawa ng bago.",
    "You don't have a recovery code yet.": "Wala ka pang recovery code.",
    "Your recovery code": "Ang recovery code mo",
    "Copy": "Kopyahin",
    "Copied": "Nakopya na",
    "Select the code and copy it": "I-select ang code at kopyahin ito",
    "Download": "I-download",
    "This code is shown only once and hides itself in {seconds} seconds. Save it now, for example in your phone's notes or a password manager. Anyone who has it can reset your password, so don't share it.":
        "Isang beses lang ipinapakita ang code na ito at kusa itong nagtatago sa loob ng {seconds} segundo. I-save na ito ngayon, halimbawa sa notes ng phone mo o sa password manager. Kahit sino na may hawak nito ay makakapag-reset ng password mo, kaya huwag mo itong ibigay sa iba.",
    "Hiding in 1 second.": "Magtatago sa loob ng 1 segundo.",
    "Hiding in {count} seconds.": "Magtatago sa loob ng {count} segundo.",
    "The code is hidden now and is not shown again. If you did not save it, make a new one (Settings, Account, Recovery code).":
        "Nakatago na ang code at hindi na ito ipapakita ulit. Kung hindi mo ito na-save, gumawa ng bago (Settings, Account, Recovery code).",
    # --- Student dashboard ---
    "Hi, {name}!": "Hi, {name}!",
    "You don't have a working recovery code. Without one, only the admin can reset your password.":
        "Wala kang gumaganang recovery code. Kung wala nito, admin lang ang makakapag-reset ng password mo.",
    "Make one now": "Gumawa na ngayon",
    "To do": "Gagawin pa",
    "Submitted": "Na-submit",
    "Loading...": "Naglo-load...",
    "Next due": "Susunod na due",
    "Progress": "Progress",
    "Latest score": "Pinakabagong score",
    "Subjects": "Subjects",
    "Average score": "Average na score",
    "Done": "Tapos na",
    "Chart values": "Mga value ng chart",
    "Name": "Pangalan",
    "Value": "Value",
    "Show in the chart": "Ipakita sa chart",
    "Bar chart of results": "Bar chart ng mga resulta",
    "My scores": "Mga score ko",
    "Due today": "Due ngayon",
    "Due tomorrow": "Due bukas",
    "Due in {days} days": "Due sa {days} araw",
    "Overdue by 1 day": "Lampas na ng 1 araw",
    "Overdue by {days} days": "Lampas na ng {days} araw",
    "{answered} of {questions} answered": "{answered} sa {questions} ang nasagot",
    "No due date": "Walang due date",
    "Continue": "Ituloy",
    "Start": "Simulan",
    "You're all caught up. Nothing to do right now.": "Tapos mo na lahat! Wala nang gagawin ngayon.",
    "Could not load your activities.": "Hindi na-load ang mga activity mo.",
    "Nothing given yet": "Wala pang ibinigay",
    "{done} of 1 activity done": "{done} sa 1 activity ang tapos na",
    "{done} of {total} activities done": "{done} sa {total} activities ang tapos na",
    "{count} submitted this week": "{count} ang na-submit ngayong linggo",
    "Scores show here once your teacher releases them.": "Lalabas dito ang mga score kapag inilabas na ng teacher mo.",
    "Your latest score": "Ang pinakabago mong score",
    "Same as the one before": "Pareho sa nauna",
    "Up {n}% from the one before": "Tumaas ng {n}% mula sa nauna",
    "Down {n}% from the one before": "Bumaba ng {n}% mula sa nauna",
    "All done, great job!": "Tapos na lahat, galing!",
    "No subject": "Walang subject",
    "Your scores will show here after you submit an activity.": "Lalabas dito ang mga score mo pagkatapos mong mag-submit ng activity.",
    "Your average score in each subject (only scores your teacher has released). Tap a bar to see its activities.":
        "Ang average na score mo sa bawat subject (mga score lang na inilabas na ng teacher mo). I-tap ang bar para makita ang mga activity.",
    "Activities you finished in each subject. Tap a bar to see them.":
        "Mga activity na natapos mo sa bawat subject. I-tap ang bar para makita ang mga ito.",
    "No released scores yet": "Wala pang inilabas na score",
    "Average {percent}%": "Average na {percent}%",
    "1 activity done": "1 activity ang tapos na",
    "{count} activities done": "{count} activities ang tapos na",
    "{subject}: your score on each activity. Tap a bar to open it.":
        "{subject}: ang score mo sa bawat activity. I-tap ang bar para buksan.",
    "Score not released yet": "Hindi pa inilalabas ang score",
    "Could not load the chart.": "Hindi na-load ang chart.",
    "The chart could not load. Check your internet connection.": "Hindi na-load ang chart. Tingnan ang internet connection mo.",
    # Tips and the feedback pop-up
    "Tip: ": "Tip: ",
    "Don't show tips": "Huwag nang ipakita ang tips",
    "Close tip": "Isara ang tip",
    "Your answers save as you go. You can also tap Save progress.":
        "Kusang nase-save ang mga sagot mo habang nagsasagot ka. Puwede mo ring i-tap ang Save progress.",
    "You can submit only once per try, so check for unanswered questions first.":
        "Isang beses ka lang puwedeng mag-submit sa bawat try, kaya tingnan muna kung may hindi pa nasasagot.",
    "Some activities let you try again after you submit.": "May mga activity na puwede mong ulitin pagkatapos mong mag-submit.",
    "Your score can stay hidden until your teacher releases it.": "Maaaring nakatago ang score mo hanggang ilabas ito ng teacher mo.",
    "Late work is still accepted. It is marked Late.": "Tinatanggap pa rin ang late na gawa. Mamarkahan itong Late.",
    "How is MyGuro for you?": "Kumusta ang MyGuro para sa iyo?",
    "It takes less than a minute, and your answers are private.": "Wala pang isang minuto, at pribado ang mga sagot mo.",
    "Give feedback": "Magbigay ng feedback",
    "Maybe later": "Mamaya na lang",
    # --- My activities ---
    "My activities": "Mga activity ko",
    "Show": "Ipakita",
    "{answered} / {questions} answered": "{answered} / {questions} ang nasagot",
    "Closed": "Sarado",
    "+{pending} pts to check": "+{pending} pts na susuriin pa",
    "Paper": "Paper",
    "Late": "Late",
    "Trying again · attempt {attempt} · {progress}": "Inuulit · attempt {attempt} · {progress}",
    "Can try again": "Puwedeng ulitin",
    "Overdue · was due {day}": "Lampas na · due noong {day}",
    "Due {day}": "Due sa {day}",
    "In progress · {progress}": "Ginagawa pa · {progress}",
    "Not started yet": "Hindi pa nasisimulan",
    "Nothing submitted yet.": "Wala pang na-submit.",
    "Nothing to do. Great job!": "Wala nang gagawin. Galing!",
    "All subjects": "Lahat ng subjects",
    # --- My record ---
    "Record": "Record",
    "My record": "Record ko",
    "Overview": "Buod",
    "Only scores your teacher has released are counted.": "Mga score lang na inilabas na ng teacher mo ang binibilang.",
    "activities done": "activity ang tapos",
    "submitted late": "na-submit nang late",
    "No scores yet": "Wala pang score",
    "In progress": "Ginagawa pa",
    "No average yet": "Wala pang average",
    "Average {percent}%": "Average {percent}%",
    "Nothing has been given to you yet.": "Wala pang ibinibigay sa iyo.",
    "Could not load your record.": "Hindi na-load ang record mo.",
    # --- Terms (the term filters on the teacher's and the student's pages) ---
    "Term": "Term",
    "Whole year": "Buong taon",
    "No term": "Walang term",
    "Show the whole year": "Ipakita ang buong taon",
    "{count} more to do in other terms.": "{count} pa ang gagawin sa ibang term.",
    # --- The answer page ---
    "Activity": "Activity",
    "No answer": "Walang sagot",
    "True": "True",
    "False": "False",
    "Blank {number}": "Blank {number}",
    "Answer for item {number}": "Sagot para sa item {number}",
    "Tap to choose": "I-tap para pumili",
    "Choices": "Mga choices",
    "Clear item {number}": "Burahin ang sagot sa item {number}",
    "Tap a choice, then tap the item it matches. You can also drag a choice onto an item.":
        "I-tap ang isang choice, tapos i-tap ang item na kapares nito. Puwede mo ring i-drag ang choice sa item.",
    "Write your answer here...": "Isulat dito ang sagot mo...",
    "Your answer": "Ang sagot mo",
    "Teacher's remark: ": "Remark ng teacher: ",
    "Not saved yet...": "Hindi pa na-save...",
    "Saved at {time}": "Na-save noong {time}",
    "Saving...": "Sine-save...",
    "Could not save.": "Hindi na-save.",
    "Not saved — check your connection": "Hindi na-save — tingnan ang connection mo",
    "1 pt": "1 pt",
    "{points} pts": "{points} pts",
    "(+{pending} to check)": "(+{pending} susuriin pa)",
    "Attempt {attempt} (no limit)": "Attempt {attempt} (walang limit)",
    "Attempt {attempt} of {max}": "Attempt {attempt} sa {max}",
    "{earned} / {possible} points": "{earned} / {possible} points",
    "{attempt}. Your last submitted score: {score}. Submitting again replaces it — your latest submission counts.":
        "{attempt}. Ang huli mong na-submit na score: {score}. Kapag nag-submit ka ulit, mapapalitan ito — ang pinakabago mong submission ang binibilang.",
    "Your score": "Score mo",
    "Your teacher will show the scores when everyone is done.": "Ipapakita ng teacher mo ang mga score kapag tapos na ang lahat.",
    "Scored by your teacher from your paper.": "Na-score ng teacher mo mula sa paper mo.",
    "1 more point from short answers: waiting for your teacher to check.":
        "1 pang point mula sa short answers: hinihintay na masuri ng teacher mo.",
    "{count} more points from short answers: waiting for your teacher to check.":
        "{count} pang points mula sa short answers: hinihintay na masuri ng teacher mo.",
    "Everything is checked.": "Tapos nang suriin ang lahat.",
    "{attempt} · you can try again": "{attempt} · puwede kang umulit",
    "{attempt} · 1 try left": "{attempt} · 1 try na lang",
    "{attempt} · {count} tries left": "{attempt} · {count} tries pa",
    "{attempt} · no tries left": "{attempt} · wala nang natitirang try",
    "All answers saved": "Na-save na ang lahat ng sagot",
    "Could not load the activity.": "Hindi na-load ang activity.",
    "This is your last try: you can't change your answers after submitting.":
        "Ito na ang huli mong try: hindi mo na mababago ang mga sagot mo pagkatapos mag-submit.",
    "After submitting you can still try again (no limit); your latest submission counts.":
        "Pagkatapos mag-submit, puwede ka pang umulit (walang limit); ang pinakabago mong submission ang binibilang.",
    "After submitting you can still try again (1 more try); your latest submission counts.":
        "Pagkatapos mag-submit, puwede ka pang umulit (1 pang try); ang pinakabago mong submission ang binibilang.",
    "After submitting you can still try again ({count} more tries); your latest submission counts.":
        "Pagkatapos mag-submit, puwede ka pang umulit ({count} pang tries); ang pinakabago mong submission ang binibilang.",
    "1 question has no answer yet.": "1 tanong ang wala pang sagot.",
    "{count} questions have no answer yet.": "{count} tanong ang wala pang sagot.",
    "Could not submit.": "Hindi na-submit.",
    "Cannot reach the server. Your answers are kept here; try again.":
        "Hindi maabot ang server. Nakatabi pa rito ang mga sagot mo; subukan ulit.",
    "Could not start again.": "Hindi nasimulan ulit.",
    "Submitted late": "Na-submit nang late",
    "Try again": "Ulitin",
    "This activity is closed. You can read the questions again to review, but you can't change your answers.":
        "Sarado na ang activity na ito. Puwede mong basahin ulit ang mga tanong para mag-review, pero hindi mo na mababago ang mga sagot mo.",
    "Re-opened activity: late submission": "Na-re-open na activity: late submission",
    "Your teacher re-opened this activity after it was closed. You can still answer it, but it will be marked late when you submit.":
        "Na-re-open ng teacher mo ang activity na ito matapos itong isara. Puwede mo pa itong sagutan, pero mamarkahan itong late kapag nag-submit ka.",
    "Next time, submit before the activity is closed.": "Sa susunod, mag-submit bago isara ang activity.",
    "This activity was re-opened, so it will be submitted as late.": "Na-re-open ang activity na ito, kaya isa-submit ito bilang late.",
    "Re-opened · will be late": "Na-re-open · magiging late",
    "Your answers are hidden after you submit. You can still read the questions below.":
        "Nakatago ang mga sagot mo pagkatapos mong mag-submit. Mababasa mo pa rin ang mga tanong sa ibaba.",
    "Save progress": "I-save ang progress",
    "Submit": "Submit",
    "Submit your answers?": "I-submit na ba ang mga sagot mo?",
    "You can't change your answers after submitting.": "Hindi mo na mababago ang mga sagot mo pagkatapos mag-submit.",
    "Not yet": "Hindi pa",
    # One part (activity section) per page, each marked as done before the next
    "Mark as done": "Markahang tapos",
    "Parts": "Mga part",
    "Previous part": "Naunang part",
    "Next part": "Susunod na part",
    "Part {number} of {count}": "Part {number} sa {count}",
    "You marked this part as done. You can read it, but you can't change its answers.":
        "Minarkahan mo nang tapos ang part na ito. Mababasa mo ito, pero hindi mo na mababago ang mga sagot dito.",
    "Mark this part as done?": "Markahang tapos ang part na ito?",
    "You can't change the answers of this part after this. You can still read it.":
        "Hindi mo na mababago ang mga sagot sa part na ito pagkatapos nito. Mababasa mo pa rin ito.",
    "1 question in this part has no answer yet.": "1 tanong sa part na ito ang wala pang sagot.",
    "{count} questions in this part have no answer yet.": "{count} tanong sa part na ito ang wala pang sagot.",
    "Could not mark the part as done.": "Hindi na-markahang tapos ang part.",
    # --- Feedback ---
    "Rate MyGuro": "I-rate ang MyGuro",
    "Tap the stars: 1 is poor and 5 is excellent. Rate every question, then send. Your answers are private: the admin only sees totals, never who answered. You can send feedback once.":
        "I-tap ang mga star: 1 ang pinakamababa at 5 ang pinakamataas. I-rate ang bawat tanong, tapos i-send. Pribado ang mga sagot mo: totals lang ang nakikita ng admin, hindi kung sino ang sumagot. Isang beses ka lang puwedeng magpadala ng feedback.",
    "Thank you! Your feedback was sent.": "Salamat! Naipadala na ang feedback mo.",
    "You already sent your feedback. Thank you!": "Naipadala mo na ang feedback mo. Salamat!",
    "Send feedback": "Ipadala ang feedback",
    "{value} of {max}": "{value} sa {max}",
    "Could not load the questions.": "Hindi na-load ang mga tanong.",
    "Please rate every question.": "Paki-rate ang bawat tanong.",
    "Could not send your feedback.": "Hindi naipadala ang feedback mo.",
    # The questions people rate (they live in domain/feedback.py)
    "MyGuro is easy to use.": "Madaling gamitin ang MyGuro.",
    "The text is easy to read on my screen.": "Madaling basahin ang text sa screen ko.",
    "I know what to do on each page.": "Alam ko kung ano ang gagawin sa bawat page.",
    "I like how MyGuro looks.": "Gusto ko ang itsura ng MyGuro.",
    "Overall, how would you rate MyGuro?": "Sa kabuuan, ano ang rating mo sa MyGuro?",
    # --- Settings page categories ---
    "Appearance": "Itsura",
    "Account": "Account",
    "School": "Paaralan",
    "Pop-ups and help": "Mga pop-up at tulong",
    # --- Display ---
    "How MyGuro looks to you. These choices are saved in this browser only, so on another phone or computer you choose again.":
        "Kung paano lumalabas ang MyGuro para sa iyo. Sa browser na ito lang naka-save ang mga pinili mo, kaya sa ibang phone o computer ay pipili ka ulit.",
    "Reading": "Reading",
    "Effects": "Effects",
    "Glass blur and moving background": "Glass blur at gumagalaw na background",
    "Turn this on for the glass blur and the moving background. It can make pages slow or choppy, especially on a phone. It starts off for everyone.":
        "I-on ito para sa glass blur at gumagalaw na background. Puwede itong magpabagal o magpaputol-putol ng mga page, lalo na sa phone. Naka-off ito sa simula para sa lahat.",
    "Menu": "Menu",
    "Style": "Style",
    "Beta": "Beta",
    "Soft raised look (neumorphic)": "Malambot na nakaangat na itsura (neumorphic)",
    "Turn this on for soft, raised buttons and panels with no blur. It is new, so some pages may look unfinished or hard to read. It starts off for everyone.": "I-on ito para sa malambot at nakaangat na mga button at panel na walang blur. Bago pa ito, kaya may mga page na mukhang hindi pa tapos o mahirap basahin. Nakaoff ito sa lahat sa simula.",
    "Menu bar at the bottom on phones": "Menu bar sa ibaba sa mga phone",
    "On: the menu is a bar at the bottom of the screen, within reach of your thumb. Off: the menu tabs show at the top, like on a computer. Wider screens always show them at the top.":
        "On: nasa ibaba ng screen ang menu bilang bar, abot ng hinlalaki mo. Off: nasa itaas ang mga menu tab, gaya sa computer. Ang mas malalapad na screen ay laging nasa itaas ang mga ito.",
    "Preview": "Preview",
    "Text size": "Laki ng text",
    "Small": "Maliit",
    "Normal": "Normal",
    "Large": "Malaki",
    "Extra large": "Napakalaki",
    "Text alignment": "Pagkakahanay ng text",
    "Left": "Kaliwa",
    "Justified": "Justified",
    "Line spacing": "Pagitan ng linya",
    "Relaxed": "Maluwag",
    "Go to MyGuro": "Pumunta sa MyGuro",
    "Cookie notice": "Abiso tungkol sa cookies",
    "MyGuro uses cookies to improve your experience.":
        "Gumagamit ang MyGuro ng cookies para mapabuti ang karanasan mo.",
    "OK, got it": "OK, sige",
    "Philippine Standard Time": "Philippine Standard Time",
    # --- Game mode (the student's game page) ---
    "Game": "Game",
    "One question at a time, with a timer. When the time runs out, the question counts as not answered.":
        "Isa-isang tanong, may timer. Kapag naubos ang oras, bilang hindi nasagot ang tanong.",
    "A right answer gets more game points the faster you answer. Right answers in a row add a streak bonus.":
        "Mas maraming game points ang tamang sagot kapag mas mabilis kang sumagot. May streak bonus ang sunod-sunod na tamang sagot.",
    "Your score for the class counts only your right answers, not your speed.":
        "Ang score mo sa klase ay bilang ng tamang sagot mo lang, hindi ang bilis mo.",
    "This game is closed. You can't play it anymore.": "Sarado na ang game na ito. Hindi mo na ito malalaro.",
    "Time left": "Natitirang oras",
    "{seconds} s": "{seconds} s",
    "The right answer": "Ang tamang sagot",
    "Next question": "Susunod na tanong",
    "Game over": "Tapos na ang game",
    "Refresh": "I-refresh",
    "Top players": "Mga nangunguna",
    "Play again": "Maglaro ulit",
    "Review your answers": "Balikan ang mga sagot mo",
    "Could not send your answer.": "Hindi maipadala ang sagot mo.",
    "Answer": "Sagot",
    "Choose...": "Pumili...",
    "Question {number} of {total}": "Tanong {number} sa {total}",
    "Wrong": "Mali",
    "Time's up": "Ubos na ang oras",
    "Right!": "Tama!",
    "Partly right": "May tama",
    "{count} right in a row": "{count} sunod-sunod na tama",
    "See my score": "Tingnan ang score ko",
    "{name} (you)": "{name} (ikaw)",
    "{right} of {total} right": "{right} sa {total} ang tama",
    "Place {rank} of {players}": "Pang-{rank} sa {players}",
    "Your teacher scored this from your paper.": "Ang teacher mo ang nag-score nito mula sa papel mo.",
    "Submitted late.": "Late na-submit.",
    "Nobody has played yet.": "Wala pang naglaro.",
    "{count} questions · {seconds} s each": "{count} na tanong · {seconds} s bawat isa",
    "Could not load the game.": "Hindi ma-load ang game.",
    "Could not start the game.": "Hindi masimulan ang game.",
    "Could not load the next question.": "Hindi ma-load ang susunod na tanong.",
}

_PAGES = dict(TAGLISH)  # the student and shared sentences, before the other files are added

# The server's messages (error answers) are in their own file because there are so many.
from myguro.i18n.tl_messages import MESSAGES  # noqa: E402
from myguro.i18n.tl_teacher import TEACHER  # noqa: E402
from myguro.i18n.tl_admin import ADMIN  # noqa: E402

TAGLISH.update(MESSAGES)
TAGLISH.update(TEACHER)
TAGLISH.update(ADMIN)

# What a page's JavaScript needs: everything except the messages only the server says (they are not sent to the
# browser). A sentence both the server and a page use is in the other files too, so it is kept.
# Sentences from tl_messages.py that a page's JavaScript says as well (tests/test_i18n_coverage.py fails when a
# script uses a server-only sentence that is not listed here).
ALSO_IN_BROWSER = {
    "Choose a grade, section or gender to change.", "Choose a gender.", "Individual students", "Last name is required.", "Periods a week",
    "Subject", "Teacher", "Subject is required.", "Title is required.", "The chatbot is not available right now.", "The AI check is not available right now.",
    "Username must be 3 to 30 letters, numbers, dots, dashes or underscores, with no spaces.",
}
CLIENT_TEXT = {english: taglish for english, taglish in TAGLISH.items()
               if english not in MESSAGES or english in ALSO_IN_BROWSER or english in TEACHER or english in ADMIN
               or english in _PAGES}
