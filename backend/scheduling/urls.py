from django.urls import path

from scheduling import views

urlpatterns = [
    path("slots", views.SlotsView.as_view()),
    path("day", views.DayView.as_view()),
    path("lessons", views.BookLessonView.as_view()),
    path("drafts", views.DraftBatchView.as_view()),
    path("unplaced-lessons/<int:unplaced_id>", views.UnplacedLessonView.as_view()),
    path("unplaced-lessons/<int:unplaced_id>/place", views.PlaceUnplacedLessonView.as_view()),
    path("learners/<int:learner_id>/draft", views.DraftView.as_view()),
    path("learners/<int:learner_id>/draft/accept", views.AcceptDraftView.as_view()),
    path("learners/<int:learner_id>/lessons", views.LearnerScheduleView.as_view()),
    path("learners/me/home", views.LearnerHomeView.as_view()),
    path("lessons/<int:lesson_id>/move", views.MoveLessonView.as_view()),
    path("lessons/<int:lesson_id>/cancel", views.CancelLessonView.as_view()),
    path("lessons/<int:lesson_id>/complete", views.CompleteLessonView.as_view()),
    path("lessons/<int:lesson_id>/no-show", views.NoShowLessonView.as_view()),
]
