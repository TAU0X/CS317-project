from django.conf import settings


def php_url(request):
    return {"php_url": settings.PHP_URL}
