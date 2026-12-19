from django.urls import path

from scheduling import views

urlpatterns = [
    path("slots", views.SlotsView.as_view()),
    path("day", views.DayView.as_view()),
    path("lessons/<int:lesson_id>/complete", views.CompleteLessonView.as_view()),
    path("lessons/<int:lesson_id>/no-show", views.NoShowLessonView.as_view()),
]
