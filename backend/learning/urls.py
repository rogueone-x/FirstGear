from django.urls import path

from learning.views import ProgressView

urlpatterns = [path("learners/<int:learner_id>/progress", ProgressView.as_view())]
