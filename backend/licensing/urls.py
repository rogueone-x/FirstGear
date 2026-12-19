from django.urls import path

from licensing import views

urlpatterns = [
    path("learners/<int:learner_id>/licence", views.LicenceView.as_view()),
    path("learners/<int:learner_id>/licences", views.RecordLicenceView.as_view()),
    path("learners/<int:learner_id>/tests", views.BookTestView.as_view()),
    path("tests/<int:test_id>/reserve-car", views.ReserveTestCarView.as_view()),
    path("tests/<int:test_id>/result", views.TestResultView.as_view()),
]
