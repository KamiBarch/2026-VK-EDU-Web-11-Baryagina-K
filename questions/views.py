from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import override
from django.views.decorators.http import require_http_methods, require_safe
from django.urls import reverse

from .forms import (
    AnswerApprovalForm,
    AnswerForm,
    AnswerVoteForm,
    QuestionForm,
    QuestionVoteForm,
)
from .models import Answer, Question, Tag
from questions.tasks import notify_question_author, publish_new_answer
from questions.centrifugo import generate_connection_token


def answer_vote(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Use POST to vote."},
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Log in to vote."},
            status=401,
        )

    form = AnswerVoteForm(request.POST)

    if not form.is_valid():
        errors = form.errors.get_json_data()
        first_error = next(iter(errors.values()))[0]["message"]

        return JsonResponse(
            {"error": first_error},
            status=400,
        )

    try:
        rating, value, changed = form.save(request.user)
    except Answer.DoesNotExist:
        return JsonResponse(
            {"error": "Answer not found."},
            status=404,
        )

    if not changed:
        return JsonResponse(
            {
                "error": "You already selected this vote.",
                "rating": rating,
                "value": value,
            },
            status=409,
        )

    return JsonResponse(
        {
            "rating": rating,
            "value": value,
        }
    )

def question_vote(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Use POST to vote."},
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {"error": "Log in to vote."},
            status=401,
        )

    form = QuestionVoteForm(request.POST)

    if not form.is_valid():
        errors = form.errors.get_json_data()
        first_error = next(iter(errors.values()))[0]["message"]

        return JsonResponse(
            {"error": first_error},
            status=400,
        )

    try:
        rating, value, changed = form.save(request.user)
    except Question.DoesNotExist:
        return JsonResponse(
            {"error": "Question not found."},
            status=404,
        )

    if not changed:
        return JsonResponse(
            {
                "error": "You already selected this vote.",
                "rating": rating,
                "value": value,
            },
            status=409,
        )


    return JsonResponse(
        {
            "rating": rating,
            "value": value,
        }
    )




def paginate(queryset, request, per_page):
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get("page", 1))


def render_question_list(request, queryset, title, active_tab=None):
    return render(request, "core/index.html", {
        "page_obj": paginate(
            queryset.for_cards().with_my_vote(request.user),
            request,
            settings.QUESTIONS_PER_PAGE,
        ),
        "page_title": title,
        "active_tab": active_tab,
    })


@require_safe
def index(request):
    return render_question_list(request, Question.objects.new(), "New questions", "new")


@require_safe
def hot_questions(request):
    return render_question_list(request, Question.objects.best(), "Hot questions", "hot")


@require_safe
def tag_questions(request, tag_name):
    tag = get_object_or_404(Tag, slug=tag_name)
    questions = Question.objects.by_tag(tag.slug)
    return render_question_list(request, questions, f"Tags: {tag.name}")


@require_http_methods(["GET", "HEAD", "POST"])

def question_detail(request, question_id):
    with override("en"):
        if request.method == "POST" and not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        question = get_object_or_404(
            Question.objects.with_author_and_tags().with_my_vote(request.user),
            pk=question_id,
        )

        if request.method == "POST":
            form = AnswerForm(request.user, question, request.POST)

            if form.is_valid():
                with transaction.atomic():
                    answer = form.save()
                    transaction.on_commit(
                        lambda: (notify_question_author.delay(answer.pk),
                        publish_new_answer.delay(answer.pk),
                        )
                    )

                return redirect(
                    f"{question.get_absolute_url()}"
                    f"?page={answer.get_page()}#answer-{answer.pk}"
                )
        else:
            form = AnswerForm(request.user, question)

        answers = Answer.objects.for_question(question).with_my_vote(request.user)
        page = paginate(answers, request, settings.ANSWERS_PER_PAGE)
        context = {
            "question": question,
            "page_obj": page,
            "answer_form": form,
            "centrifugo_ws_url": settings.CENTRIFUGO_WS_URL,
            "centrifugo_channel": f"{settings.CENTRIFUGO_NAMESPACE}:question_{question.pk}",
            "centrifugo_token_url": reverse("centrifugo_token"),
            "is_first_page": page.number == 1,
        }
        return render(request, "core/question.html", context)

@login_required
@require_http_methods(["GET", "HEAD", "POST"])
def ask_view(request):
    with override("en"):
        if request.method == "POST":
            form = QuestionForm(request.user, request.POST)

            if form.is_valid():
                question = form.save()
                return redirect(question.get_absolute_url())
        else:
            form = QuestionForm(request.user)

        return render(
            request,
            "core/ask.html",
            {"form": form},
        )


def answer_approval(request):
    if request.method != "POST":
        return JsonResponse(
            {
                "error": "Use POST to change approval.",
            },
            status=405,
            headers={"Allow": "POST"},
        )

    if not request.user.is_authenticated:
        return JsonResponse(
            {
                "error": "Log in to approve an answer.",
            },
            status=401,
        )

    form = AnswerApprovalForm(request.POST)

    if not form.is_valid():
        errors = form.errors.get_json_data()

        return JsonResponse(
            {
                "error": next(iter(errors.values()))[0]["message"],
            },
            status=400,
        )

    try:
        approved_answer_id = form.save(request.user)

    except PermissionDenied:
        return JsonResponse(
            {
                "error": "Only the question author can approve an answer.",
            },
            status=403,
        )

    except Question.DoesNotExist:
        return JsonResponse(
            {
                "error": "Question not found.",
            },
            status=404,
        )

    except Answer.DoesNotExist:
        return JsonResponse(
            {
                "error": "Answer not found in this question.",
            },
            status=404,
        )

    return JsonResponse(
        {
            "approved_answer_id": (
                None
                if approved_answer_id is None
                else str(approved_answer_id)
            ),
        }
    )

@require_safe
def centrifugo_token(request):
    user_id = request.user.pk if request.user.is_authenticated else None
    return JsonResponse({"token": generate_connection_token(user_id)})

@require_safe
def answer_card(request, answer_id):
    """HTML карточки ответа для текущего пользователя (для realtime-вставки)."""
    with override("en"):
        answer = get_object_or_404(
            Answer.objects.select_related("author__profile", "question")
            .with_my_vote(request.user),
            pk=answer_id,
        )
        return render(request, "core/inc/answer_card.html", {
            "answer": answer,
            "question": answer.question,
            "login_next": answer.question.get_absolute_url(),
        })

@require_safe
def search_questions(request):
    query = request.GET.get("q", "").strip()
    qs = Question.objects.search(query) if query else Question.objects.none()
    return render(
        request,
        "core/search.html",
        {
            "page_obj": paginate(
                qs.for_cards().with_my_vote(request.user),
                request,
                settings.QUESTIONS_PER_PAGE,
            ),
            "page_title": f"Search: {query}" if query else "Search",
            "search_query": query,
        },
    )

@require_safe
def search_suggest(request):
    query = request.GET.get("q", "").strip()
    if len(query) < 2:
        return JsonResponse({"results": []})

    matches = (
        Question.objects.search(query)
        .values("id", "title", "rating")[:7]
    )
    results = [
        {
            "id": item["id"],
            "title": item["title"],
            "rating": item["rating"],
            "url": reverse("question", kwargs={"question_id": item["id"]}),
        }
        for item in matches
    ]
    return JsonResponse({"results": results})