"""Tests for report pages: access control, role scoping, filters, sorting and CSV export."""
import csv
import io

import pytest
from django.db import connection
from django.test import Client

from reports_app.models import Task

REPORT_URLS = ["/reports/", "/reports/projects/", "/reports/tasks/", "/reports/members/", "/reports/tasks/export.csv"]


def task_ids(response):
    return [t.id for t in response.context["page"].object_list]


def read_csv(response):
    text = response.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text)))


# --------------------------------------------------------------------------- access

@pytest.mark.parametrize("url", REPORT_URLS)
def test_reports_need_sign_in(client, seed, url):
    response = client.get(url)
    assert response.status_code == 403
    assert "Please sign in first" in response.content.decode()


@pytest.mark.parametrize("url", REPORT_URLS)
@pytest.mark.parametrize("uid", [1, 2, 4])
def test_every_page_works_for_admin_member_and_empty_member(login, seed, url, uid):
    assert login(uid).get(url).status_code == 200


def test_role_change_in_database_ends_session(login, seed):
    client = login(2)
    with connection.cursor() as cursor:
        cursor.execute("UPDATE users SET role = 'admin' WHERE id = 2")
    response = client.get("/reports/")
    assert response.status_code == 403
    assert "role has changed" in response.content.decode()


def test_deleted_user_loses_access(login, seed):
    client = login(4)
    with connection.cursor() as cursor:
        cursor.execute("DELETE FROM users WHERE id = 4")
    assert client.get("/reports/").status_code == 403


def test_models_are_read_only(seed):
    task = Task.objects.get(id=1)
    with pytest.raises(PermissionError):
        task.save()
    with pytest.raises(PermissionError):
        task.delete()


def test_logout_requires_post_and_csrf(seed):
    from .conftest import make_php_token

    client = Client(enforce_csrf_checks=True)
    client.get("/sso/", {"token": make_php_token(2)})
    assert client.get("/reports/logout/").status_code == 405
    assert client.post("/reports/logout/").status_code == 403  # no CSRF token
    client.get("/reports/")  # sets the CSRF cookie
    token = client.cookies["taskhub_reports_csrftoken"].value
    response = client.post("/reports/logout/", {"csrfmiddlewaretoken": token})
    assert response.status_code == 302
    assert client.get("/reports/").status_code == 403


# --------------------------------------------------------------------------- summary

def test_summary_admin_sees_everything(login, seed):
    ctx = login(1).get("/reports/").context
    assert ctx["project_count"] == 3
    assert ctx["stats"]["total"] == 7
    assert ctx["stats"]["completed"] == 2
    assert ctx["stats"]["overdue"] == 2  # tasks 2 and 6
    assert ctx["status_chart"]["values"] == [4, 1, 2]
    assert ctx["priority_chart"]["values"] == [2, 2, 3]


def test_summary_member_is_scoped(login, seed):
    ctx = login(2).get("/reports/").context  # Sara: project 1 only
    assert ctx["project_count"] == 1
    assert ctx["stats"]["total"] == 4
    assert ctx["stats"]["completed"] == 1
    assert ctx["stats"]["overdue"] == 1


def test_summary_empty_state(login, seed):
    response = login(4).get("/reports/")
    assert response.context["stats"]["total"] == 0
    assert "No tasks yet" in response.content.decode()


# --------------------------------------------------------------------------- projects

def test_projects_percent_and_scope(login, seed):
    rows = login(3).get("/reports/projects/").context["rows"]  # Omar: projects 1 and 2
    by_title = {r["project"].title: r for r in rows}
    assert set(by_title) == {"Web Project", "Database Project"}
    assert (by_title["Web Project"]["completed"], by_title["Web Project"]["total"], by_title["Web Project"]["percent"]) == (1, 4, 25)
    assert by_title["Web Project"]["members"] == 2
    assert by_title["Database Project"]["percent"] == 50
    assert by_title["Database Project"]["deadline_passed"] is True


def test_projects_sorting(login, seed):
    client = login(1)
    rows = client.get("/reports/projects/", {"sort": "progress", "dir": "desc"}).context["rows"]
    assert [r["percent"] for r in rows] == sorted([r["percent"] for r in rows], reverse=True)
    rows = client.get("/reports/projects/", {"sort": "title", "dir": "asc"}).context["rows"]
    assert [r["project"].title for r in rows] == ["Admin Secret Project", "Database Project", "Web Project"]


def test_projects_bad_sort_falls_back(login, seed):
    response = login(1).get("/reports/projects/", {"sort": "password_hash", "dir": "sideways"})
    assert response.status_code == 200
    assert response.context["sort"] == "title"


# --------------------------------------------------------------------------- tasks

def test_member_never_sees_other_projects_tasks(login, seed):
    ids = task_ids(login(2).get("/reports/tasks/"))
    assert sorted(ids) == [1, 2, 3, 4]


def test_member_filtering_foreign_project_gets_403(login, seed):
    response = login(2).get("/reports/tasks/", {"project": 3})
    assert response.status_code == 403
    assert "do not have access" in response.content.decode()


@pytest.mark.parametrize(
    "params, expected",
    [
        ({"status": "completed"}, [1, 5]),
        ({"priority": "high"}, [1, 2, 6]),
        ({"assignee": "3"}, [2, 5, 6]),
        ({"assignee": "none"}, [4]),
        ({"overdue": "1"}, [2, 6]),
        ({"q": "erd"}, [5]),
        ({"q": "database project"}, [5, 6]),  # matches project title
        ({"project": "1", "status": "pending"}, [3, 4]),
        ({"status": "not-a-status"}, [1, 2, 3, 4, 5, 6, 7]),  # invalid value ignored
    ],
)
def test_task_filters(login, seed, params, expected):
    assert sorted(task_ids(login(1).get("/reports/tasks/", params))) == expected


def test_task_sort_by_priority_desc_then_id(login, seed):
    ids = task_ids(login(1).get("/reports/tasks/", {"sort": "priority", "dir": "desc"}))
    assert ids == [1, 2, 6, 3, 5, 4, 7]


def test_task_sort_due_puts_empty_dates_last(login, seed):
    ids = task_ids(login(1).get("/reports/tasks/", {"sort": "due", "dir": "asc"}))
    assert ids[-2:] == [4, 7]


def test_filters_persist_in_links(login, seed):
    body = login(1).get("/reports/tasks/", {"status": "pending", "q": "dashboard page"}).content.decode()
    assert "export.csv?status=pending&amp;q=dashboard+page" in body  # export keeps filters
    assert "sort=priority" in body and "status=pending" in body  # sort links keep filters


def test_search_text_is_escaped(login, seed):
    body = login(1).get("/reports/tasks/", {"q": "<script>alert(1)</script>"}).content.decode()
    assert "<script>alert(1)</script>" not in body


# --------------------------------------------------------------------------- csv

def test_csv_headers_and_type(login, seed):
    response = login(1).get("/reports/tasks/export.csv")
    assert response["Content-Type"].startswith("text/csv")
    assert "attachment" in response["Content-Disposition"]
    rows = read_csv(response)
    assert rows[0] == ["Task ID", "Project", "Title", "Description", "Assigned to", "Status", "Priority", "Due date", "Overdue", "Created at"]
    assert len(rows) == 1 + 7


def test_csv_respects_filters_and_scope(login, seed):
    rows = read_csv(login(2).get("/reports/tasks/export.csv", {"overdue": "1"}))
    assert [r[0] for r in rows[1:]] == ["2"]
    rows = read_csv(login(2).get("/reports/tasks/export.csv"))
    assert sorted(int(r[0]) for r in rows[1:]) == [1, 2, 3, 4]


def test_csv_escaping_and_formula_protection(login, seed):
    rows = read_csv(login(1).get("/reports/tasks/export.csv", {"project": "3"}))
    row = rows[1]
    assert row[2] == "'=HYPERLINK(\"http://evil\")"  # formula neutralised
    assert row[3] == 'Line one\nLine "two", with comma'  # quotes, comma and newline survive
    assert row[4] == "Admin User"


def test_csv_member_cannot_export_foreign_project(login, seed):
    assert login(2).get("/reports/tasks/export.csv", {"project": "3"}).status_code == 403


# --------------------------------------------------------------------------- members

def test_members_completion_rate(login, seed):
    rows = {r["user"].id: r for r in login(1).get("/reports/members/").context["rows"]}
    assert (rows[2]["total"], rows[2]["completed"], rows[2]["rate"]) == (2, 1, 50)
    assert (rows[3]["total"], rows[3]["completed"], rows[3]["rate"], rows[3]["overdue"]) == (3, 1, 33, 2)
    assert rows[4]["rate"] is None  # no tasks -> no fake 0%
    assert rows[2]["projects"] == 1 and rows[3]["projects"] == 2


def test_members_scoped_for_member(login, seed):
    response = login(2).get("/reports/members/")
    rows = {r["user"].id: r for r in response.context["rows"]}
    assert set(rows) == {2, 3}  # only people in Sara's project
    assert rows[3]["total"] == 1  # Omar's tasks outside project 1 are not counted
    assert response.context["unassigned"] == 1


def test_members_sort_by_rate(login, seed):
    rows = login(1).get("/reports/members/", {"sort": "rate", "dir": "desc"}).context["rows"]
    assert rows[-1]["rate"] is None  # members without tasks go last
