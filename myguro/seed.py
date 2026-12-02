"""Sample accounts for trying out the app: teachers, and students in Grades 9 to 12
(two sections each).

Run with: flask --app app seed

All sample accounts have the password "1234" (easy for testing; shorter than the app allows
for real passwords). They don't have to change it, so they can log in right away. Safe to run again: accounts whose
username already exists are skipped.
"""

import click
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from myguro.database import get_db
from myguro.repositories import UserRepository

TEACHER_PASSWORD = "1234"
STUDENT_PASSWORD = "1234"
STUDENTS_PER_SECTION = 6

# (last name, first name, middle initial, username, gender)
TEACHERS = [
    ("Cruz", "Elena", "M", "ecruz", "female"),
    ("Diaz", "Roberto", "S", "rdiaz", "male"),
    ("Manalo", "Liza", "", "lmanalo", "female"),
    ("Aguilar", "Ramon", "T", "raguilar", "male"),
    ("Pascual", "Grace", "A", "gpascual", "female"),
    ("Valdez", "Arnel", "", "avaldez", "male"),
]
MIDDLE_INITIALS = "ABCDEGLMPRST"

SECTIONS = {
    "Grade 9": ["Rizal", "Bonifacio"],
    "Grade 10": ["Mabini", "Luna"],
    "Grade 11": ["STEM", "HUMSS"],
    "Grade 12": ["STEM", "ABM"],
}

# Boys' and girls' names take turns, so a name's place in the list gives the gender (even = male).
FIRST_NAMES = [
    "Juan", "Maria", "Jose", "Ana", "Mark", "Angel", "John Paul", "Kristine", "Carlo", "Princess",
    "Miguel", "Andrea", "Paolo", "Bea", "Rafael", "Nicole", "Gabriel", "Camille", "Joshua", "Patricia",
    "Daniel", "Jasmine", "Christian", "Erica",
]
LAST_NAMES = [
    "Dela Cruz", "Santos", "Reyes", "Garcia", "Mendoza", "Torres", "Ramos", "Flores", "Gonzales",
    "Bautista", "Villanueva", "Aquino", "Castillo", "Navarro", "Domingo", "Mercado",
]


def sample_students():
    """(first name, last name, middle initial, grade, section, gender) for every sample student.
    The same list every run."""
    students = []
    number = 0
    for grade, sections in SECTIONS.items():
        for section in sections:
            for _ in range(STUDENTS_PER_SECTION):
                first = FIRST_NAMES[number % len(FIRST_NAMES)]
                gender = "male" if number % len(FIRST_NAMES) % 2 == 0 else "female"
                last = LAST_NAMES[(number * 7) % len(LAST_NAMES)]
                middle = "" if number % 5 == 4 else MIDDLE_INITIALS[number % len(MIDDLE_INITIALS)]
                students.append((first, last, middle, grade, section, gender))
                number += 1
    return students


def username_for(first, last, number):
    """"Juan", "Dela Cruz", 0 -> "jdelacruz01" (the number keeps sample usernames unique)."""
    return f"{first[0]}{last.replace(' ', '')}{number + 1:02d}".lower()


def add_account(db, names, username, password_hash, role, grade="", section="", gender=""):
    """Add one account unless the username is taken. names = (last, first, middle initial).
    Returns True when it was added."""
    users = UserRepository(db)
    if users.username_taken(username):
        return False
    users.create(names, username, password_hash, role, grade, section, must_change_password=False, gender=gender)
    return True


@click.command("seed")
@with_appcontext
def seed_command():
    """Add sample teachers and students (Grades 9 to 12, two sections each)."""
    db = get_db()

    teacher_hash = generate_password_hash(TEACHER_PASSWORD)
    teachers = sum(add_account(db, (last, first, middle), username, teacher_hash, "teacher", gender=gender)
                   for last, first, middle, username, gender in TEACHERS)

    student_hash = generate_password_hash(STUDENT_PASSWORD)
    students = sum(
        add_account(db, (last, first, middle), username_for(first, last, number), student_hash, "student",
                    grade, section, gender)
        for number, (first, last, middle, grade, section, gender) in enumerate(sample_students())
    )

    db.commit()
    click.echo(f"Added {teachers} sample teachers (password: {TEACHER_PASSWORD}) "
               f"and {students} sample students (password: {STUDENT_PASSWORD}).")
