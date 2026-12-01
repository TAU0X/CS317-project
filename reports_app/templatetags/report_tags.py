"""Template helpers that keep filters in the URL (query-string persistence)."""
from django import template
from django.utils.html import format_html

register = template.Library()


@register.simple_tag(takes_context=True)
def query(context, **changes):
    """
    Current query string with some keys changed. A value of None or "" removes the key.
    Usage: <a href="?{% query page=3 %}">
    """
    params = context["request"].GET.copy()
    for key, value in changes.items():
        if value is None or value == "":
            params.pop(key, None)
        else:
            params[key] = value
    return params.urlencode()


@register.simple_tag(takes_context=True)
def sort_header(context, key, label, default_dir="asc"):
    """
    A clickable column header. Clicking the active column flips the direction.
    Keeps every other filter and resets the page number.
    """
    request = context["request"]
    current_sort = context.get("sort")
    current_dir = context.get("dir", "asc")
    params = request.GET.copy()
    params.pop("page", None)
    if current_sort == key:
        new_dir = "desc" if current_dir == "asc" else "asc"
        arrow = " ▲" if current_dir == "asc" else " ▼"
        aria = "ascending" if current_dir == "asc" else "descending"
    else:
        new_dir = default_dir
        arrow = ""
        aria = "none"
    params["sort"] = key
    params["dir"] = new_dir
    return format_html(
        '<a class="sort-link" href="?{}" aria-sort="{}">{}<span class="sort-arrow">{}</span></a>',
        params.urlencode(),
        aria,
        label,
        arrow,
    )
