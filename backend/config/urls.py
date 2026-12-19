"""Every path is under /api, with no trailing slash."""

from django.conf import settings
from django.urls import include, path

from courses.views import CoursesView, EnrolView

urlpatterns = [
    path("api/courses", CoursesView.as_view()),
    path("api/learners/<int:learner_id>/enrol", EnrolView.as_view()),
    path("api/", include("accounts.urls")),
    path("api/", include("automation.urls")),
    path("api/", include("crm.urls")),
    path("api/", include("documents.urls")),
    path("api/", include("finance.urls")),
    path("api/", include("fleet.urls")),
    path("api/", include("instructors.urls")),
    path("api/", include("learners.urls")),
    path("api/", include("learning.urls")),
    path("api/", include("licensing.urls")),
    path("api/", include("notifications.urls")),
    path("api/", include("scheduling.urls")),
]
if settings.DEMO_MODE:
    urlpatterns.append(path("api/demo/", include("common.demo.urls")))

handler400 = "common.errors.bad_request"
handler404 = "common.errors.page_not_found"
handler500 = "common.errors.server_error"
