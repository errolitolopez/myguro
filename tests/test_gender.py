"""Admin: gender on accounts — required when an account is made or edited, set in bulk, filtered, and the
dashboard's note about older accounts that have none."""

from conftest import error
from myguro.database import get_db


def new_account(admin, role="teacher", username="tnew", **extra):
    return admin.post("/api/users", json={"role": role, "last_name": "Bago", "first_name": "Tao",
                                          "username": username, **extra})


def clear_gender(app, *usernames):
    """Make these accounts look like ones made before gender was asked for."""
    with app.app_context():
        marks = ",".join("?" * len(usernames))
        get_db().execute(f"UPDATE users SET gender = '' WHERE username IN ({marks})", usernames)
        get_db().commit()


def account(admin, username, role="student"):
    found = admin.get("/api/users", query_string={"role": role, "q": username}).get_json()["users"]
    return next(user for user in found if user["username"] == username)


def test_gender_is_required_when_creating(admin):
    assert error(new_account(admin)) == "Choose a gender."
    assert error(new_account(admin, gender="other")) == "Choose a gender."
    made = new_account(admin, gender="Male")
    assert made.status_code == 201 and made.get_json()["user"]["gender"] == "male"


def test_an_older_account_must_get_a_gender_on_its_next_edit(admin, app):
    clear_gender(app, "ecruz")
    teacher = account(admin, "ecruz", "teacher")
    assert teacher["gender"] == ""
    # Saving the details without a gender is refused, and nothing changes
    assert error(admin.put(f"/api/users/{teacher['id']}", json={"first_name": "Elena Mae"})) == "Choose a gender."
    assert account(admin, "ecruz", "teacher")["first_name"] == "Elena"
    # Resetting the password or deactivating does not ask for it
    assert admin.put(f"/api/users/{teacher['id']}", json={"reset_password": True}).status_code == 200
    assert admin.put(f"/api/users/{teacher['id']}", json={"active": False}).status_code == 200
    saved = admin.put(f"/api/users/{teacher['id']}", json={"first_name": "Elena Mae", "gender": "female"})
    assert saved.status_code == 200 and saved.get_json()["user"]["gender"] == "female"
    # Once set, an edit that leaves it out keeps it
    assert admin.put(f"/api/users/{teacher['id']}", json={"first_name": "Elena"}).get_json()["user"]["gender"] == "female"
    log = admin.get("/api/log", query_string={"q": "gender"}).get_json()["entries"]
    assert log[0]["summary"] == "Changed the gender of Cruz, Elena Mae M. to Female."


def test_filter_and_batch_edit(admin, app):
    clear_gender(app, "jdelacruz01", "mflores02")
    missing = admin.get("/api/users", query_string={"role": "student", "gender": "none"}).get_json()
    assert sorted(user["username"] for user in missing["users"]) == ["jdelacruz01", "mflores02"]
    # Every student matching the "not set" filter at once
    response = admin.put("/api/users/batch", json={"match": {"q": "", "gender": "none"}, "gender": "female"})
    assert response.get_json() == {"updated": 2}
    assert admin.get("/api/users", query_string={"role": "student", "gender": "none"}).get_json()["total"] == 0
    assert error(admin.put("/api/users/batch", json={"user_ids": [missing["users"][0]["id"]], "gender": ""})) == \
        "Choose a gender."
    log = admin.get("/api/log", query_string={"q": "Changed the gender of"}).get_json()["entries"]
    assert log[0]["summary"] == "Changed the gender of 2 students."


def test_dashboard_lists_the_roles_with_accounts_without_gender(admin, app):
    assert 'id="gender-nudge"' not in admin.get("/dashboard").get_data(as_text=True)
    clear_gender(app, "jdelacruz01", "ecruz")
    page = admin.get("/dashboard").get_data(as_text=True)
    assert 'href="/users?role=student&amp;gender=none">Students (1)' in page
    assert 'href="/users?role=teacher">Teachers (1)' in page
