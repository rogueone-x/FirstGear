from django.urls import path

from finance import views

urlpatterns = [
    path("business", views.BusinessView.as_view()),
    path("business/export", views.BusinessExportView.as_view()),
    path("learners/<int:learner_id>/bill", views.BillView.as_view()),
    path("learners/<int:learner_id>/payments", views.PaymentsView.as_view()),
    path("learners/<int:learner_id>/charges", views.ChargesView.as_view()),
    path("learners/<int:learner_id>/payment-reminder", views.PaymentReminderView.as_view()),
]
