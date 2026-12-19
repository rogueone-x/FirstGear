from datetime import datetime
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from .test_slots import enrol


def image(fmt="PNG"):
    data = BytesIO()
    Image.new("RGB", (32, 32)).save(data, fmt)
    return SimpleUploadedFile("phone." + fmt.lower(), data.getvalue(), "image/" + fmt.lower())


def test_private_joining(priya, rohan, office, suresh, log_in, api, clock, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    row = enrol(priya.person)
    owner, staff, other, teacher = map(log_in, (priya, office, rohan, suresh))
    path = f"/api/learners/{priya.person_id}/documents"
    assert owner.get(path).json() == {"documents": [], "signed_at": None, "course": row.course.name}
    assert staff.post(path, {"kind": "signature", "file": image()}, format="multipart").status_code == 403
    for kind in ("id", "address", "photo", "signature"):
        file = image("JPEG" if kind == "photo" else "PNG")
        content = file.read()
        file.seek(0)
        assert owner.post(path, {"kind": kind, "file": file}, format="multipart").status_code == 201
        assert owner.post(path, {"kind": kind, "file": image()}, format="multipart").status_code == 422
        url = path + "/" + kind
        assert api.get(url).status_code == 401
        for client in other, teacher:
            assert client.get(url).status_code == 403
        for client in owner, staff:
            response = client.get(url)
            assert "no-store" in response["Cache-Control"]
            assert b"".join(response.streaming_content) == content
    initial = staff.get(path).json()
    assert datetime.fromisoformat(initial["signed_at"]) == clock.now()
    assert len(initial["documents"]) == 3
    checked = clock.now()
    for doc in initial["documents"]:
        assert doc["checked_at"] is doc["checked_by"] is None
        check = f"/api/documents/{doc['id']}/check"
        assert owner.post(check).status_code == 403
        assert staff.post(check).status_code == 204
    clock.advance(hours=1)
    assert staff.post(check).status_code == 204
    for doc in owner.get(path).json()["documents"]:
        assert doc["checked_by"] == office.email
        assert datetime.fromisoformat(doc["checked_at"]) == checked


def test_bad_images(priya, log_in):
    enrol(priya.person)
    client = log_in(priya)
    for content, reason in [(b"<html>", "JPEG"), (b"x" * (5 * 1024**2 + 1), "5 MB")]:
        file = SimpleUploadedFile("fake.png", content, "image/png")
        response = client.post(f"/api/learners/{priya.person_id}/documents",
                               {"kind": "id", "file": file}, format="multipart")
        assert response.status_code == 422
        assert response.json()["field"] == "file" and reason in response.json()["message"]
