from smtplib import SMTPException

from celery import shared_task
from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail
from django.urls import reverse

from .models import Answer
from .services import (
    BEST_MEMBERS_KEY,
    CACHE_TTL,
    POPULAR_TAGS_KEY,
    calc_best_members,
    calc_popular_tags,
)

import requests
from questions.centrifugo import publish_to_channel
from questions.models import Answer
from django.templatetags.static import static


@shared_task
def refresh_popular_tags():
    cache.set(POPULAR_TAGS_KEY, calc_popular_tags(), CACHE_TTL) #пересчитываем популярные тэги


@shared_task
def refresh_best_members():
    cache.set(BEST_MEMBERS_KEY, calc_best_members(), CACHE_TTL) # пересчитываем 2 популярных юсера


@shared_task(autoretry_for=(SMTPException, OSError), retry_backoff=True, max_retries=3)
def notify_question_author(answer_id: int) -> None:
    """Письмо автору вопроса о новом ответе."""
    answer = Answer.objects.select_related("question__author", "author").get(pk=answer_id)
    question = answer.question
    recipient = question.author

    if not recipient.email:
        return

    url = settings.SITE_URL + question.get_absolute_url()
    send_mail(
        subject=f"New answer to the question «{question.title}»",
        message=f"There is a new answer to your question.\n\nLook: {url}",
        html_message=(
                f"<p>There is a new answer to your question.</p>"
                f'<p>Look: <a href="{url}" target="_blank" rel="noopener">{url}</a></p>'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient.email],
    )

@shared_task(autoretry_for=(requests.RequestException, OSError), retry_backoff=True, max_retries=3)
def publish_new_answer(answer_id: int) -> None:
    answer = (
        Answer.objects.select_related("author__profile", "question")
        .filter(pk=answer_id)
        .first()
    )
    if answer is None:
        return

    profile = getattr(answer.author, "profile", None)
    author_name = getattr(profile, "nick", None) or answer.author.username
    avatar_url = (
        profile.avatar.url
        if profile and profile.avatar
        else static("core/img/avatar.jpg")
    )

    channel = f"{settings.CENTRIFUGO_NAMESPACE}:question_{answer.question_id}"
    publish_to_channel(
        channel=channel,
        data={
            "answer_id": answer.pk,
            "question_id": answer.question_id,
            "author": author_name,
            "author_avatar": avatar_url,
            "text": answer.text,
            "created_at": answer.created_at.isoformat(),
        },
    )