from django.urls import path

from learning.views import ChecklistView, PracticeView, ProgressView

urlpatterns = [
    path("practice-test", PracticeView.as_view()),
    path("learners/<int:learner_id>/progress", ProgressView.as_view()),
    path("checklist/<int:item_id>", ChecklistView.as_view()),
]
