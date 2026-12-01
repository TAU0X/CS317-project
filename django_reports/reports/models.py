from django.db import models


class User(models.Model):
    id = models.AutoField(primary_key=True)
    full_name = models.CharField(max_length=100)
    email = models.CharField(max_length=150)
    role = models.CharField(max_length=10)

    class Meta:
        managed = False
        db_table = "users"


class Project(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=150)
    description = models.TextField(null=True)
    owner = models.ForeignKey(User, models.DO_NOTHING, db_column="owner_id")
    deadline = models.DateField(null=True)

    class Meta:
        managed = False
        db_table = "projects"


class ProjectMember(models.Model):
    pk = models.CompositePrimaryKey("project", "user")
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column="project_id")
    user = models.ForeignKey(User, models.DO_NOTHING, db_column="user_id")

    class Meta:
        managed = False
        db_table = "project_members"


class Task(models.Model):
    id = models.AutoField(primary_key=True)
    project = models.ForeignKey(Project, models.DO_NOTHING, db_column="project_id")
    title = models.CharField(max_length=150)
    assigned_to = models.ForeignKey(User, models.DO_NOTHING, db_column="assigned_to", null=True)
    status = models.CharField(max_length=20)
    priority = models.CharField(max_length=10)
    due_date = models.DateField(null=True)

    class Meta:
        managed = False
        db_table = "tasks"
