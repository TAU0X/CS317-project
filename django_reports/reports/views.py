from datetime import date

from django.conf import settings
from django.db.models import Count, Q
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_POST

from .access import projects_for_user, tasks_for_user
from .auth import login_required
from .models import User
from .sso import check_token


@require_GET
def sso(request):
    try:
        user_id = check_token(request.GET.get("token", ""))
    except Exception:
        return render(request, "reports/error.html", status=403)

    user = User.objects.filter(id=user_id).first()
    if user is None:
        return render(request, "reports/error.html", status=403)

    request.session.flush()
    request.session["user_id"] = user.id
    return redirect("/reports/")


@require_POST
def logout_view(request):
    request.session.flush()
    return redirect(settings.PHP_URL + "/dashboard.php")


@login_required
def summary(request):
    tasks = tasks_for_user(request.user_obj)
    context = {
        "projects": projects_for_user(request.user_obj).count(),
        "total": tasks.count(),
        "pending": tasks.filter(status="pending").count(),
        "in_progress": tasks.filter(status="in_progress").count(),
        "completed": tasks.filter(status="completed").count(),
        "overdue": tasks.exclude(status="completed").filter(due_date__lt=date.today()).count(),
        "low": tasks.filter(priority="low").count(),
        "medium": tasks.filter(priority="medium").count(),
        "high": tasks.filter(priority="high").count(),
    }
    return render(request, "reports/summary.html", context)


@login_required
def projects(request):
    rows = projects_for_user(request.user_obj).select_related("owner").annotate(
        total=Count("task"),
        done=Count("task", filter=Q(task__status="completed")),
    )
    for row in rows:
        row.percent = round(row.done * 100 / row.total) if row.total else 0
    return render(request, "reports/projects.html", {"rows": rows})


@login_required
def tasks(request):
    rows = tasks_for_user(request.user_obj).select_related("project", "assigned_to").order_by("due_date", "id")
    status = request.GET.get("status", "")
    if status in ["pending", "in_progress", "completed"]:
        rows = rows.filter(status=status)
    today = date.today()
    for row in rows:
        row.overdue = row.status != "completed" and row.due_date is not None and row.due_date < today
    return render(request, "reports/tasks.html", {"rows": rows, "status": status})


@login_required
def members(request):
    tasks = tasks_for_user(request.user_obj)
    project_ids = projects_for_user(request.user_obj).values("id")
    people = User.objects.filter(
        Q(id__in=tasks.values("assigned_to")) | Q(projectmember__project_id__in=project_ids)
    ).distinct().order_by("full_name")
    rows = []
    for person in people:
        total = tasks.filter(assigned_to=person).count()
        done = tasks.filter(assigned_to=person, status="completed").count()
        percent = round(done * 100 / total) if total else 0
        rows.append({"person": person, "total": total, "done": done, "percent": percent})
    return render(request, "reports/members.html", {"rows": rows})
