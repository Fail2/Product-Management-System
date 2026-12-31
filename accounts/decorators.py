from functools import wraps

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from .models import User


def is_admin_or_superuser(user):
    return user.is_authenticated and (
        user.is_superuser or user.role == User.Role.ADMIN
    )


def admin_or_superuser_required(view_func):
    @wraps(view_func)
    def wrapped_view(request, *args, **kwargs):
        if is_admin_or_superuser(request.user):
            return view_func(request, *args, **kwargs)

        messages.error(
            request,
            "You must log in with an admin or superuser account to perform this operation.",
        )
        referer = request.META.get("HTTP_REFERER")
        if referer and url_has_allowed_host_and_scheme(
            referer,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(referer)
        return redirect(reverse("products:product_list"))

    return wrapped_view
