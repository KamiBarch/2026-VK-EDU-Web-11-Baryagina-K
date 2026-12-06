from django.contrib import auth
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import override
from django.views.csrf import csrf_failure as default_csrf_failure

from .forms import LoginForm, ProfileForm, RegisterForm


def _safe_next_url(request):
    """next из POST/GET, если он ведёт на наш сайт; иначе пустая строка."""
    next_url = request.POST.get("next", request.GET.get("next", "")).strip()

    if url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url

    return ""


@override("en")
def login_view(request):
    next_url = _safe_next_url(request)

    # «Log out» для авторизованных
    if request.user.is_authenticated:
        return render(
            request,
            "core/login.html",
            {"form": None, "next": next_url},
        )

    # создаётся всегда безопасен ли next проверяется до этого
    if request.method == "POST":
        form = LoginForm(request=request, data=request.POST)

        if form.is_valid():
            auth.login(request, form.get_user())
            return HttpResponseRedirect(next_url or reverse("index"))
    else:
        form = LoginForm(request=request)

    return render(
        request,
        "core/login.html",
        {"form": form, "next": next_url},
    )


def signup_view(request):
    with override("en"):
        if request.method == "POST":
            form = RegisterForm(request.POST, request.FILES)

            if form.is_valid():
                user = form.save()
                auth.login(request, user)
                return redirect("index")
        else:
            form = RegisterForm()

        return render(
            request,
            "core/signup.html",
            {"form": form},
        )


@login_required
def profile_view(request):
    with override("en"):
        # если у пользователя нет профиля рrofileForm работает и без него
        profile = getattr(request.user, "profile", None)
        current_avatar_url = (
            profile.avatar.url if profile and profile.avatar else None
        )

        if request.method == "POST":
            form = ProfileForm(
                request.user,
                request.POST,
                request.FILES,
            )

            if form.is_valid():
                form.save()
                return redirect("profile")
        else:
            form = ProfileForm(request.user)

        return render(
            request,
            "core/profile.html",
            {
                "form": form,
                "current_avatar_url": current_avatar_url,
            },
        )


def csrf_failure(request, reason=""):
    """Ошибка CSRF: JSON для AJAX-запрос"""
    if "application/json" in request.headers.get("Accept", ""):
        return JsonResponse(
            {"error": "Could not verify this request. Refresh the page and try again."},
            status=403,
        )

    return default_csrf_failure(request, reason=reason)