from django.urls import path

from . import views

app_name = "reports_app"

urlpatterns = [
    path("sso/", views.sso_login, name="sso"),
    path("reports/", views.summary, name="summary"),
    path("reports/projects/", views.projects_report, name="projects"),
    path("reports/tasks/", views.tasks_report, name="tasks"),
    path("reports/tasks/export.csv", views.tasks_export_csv, name="tasks_export"),
    path("reports/members/", views.members_report, name="members"),
    path("reports/logout/", views.logout_view, name="logout"),
]
