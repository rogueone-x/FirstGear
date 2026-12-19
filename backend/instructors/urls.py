from django.urls import path

from instructors.views import (
    InstructorDetailView,
    InstructorListView,
    TodayView,
)

urlpatterns = [
    path("instructors", InstructorListView.as_view()),
    path("instructors/me/today", TodayView.as_view()),
    path("instructors/<int:id>", InstructorDetailView.as_view()),
]
