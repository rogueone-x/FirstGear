from django.urls import path

from automation import views

urlpatterns = [
    path("attention", views.AttentionView.as_view()),
    path("vehicles/<int:vehicle_id>/breakdown", views.BreakdownView.as_view()),
    path("vehicles/<int:vehicle_id>/return", views.ReturnVehicleView.as_view()),
    path("recovery-plans/<int:plan_id>", views.RecoveryPlanView.as_view()),
]
