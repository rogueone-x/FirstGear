from django.urls import path

from crm import views

urlpatterns = [
    path("enquiries", views.EnquiryCreateView.as_view()),
    path("enquiries/<int:person_id>", views.EnquiryDetailView.as_view()),
    path("enquiries/<int:person_id>/follow-ups", views.FollowUpView.as_view()),
]
