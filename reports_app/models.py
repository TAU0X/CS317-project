"""
Read-only, unmanaged models that mirror the PHP team's database.sql exactly.

- managed = False: Django never creates, alters or drops these tables.
- There is no migrations folder, so `makemigrations` / `migrate` have nothing to do.
- save() and delete() are blocked: the reports layer only reads data. The PHP app owns all writes.
"""
from django.db import models

ROLE_ADMIN = "admin"
ROLE_MEMBER = "member"

STATUS_CHOICES = [
    ("pending", "Pending"),
    ("in_progress", "In progress"),
    ("completed", "Completed"),
]
PRIORITY_CHOICES = [
    ("low", "Low"),
    ("medium", "Medium"),
    ("high", "High"),
]
STATUS_LABELS = dict(STATUS_CHOICES)
PRIORITY_LABELS = dict(PRIORITY_CHOICES)


class ReadOnlyModel(models.Model):
    """Base class that refuses writes, so a bug here can never change the team's data."""

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        raise PermissionError("The reports layer is read-only. Use the PHP app to change data.")

    def delete(self, *args, **kwargs):
        raise PermissionError("The reports layer is read-only. Use the PHP app to change data.")


class User(ReadOnlyModel):
    """Table `users`. password_hash is intentionally not mapped: reports never need it."""

    id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=100)
    email = models.CharField(max_length=150, unique=True)
    role = models.CharField(max_length=10, default=ROLE_MEMBER)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "users"

    def __str__(self):
        return self.full_name

    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN


class Project(ReadOnlyModel):
    """Table `projects`."""

    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    owner = models.ForeignKey(
        User, on_delete=models.DO_NOTHING, db_column="owner_id", related_name="owned_projects"
    )
    deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "projects"

    def __str__(self):
        return self.title


class ProjectMember(ReadOnlyModel):
    """
    Table `project_members` (composite primary key: project_id + user_id).

    Django 4.2 has no composite primary keys, so `project` is declared as the primary key
    only to satisfy the ORM. This model is used for filtering and joins only. Never rely on
    .pk or object identity for it.
    """

    project = models.ForeignKey(
        Project,
        on_delete=models.DO_NOTHING,
        db_column="project_id",
        primary_key=True,
        related_name="memberships",
    )
    user = models.ForeignKey(
        User, on_delete=models.DO_NOTHING, db_column="user_id", related_name="memberships"
    )

    class Meta:
        managed = False
        db_table = "project_members"


class Task(ReadOnlyModel):
    """Table `tasks`."""

    id = models.AutoField(primary_key=True)
    project = models.ForeignKey(
        Project, on_delete=models.DO_NOTHING, db_column="project_id", related_name="tasks"
    )
    title = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.DO_NOTHING,
        db_column="assigned_to",
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    status = models.CharField(max_length=20, default="pending")
    priority = models.CharField(max_length=10, default="medium")
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        managed = False
        db_table = "tasks"

    def __str__(self):
        return self.title

    @property
    def status_label(self):
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def priority_label(self):
        return PRIORITY_LABELS.get(self.priority, self.priority)

    def is_overdue(self, today):
        """Same rule everywhere: not completed and due date is before today."""
        return self.status != "completed" and self.due_date is not None and self.due_date < today
