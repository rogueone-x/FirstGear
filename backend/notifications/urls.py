from django.urls import path

from notifications.views import MessageSeenView

urlpatterns = [path("messages/<int:message_id>/seen", MessageSeenView.as_view())]
