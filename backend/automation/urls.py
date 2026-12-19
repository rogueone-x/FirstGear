from django.urls import path

from automation.views import AttentionView

urlpatterns = [path("attention", AttentionView.as_view())]
