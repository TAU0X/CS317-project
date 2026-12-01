from .models import Project, ProjectMember, Task


def projects_for_user(user):
    if user.role == "admin":
        return Project.objects.all()
    ids = ProjectMember.objects.filter(user_id=user.id).values("project_id")
    return Project.objects.filter(id__in=ids)


def tasks_for_user(user):
    return Task.objects.filter(project__in=projects_for_user(user))
