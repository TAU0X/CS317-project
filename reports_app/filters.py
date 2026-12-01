"""
Filtering and sorting for the Tasks report. Shared by the HTML page and the CSV export,
so the export always contains exactly what the page shows.
"""
from datetime import date

from django.core.exceptions import PermissionDenied
from django.db.models import Case, F, IntegerField, Q, Value, When

from .models import PRIORITY_LABELS, STATUS_LABELS
from .scoping import visible_projects, visible_tasks

MAX_SEARCH_LENGTH = 100

_priority_rank = Case(
    When(priority="low", then=Value(1)),
    When(priority="medium", then=Value(2)),
    When(priority="high", then=Value(3)),
    default=Value(0),
    output_field=IntegerField(),
)
_status_rank = Case(
    When(status="pending", then=Value(1)),
    When(status="in_progress", then=Value(2)),
    When(status="completed", then=Value(3)),
    default=Value(0),
    output_field=IntegerField(),
)

# Whitelist: URL value -> ORM field. Anything else falls back to the default sort.
TASK_SORT_FIELDS = {
    "id": "id",
    "title": "title",
    "project": "project__title",
    "assignee": "assigned_to__full_name",
    "status": "status_rank",
    "priority": "priority_rank",
    "due": "due_date",
}
DEFAULT_TASK_SORT = "due"


def _clean_int(value):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def parse_task_filters(params):
    """Turn request.GET into a clean dict. Invalid values are ignored (treated as "All")."""
    status = params.get("status", "")
    priority = params.get("priority", "")
    assignee_raw = params.get("assignee", "")
    if assignee_raw == "none":
        assignee = "none"
    else:
        assignee = _clean_int(assignee_raw)
    sort = params.get("sort", DEFAULT_TASK_SORT)
    direction = params.get("dir", "asc")
    return {
        "project": _clean_int(params.get("project")),
        "status": status if status in STATUS_LABELS else "",
        "priority": priority if priority in PRIORITY_LABELS else "",
        "assignee": assignee,
        "overdue": params.get("overdue") == "1",
        "q": params.get("q", "").strip()[:MAX_SEARCH_LENGTH],
        "sort": sort if sort in TASK_SORT_FIELDS else DEFAULT_TASK_SORT,
        "dir": "desc" if direction == "desc" else "asc",
    }


def filtered_tasks(user, filters, today=None):
    """Role-scoped, filtered and sorted task queryset."""
    today = today or date.today()
    qs = visible_tasks(user).select_related("project", "assigned_to")

    if filters["project"]:
        # A member asking for a project outside their scope gets a 403, not an empty table.
        if not visible_projects(user).filter(id=filters["project"]).exists():
            raise PermissionDenied("You do not have access to that project.")
        qs = qs.filter(project_id=filters["project"])
    if filters["status"]:
        qs = qs.filter(status=filters["status"])
    if filters["priority"]:
        qs = qs.filter(priority=filters["priority"])
    if filters["assignee"] == "none":
        qs = qs.filter(assigned_to__isnull=True)
    elif filters["assignee"]:
        qs = qs.filter(assigned_to_id=filters["assignee"])
    if filters["overdue"]:
        qs = qs.filter(due_date__lt=today).exclude(status="completed")
    if filters["q"]:
        term = filters["q"]
        qs = qs.filter(
            Q(title__icontains=term)
            | Q(description__icontains=term)
            | Q(project__title__icontains=term)
            | Q(assigned_to__full_name__icontains=term)
        )

    qs = qs.annotate(priority_rank=_priority_rank, status_rank=_status_rank)
    field = TASK_SORT_FIELDS[filters["sort"]]
    if filters["sort"] in ("due", "assignee"):
        # Empty due dates / unassigned tasks always go to the bottom.
        expr = F(field).desc(nulls_last=True) if filters["dir"] == "desc" else F(field).asc(nulls_last=True)
        qs = qs.order_by(expr, "id")
    else:
        prefix = "-" if filters["dir"] == "desc" else ""
        qs = qs.order_by(prefix + field, "id")
    return qs
