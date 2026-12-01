from django.urls import path

from . import views

urlpatterns = [
    path("sso/", views.sso),
    path("logout/", views.logout_view, name="logout"),
    path("reports/", views.summary, name="summary"),
    path("reports/projects/", views.projects, name="projects"),
    path("reports/tasks/", views.tasks, name="tasks"),
    path("reports/members/", views.members, name="members"),
]