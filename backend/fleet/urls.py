from django.urls import path

from fleet.views import VehicleDetailView, VehicleExpenseView, VehicleListView

urlpatterns = [
    path("vehicles", VehicleListView.as_view()),
    path("vehicles/<int:id>", VehicleDetailView.as_view()),
    path("vehicles/<int:id>/expenses", VehicleExpenseView.as_view()),
]
