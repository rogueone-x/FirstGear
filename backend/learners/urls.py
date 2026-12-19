from django.urls import path

from learners import views

urlpatterns = [
    path("learners", views.LearnerListView.as_view()),
    path("learners/<int:learner_id>/profile", views.ProfileView.as_view()),
]
