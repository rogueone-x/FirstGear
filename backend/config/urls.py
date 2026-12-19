"""Every path is under /api, with no trailing slash."""

from django.urls import include, path

urlpatterns = [
    path("api/", include("accounts.urls")),
    path("api/", include("learners.urls")),
]

handler400 = "common.errors.bad_request"
handler404 = "common.errors.page_not_found"
handler500 = "common.errors.server_error"
