"""Access control for report pages."""
from functools import wraps

from django.shortcuts import render
from django.views.decorators.cache import never_cache

from .models import User


def report_login_required(view):
    """
    Allow the view only for a user who signed in through /sso/.

    The user is re-read from the database on every request, so a deleted account
    or a changed role takes effect immediately.
    """

    @never_cache
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        uid = request.session.get("uid")
        user = User.objects.filter(id=uid).first() if isinstance(uid, int) else None
        if user is None:
            request.session.flush()
            return render(
                request,
                "reports_app/error.html",
                {
                    "code": 403,
                    "title": "Please sign in first",
                    "message": "Open Reports from the Task Hub so we know who you are.",
                    "show_login": True,
                },
                status=403,
            )
        if user.role != request.session.get("role"):
            request.session.flush()
            return render(
                request,
                "reports_app/error.html",
                {
                    "code": 403,
                    "title": "Your role has changed",
                    "message": "Your account role changed since you signed in. Please open Reports from the Task Hub again.",
                    "show_login": True,
                },
                status=403,
            )
        request.report_user = user
        return view(request, *args, **kwargs)

    return wrapper
