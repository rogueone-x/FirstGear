from django.urls import path

from instructors.views import (
    InstructorDetailView,
    InstructorLeaveDetailView,
    InstructorLeaveView,
    InstructorListView,
    TodayView,
)

urlpatterns = [
    path("instructors", InstructorListView.as_view()),
    path("instructors/me/today", TodayView.as_view()),
    path("instructors/<int:id>", InstructorDetailView.as_view()),
    path("instructors/<int:id>/leave", InstructorLeaveView.as_view()),
    path("instructors/<int:id>/leave/<int:leave_id>", InstructorLeaveDetailView.as_view()),
]
