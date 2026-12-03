from datetime import timedelta
from itertools import chain

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db.models import Count
from django.utils import timezone

from .models import Answer, Question, Tag

POPULAR_TAGS_KEY = "popular_tags"
BEST_MEMBERS_KEY = "best_members"

CACHE_TTL = 60 * 15

# Популярные теги
POPULAR_TAGS_LIMIT = 10        # сколько тегов (просто в 5 дз написнао 10, а в тз 30)
POPULAR_TAGS_DAYS = 90       

# Лучшие пользователи
BEST_MEMBERS_LIMIT = 10        # сколько авторов показываем
BEST_MEMBERS_DAYS = 7         
TOP_N = 50                    


def calc_popular_tags():
    since = timezone.now() - timedelta(days=POPULAR_TAGS_DAYS)
    tags = (
        Tag.objects.filter(questions__created_at__gte=since)
        .annotate(num=Count("questions", distinct=True))
        .order_by("-num")[:POPULAR_TAGS_LIMIT]
    )

    return [{"name": t.name, "slug": t.slug, "count": t.num} for t in tags]


def calc_best_members():
    since = timezone.now() - timedelta(days=BEST_MEMBERS_DAYS)

    questions = (Question.objects.filter(created_at__gte=since)
                 .order_by("-rating").values_list("author_id", "rating")[:TOP_N])
    answers = (Answer.objects.filter(created_at__gte=since)
               .order_by("-rating").values_list("author_id", "rating")[:TOP_N])


    best = {}
    for author_id, rating in sorted(chain(questions, answers),
                                    key=lambda x: x[1], reverse=True):
        best.setdefault(author_id, rating)
        if len(best) == BEST_MEMBERS_LIMIT:
            break

    users = get_user_model().objects.in_bulk(list(best))
    result = []
    for user_id, rating in best.items(): 
        user = users[user_id]
        profile = getattr(user, "profile", None)
        result.append({
            "id": user.id,
            "name": getattr(profile, "nick", None) or user.username,
            "score": rating,
        })
    return result


def get_popular_tags():
    data = cache.get(POPULAR_TAGS_KEY)
    if data is None:
        data = calc_popular_tags()
        cache.set(POPULAR_TAGS_KEY, data, CACHE_TTL)
    return data


def get_best_members():  
    data = cache.get(BEST_MEMBERS_KEY)
    if data is None:
        data = calc_best_members()
        cache.set(BEST_MEMBERS_KEY, data, CACHE_TTL)
    return data