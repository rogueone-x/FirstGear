from django.urls import path

from scheduling.views import DayView

urlpatterns = [path("day", DayView.as_view())]
