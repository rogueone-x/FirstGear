from django.urls import path

from accounts import views

urlpatterns = [
    path("set-password", views.SetPasswordView.as_view()),
    path("login", views.LoginView.as_view()),
    path("me", views.MeView.as_view()),
]
