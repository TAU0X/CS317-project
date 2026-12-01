"""Root URL configuration for the reports layer."""
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="/reports/", permanent=False)),
    path("", include("reports_app.urls")),
]

# Styled error pages (used when DEBUG=False, and always for 403).
handler400 = "reports_app.views.error_400"
handler403 = "reports_app.views.error_403"
handler404 = "reports_app.views.error_404"
handler500 = "reports_app.views.error_500"
