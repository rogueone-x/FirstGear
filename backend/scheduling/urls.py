from django.urls import path

from scheduling import views

urlpatterns = [
    path("slots", views.SlotsView.as_view()),
]
