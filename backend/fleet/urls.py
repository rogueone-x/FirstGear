from django.urls import path

from fleet.views import FineConfirmView, FineView, VehicleDetailView, VehicleExpenseView, VehicleListView

urlpatterns = [
    path("fines", FineView.as_view()),
    path("fines/<int:id>/confirm", FineConfirmView.as_view()),
    path("vehicles", VehicleListView.as_view()),
    path("vehicles/<int:id>", VehicleDetailView.as_view()),
    path("vehicles/<int:id>/expenses", VehicleExpenseView.as_view()),
]
