from django.urls import path

from common.demo import views

urlpatterns = [
    path("clock", views.ClockView.as_view()),
    path("load", views.LoadView.as_view()),
    path("login-as", views.LoginAsView.as_view()),
]
