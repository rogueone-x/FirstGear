from django.urls import path

from documents.views import CheckView, DocumentsView, FileView

urlpatterns = [
    path("learners/<int:learner_id>/documents", DocumentsView.as_view()),
    path("learners/<int:learner_id>/documents/<str:kind>", FileView.as_view()),
    path("documents/<int:document_id>/check", CheckView.as_view()),
]
