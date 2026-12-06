from django.urls import path
from . import views
from questions.views import centrifugo_token

urlpatterns = [
    path('', views.index, name='index'),
    path('hot/', views.hot_questions, name='hot'),
    path('tag/<str:tag_name>/', views.tag_questions, name='tag'),
    path('question/<int:question_id>/', views.question_detail, name='question'),
    path('ask/', views.ask_view, name='ask'),
    path("question/vote/", views.question_vote, name="question_vote"),
    path("answer/vote/", views.answer_vote, name="answer_vote"),
    path("answer/approval/", views.answer_approval, name="answer_approval",),
    path("centrifugo/token/", centrifugo_token, name="centrifugo_token"),
    path("answer/<int:answer_id>/card/", views.answer_card, name="answer_card"),
    path("search/", views.search_questions, name="search"),
    path("search/suggest/", views.search_suggest, name="search_suggest"),

]
