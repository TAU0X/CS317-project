from django.conf import settings


def report_context(request):
    return {
        "php_base_url": settings.PHP_BASE_URL,
        "report_user": getattr(request, "report_user", None),
    }
