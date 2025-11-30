from django.urls import path
from . import views

urlpatterns = [
    path("", views.upload_view, name="upload"),
    path("quiz/select/", views.quiz_select_view, name="quiz_select"),
    path("quiz/<int:material_id>/", views.quiz_view, name="quiz"),
    path("chat/", views.chat_list_view, name="chat_list"),
    path("chat/<int:material_id>/", views.chat_view, name="chat"),
]
