"""
Role scoping. EVERY report query starts from one of these functions.

Rule (copied from the PHP app, includes/project_access.php and projects.php):
- admin  -> sees every project, task and user
- member -> sees only projects where project_members.user_id = their uid,
            the tasks inside those projects, and the people in those projects.
Any role value other than "admin" is treated as a member (safest default).
"""
from .models import ROLE_ADMIN, Project, ProjectMember, Task, User


def _member_project_ids(user):
    return ProjectMember.objects.filter(user_id=user.id).values("project_id")


def visible_projects(user):
    if user.role == ROLE_ADMIN:
        return Project.objects.all()
    return Project.objects.filter(id__in=_member_project_ids(user))


def visible_tasks(user):
    if user.role == ROLE_ADMIN:
        return Task.objects.all()
    return Task.objects.filter(project_id__in=_member_project_ids(user))


def visible_users(user):
    if user.role == ROLE_ADMIN:
        return User.objects.all()
    co_member_ids = ProjectMember.objects.filter(project_id__in=_member_project_ids(user)).values("user_id")
    return User.objects.filter(id__in=co_member_ids)
