"""Web upload should reject bad input instead of returning a generic 500."""
import io

from src.app import app

client = app.test_client()


def _upload(body: bytes, seats: str, name: str = "votes.csv"):
    return client.post(
        "/upload",
        data={"file": (io.BytesIO(body), name), "seats": seats},
        content_type="multipart/form-data",
    )


def test_upload_allocates():
    response = _upload(b"Group,Votes\nA,3\nB,1\n", "4")
    assert response.status_code == 200
    body = response.get_json()
    assert body["success"] is True
    assert body["results"] == {"A": 3, "B": 1}


def test_upload_duplicate_is_400():
    response = _upload(b"Group,Votes\nA,1\nA,2\n", "4")
    assert response.status_code == 400
    assert "appears twice" in response.get_json()["error"]


def test_upload_bad_votes_is_400():
    response = _upload(b"Group,Votes\nA,nope\n", "4")
    assert response.status_code == 400
    assert "whole number" in response.get_json()["error"]


def test_upload_too_few_seats_is_400():
    response = _upload(b"Group,Votes\nA,10\nB,10\n", "1")
    assert response.status_code == 400
    assert "at least 2 seats" in response.get_json()["error"]


def test_upload_seat_cap_is_400():
    response = _upload(b"Group,Votes\nA,10\n", "1001")
    assert response.status_code == 400
    assert "safe limits" in response.get_json()["error"]


def test_upload_not_utf8_is_400():
    response = _upload(b"\xff\xfe", "4")
    assert response.status_code == 400
    assert "UTF-8" in response.get_json()["error"]


def test_upload_too_large_is_413():
    old = app.config["MAX_CONTENT_LENGTH"]
    app.config["MAX_CONTENT_LENGTH"] = 32
    try:
        response = _upload(b"x" * 80, "4")
        assert response.status_code == 413
        assert "too large" in response.get_json()["error"]
    finally:
        app.config["MAX_CONTENT_LENGTH"] = old
