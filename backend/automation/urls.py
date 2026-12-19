from django.urls import path

from automation import views

urlpatterns = [
    path("attention", views.AttentionView.as_view()),
    path("vehicles/<int:vehicle_id>/breakdown", views.BreakdownView.as_view()),
    path("vehicles/<int:vehicle_id>/return", views.ReturnVehicleView.as_view()),
    path("instructors/<int:id>/leave", views.LeaveView.as_view()),
    path("instructors/<int:id>/leave/<int:leave_id>", views.LeaveDetailView.as_view()),
    path(
        "instructors/<int:id>/leave/<int:leave_id>/prepare-today", views.PrepareTodayView.as_view()
    ),
    path("recovery-plans/<int:plan_id>", views.RecoveryPlanView.as_view()),
    path(
        "recovery-plans/<int:plan_id>/items/<int:item_id>", views.RecoveryItemView.as_view()
    ),
    path("recovery-plans/<int:plan_id>/approve", views.ApproveRecoveryPlanView.as_view()),
    path("recovery-plans/<int:plan_id>/contact-outcomes", views.ContactOutcomeView.as_view()),
    path("instructors/me/incidents", views.MyIncidentsView.as_view()),
    path("instructors/me/incidents/<int:plan_id>", views.MyIncidentView.as_view()),
]
