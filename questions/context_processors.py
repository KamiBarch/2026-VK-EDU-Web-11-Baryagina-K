from .services import get_best_members, get_popular_tags


def sidebar_tags(request):
    return {
        "sidebar_tags": get_popular_tags(),
        "best_members": get_best_members(),
    }