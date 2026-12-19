from django.urls import path

from instructors.views import TodayView

urlpatterns = [path("instructors/me/today", TodayView.as_view())]
