from django.urls import path

from learning.views import (
    ChecklistView,
    DrivingReadinessView,
    PracticeAnswerView,
    PracticeView,
    ProgressView,
)

urlpatterns = [
    path("learners/<int:learner_id>/test-ready", DrivingReadinessView.as_view()),
    path("practice-test", PracticeView.as_view()),
    path("practice-test/answer", PracticeAnswerView.as_view()),
    path("learners/<int:learner_id>/progress", ProgressView.as_view()),
    path("checklist/<int:item_id>", ChecklistView.as_view()),
]
