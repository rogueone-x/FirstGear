import pytest
from django.core.management import call_command

DEMO_EMAILS = ["learner@example.com", "instructor@example.com", "office@example.com"]


@pytest.mark.django_db
def test_demo_logins_work_only_while_demo_mode_is_on(api, settings):
    def statuses():
        return [
            api.post("/api/login", {"email": email, "password": "firstgear-demo"}).status_code
            for email in DEMO_EMAILS
        ]

    for demo_mode, expected in [(False, 401), (True, 200), (False, 401), (True, 200)]:
        settings.DEMO_MODE = demo_mode
        call_command("create_demo_logins")
        assert statuses() == [expected] * 3
