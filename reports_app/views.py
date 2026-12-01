"""Views for the Task Hub reports layer. Every report query is role-scoped via scoping.py."""
import csv
import logging
from datetime import date, timedelta

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from .decorators import report_login_required
from .filters import parse_task_filters, filtered_tasks
from .models import PRIORITY_CHOICES, STATUS_CHOICES, ProjectMember
from .scoping import visible_projects, visible_tasks, visible_users
from .sso import SSOError, authenticate_token

logger = logging.getLogger("reports_app")

TASKS_PER_PAGE = 20


def _overdue_q(today, prefix=""):
    """Overdue = not completed and due date before today. prefix is used for related lookups."""
    return Q(**{prefix + "due_date__lt": today}) & ~Q(**{prefix + "status": "completed"})


def _percent(part, whole):
    return round(part * 100 / whole) if whole else 0


def _sort_params(request, allowed, default_sort, default_dir="asc"):
    sort = request.GET.get("sort", default_sort)
    direction = request.GET.get("dir", default_dir)
    if sort not in allowed:
        sort = default_sort
    if direction not in ("asc", "desc"):
        direction = default_dir
    return sort, direction


def _python_sort(rows, key_func, direction):
    """Sort a list of dicts. Rows whose key is None always go last."""
    present = [r for r in rows if key_func(r) is not None]
    missing = [r for r in rows if key_func(r) is None]
    present.sort(key=key_func, reverse=(direction == "desc"))
    return present + missing


# --------------------------------------------------------------------------- SSO

@require_GET
@never_cache
def sso_login(request):
    """Entry point from PHP reports_link.php. Validates the token and starts a Django session."""
    token = request.GET.get("token", "")
    try:
        user = authenticate_token(token, settings.SHARED_SECRET, max_lifetime=settings.SSO_MAX_TOKEN_LIFETIME)
    except SSOError as error:
        logger.warning("SSO rejected: %s (from %s)", error.code, request.META.get("REMOTE_ADDR"))
        # A failed sign-in also ends any earlier reports session in this browser.
        request.session.flush()
        return render(
            request,
            "reports_app/error.html",
            {
                "code": 400,
                "title": "Sign-in link not accepted",
                "message": error.message,
                "show_login": True,
            },
            status=400,
        )

    # Fresh session (prevents session fixation), then remember who signed in.
    request.session.flush()
    request.session["uid"] = user.id
    request.session["role"] = user.role
    request.session["name"] = user.full_name
    logger.info("SSO accepted for uid=%s role=%s", user.id, user.role)
    return redirect("reports_app:summary")


@require_POST
def logout_view(request):
    """POST only, protected by CSRF."""
    request.session.flush()
    return redirect(settings.PHP_BASE_URL + "/dashboard.php")


# --------------------------------------------------------------------------- Summary

@require_GET
@report_login_required
def summary(request):
    user = request.report_user
    today = date.today()
    tasks = visible_tasks(user)

    stats = tasks.aggregate(
        total=Count("id"),
        pending=Count("id", filter=Q(status="pending")),
        in_progress=Count("id", filter=Q(status="in_progress")),
        completed=Count("id", filter=Q(status="completed")),
        overdue=Count("id", filter=_overdue_q(today)),
        low=Count("id", filter=Q(priority="low")),
        medium=Count("id", filter=Q(priority="medium")),
        high=Count("id", filter=Q(priority="high")),
    )

    open_tasks = tasks.exclude(status="completed").select_related("project", "assigned_to")
    upcoming = open_tasks.filter(due_date__gte=today, due_date__lte=today + timedelta(days=7)).order_by("due_date", "id")[:5]
    overdue_list = open_tasks.filter(due_date__lt=today).order_by("due_date", "id")[:5]

    context = {
        "active": "summary",
        "today": today,
        "project_count": visible_projects(user).count(),
        "stats": stats,
        "completion_rate": _percent(stats["completed"], stats["total"]),
        "upcoming": upcoming,
        "overdue_list": overdue_list,
        "status_chart": {
            "labels": [label for _, label in STATUS_CHOICES],
            "values": [stats["pending"], stats["in_progress"], stats["completed"]],
        },
        "priority_chart": {
            "labels": [label for _, label in PRIORITY_CHOICES],
            "values": [stats["low"], stats["medium"], stats["high"]],
        },
    }
    return render(request, "reports_app/summary.html", context)


# --------------------------------------------------------------------------- Projects

PROJECT_SORTS = {
    "title": lambda r: r["project"].title.lower(),
    "owner": lambda r: r["project"].owner.full_name.lower(),
    "deadline": lambda r: r["project"].deadline,
    "members": lambda r: r["members"],
    "total": lambda r: r["total"],
    "completed": lambda r: r["completed"],
    "overdue": lambda r: r["overdue"],
    "progress": lambda r: r["percent"],
}


@require_GET
@report_login_required
def projects_report(request):
    user = request.report_user
    today = date.today()
    sort, direction = _sort_params(request, PROJECT_SORTS, "title")
    q = request.GET.get("q", "").strip()[:100]

    qs = visible_projects(user).select_related("owner")
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(owner__full_name__icontains=q))
    qs = qs.annotate(
        total=Count("tasks", distinct=True),
        completed=Count("tasks", filter=Q(tasks__status="completed"), distinct=True),
        overdue=Count("tasks", filter=_overdue_q(today, "tasks__"), distinct=True),
        members=Count("memberships__user", distinct=True),
    )

    rows = [
        {
            "project": p,
            "total": p.total,
            "completed": p.completed,
            "overdue": p.overdue,
            "members": p.members,
            "percent": _percent(p.completed, p.total),
            "deadline_passed": p.deadline is not None and p.deadline < today and p.completed < p.total,
        }
        for p in qs
    ]
    rows = _python_sort(rows, PROJECT_SORTS[sort], direction)

    context = {"active": "projects", "rows": rows, "sort": sort, "dir": direction, "q": q}
    return render(request, "reports_app/projects.html", context)


# --------------------------------------------------------------------------- Tasks

@require_GET
@report_login_required
def tasks_report(request):
    user = request.report_user
    today = date.today()
    filters = parse_task_filters(request.GET)
    qs = filtered_tasks(user, filters, today)

    paginator = Paginator(qs, TASKS_PER_PAGE)
    page = paginator.get_page(request.GET.get("page"))
    for task in page.object_list:
        task.overdue = task.is_overdue(today)

    active_filter_count = sum(
        1
        for key in ("project", "status", "priority", "assignee", "q")
        if filters[key]
    ) + (1 if filters["overdue"] else 0)

    context = {
        "active": "tasks",
        "page": page,
        "total_count": paginator.count,
        "filters": filters,
        "sort": filters["sort"],
        "dir": filters["dir"],
        "active_filter_count": active_filter_count,
        "project_options": visible_projects(user).order_by("title"),
        "assignee_options": visible_users(user).order_by("full_name"),
        "status_options": STATUS_CHOICES,
        "priority_options": PRIORITY_CHOICES,
        "export_query": request.GET.urlencode(),
    }
    return render(request, "reports_app/tasks.html", context)


def _csv_safe(value):
    """
    Text for a CSV cell. The csv module handles commas, quotes and new lines.
    Cells that start with = + - @ (or tab/CR) get a leading apostrophe so Excel
    does not run them as formulas (CSV injection).
    """
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        text = "'" + text
    return text


@require_GET
@report_login_required
def tasks_export_csv(request):
    """Same filters and sort as the Tasks page, all rows (no pagination)."""
    user = request.report_user
    today = date.today()
    filters = parse_task_filters(request.GET)
    qs = filtered_tasks(user, filters, today)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    filename = "tasks_report_{}.csv".format(today.strftime("%Y%m%d"))
    response["Content-Disposition"] = 'attachment; filename="{}"'.format(filename)
    response.write("﻿")  # BOM so Excel opens UTF-8 (e.g. Arabic names) correctly

    writer = csv.writer(response, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    writer.writerow(
        ["Task ID", "Project", "Title", "Description", "Assigned to", "Status", "Priority", "Due date", "Overdue", "Created at"]
    )
    for task in qs:
        writer.writerow(
            [
                task.id,
                _csv_safe(task.project.title),
                _csv_safe(task.title),
                _csv_safe(task.description),
                _csv_safe(task.assigned_to.full_name if task.assigned_to else "Unassigned"),
                task.status_label,
                task.priority_label,
                task.due_date.isoformat() if task.due_date else "",
                "Yes" if task.is_overdue(today) else "No",
                task.created_at.strftime("%Y-%m-%d %H:%M") if task.created_at else "",
            ]
        )
    return response


# --------------------------------------------------------------------------- Members

MEMBER_SORTS = {
    "name": lambda r: r["user"].full_name.lower(),
    "role": lambda r: r["user"].role,
    "projects": lambda r: r["projects"],
    "total": lambda r: r["total"],
    "completed": lambda r: r["completed"],
    "open": lambda r: r["open"],
    "overdue": lambda r: r["overdue"],
    "rate": lambda r: r["rate"],
}


@require_GET
@report_login_required
def members_report(request):
    user = request.report_user
    today = date.today()
    sort, direction = _sort_params(request, MEMBER_SORTS, "name")

    tasks = visible_tasks(user)
    per_user = {
        row["assigned_to"]: row
        for row in tasks.filter(assigned_to__isnull=False)
        .values("assigned_to")
        .annotate(
            total=Count("id"),
            completed=Count("id", filter=Q(status="completed")),
            overdue=Count("id", filter=_overdue_q(today)),
        )
    }
    project_counts = {
        row["user_id"]: row["n"]
        for row in ProjectMember.objects.filter(project_id__in=visible_projects(user).values("id"))
        .values("user_id")
        .annotate(n=Count("project_id"))
    }

    rows = []
    for person in visible_users(user):
        stats = per_user.get(person.id, {"total": 0, "completed": 0, "overdue": 0})
        total = stats["total"]
        rows.append(
            {
                "user": person,
                "is_me": person.id == user.id,
                "projects": project_counts.get(person.id, 0),
                "total": total,
                "completed": stats["completed"],
                "open": total - stats["completed"],
                "overdue": stats["overdue"],
                "rate": _percent(stats["completed"], total) if total else None,
            }
        )
    rows = _python_sort(rows, MEMBER_SORTS[sort], direction)

    context = {
        "active": "members",
        "rows": rows,
        "sort": sort,
        "dir": direction,
        "unassigned": tasks.filter(assigned_to__isnull=True).count(),
    }
    return render(request, "reports_app/members.html", context)


# --------------------------------------------------------------------------- Error pages

def _error(request, code, title, message, show_login=False):
    return render(
        request,
        "reports_app/error.html",
        {"code": code, "title": title, "message": message, "show_login": show_login},
        status=code,
    )


def error_400(request, exception=None):
    return _error(request, 400, "Bad request", "The request could not be understood.")


def error_403(request, exception=None):
    message = str(exception) if exception and str(exception) else "You do not have permission to view this page."
    return _error(request, 403, "Access denied", message)


def error_404(request, exception=None):
    return _error(request, 404, "Page not found", "This report page does not exist.")


def error_500(request):
    return _error(request, 500, "Something went wrong", "Please try again. If it keeps happening, check the database connection.")
