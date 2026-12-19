from django.urls import path

from licensing import views

urlpatterns = [
    path("learners/<int:learner_id>/licence", views.LicenceView.as_view()),
    path("learners/<int:learner_id>/licences", views.RecordLicenceView.as_view()),
]
