from django.urls import path

from instructors.views import (
    InstructorDetailView,
    InstructorListView,
    MyHoursView,
    OfficeHoursView,
    TodayView,
)

urlpatterns = [
    path("instructors", InstructorListView.as_view()),
    path("instructors/hours", OfficeHoursView.as_view()),
    path("instructors/me/today", TodayView.as_view()),
    path("instructors/me/hours", MyHoursView.as_view()),
    path("instructors/<int:id>", InstructorDetailView.as_view()),
]
