from django.conf import settings
from django.shortcuts import redirect

from .models import User


def login_required(view):
    def wrapper(request, *args, **kwargs):
        user_id = request.session.get("user_id")
        user = User.objects.filter(id=user_id).first()
        if user is None:
            return redirect(settings.PHP_URL + "/login.php")
        request.user_obj = user
        return view(request, *args, **kwargs)

    return wrapper
