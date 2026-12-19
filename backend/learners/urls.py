from django.urls import path

from learners import views

urlpatterns = [
    path("search", views.SearchView.as_view()),
    path("learners/me/share-link", views.ShareLinkView.as_view()),
    path("shared/<str:token>", views.SharedView.as_view()),
    path("learners", views.LearnerListView.as_view()),
    path("learners/<int:learner_id>/profile", views.ProfileView.as_view()),
]
