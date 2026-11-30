from datetime import UTC, datetime
from types import SimpleNamespace

import httpx
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

import app.controllers.passport as passport_controller
from app.clients.achievement_client import AchievementServiceClient
from app.clients.user_client import UserServiceClient
from app.routes.passport import passport_bp
from app.schemas.passport import ItemSource, PassportResponse
from app.services.passport import PassportService

PROFILE = {
    "id": 21,
    "email": "student@example.com",
    "first_name": "Ada",
    "last_name": "Lovelace",
    "role": "student",
    "public_slug": "ada-lovelace",
    "public_link_active": True,
}


class StubClient:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error

    def get_me(self, _access_token):
        if self.error:
            raise self.error
        return self.result

    def get_my_achievements(self, _access_token):
        if self.error:
            raise self.error
        return self.result

    def close(self):
        pass


def build_service(monkeypatch, profile=PROFILE, achievements=None, user_error=None, achievement_error=None):
    monkeypatch.setattr(
        "app.services.passport.UserServiceClient",
        lambda _config: StubClient(profile, user_error),
    )
    monkeypatch.setattr(
        "app.services.passport.AchievementServiceClient",
        lambda _config: StubClient(achievements or [], achievement_error),
    )
    return PassportService(SimpleNamespace())


def test_aggregates_event_and_manual_passport_items(monkeypatch):
    items = [
        {
            "id": 101,
            "category": "event",
            "date": "2026-10-12T09:00:00Z",
            "title": "Robotics Challenge",
            "status": "earned",
            "visibility": "public",
        },
        {
            "id": "manual-1",
            "category": "manual",
            "date": "2026-10-13T09:00:00+00:00",
            "title": "Volunteer Work",
            "status": "claimed",
            "visibility": "private",
            "source": "manual",
        },
    ]

    result = build_service(monkeypatch, achievements=items).get_my_passport("token")

    assert result.profile.id == str(PROFILE["id"])
    assert [item.category for item in result.items] == ["event", "manual"]
    assert [item.title for item in result.items] == ["Robotics Challenge", "Volunteer Work"]
    assert [item.id for item in result.items] == ["101", "manual-1"]
    assert [item.status.value for item in result.items] == ["earned", "claimed"]
    assert [item.visibility.value for item in result.items] == ["public", "private"]
    assert [item.source for item in result.items] == [
        ItemSource.ACHIEVEMENT,
        ItemSource.MANUAL,
    ]
    assert result.items[0].date == datetime(2026, 10, 12, 9, tzinfo=UTC)
    assert not result.partial


def test_achievement_outage_is_reported_as_partial(monkeypatch):
    result = build_service(
        monkeypatch,
        achievement_error=httpx.ConnectError("offline"),
    ).get_my_passport("token")

    assert result.profile.id == str(PROFILE["id"])
    assert result.items == []
    assert result.partial
    assert result.errors == {"achievements": "Achievement service unavailable: ConnectError"}


def test_user_outage_keeps_available_items_in_partial_response(monkeypatch):
    achievements = [
        {
            "id": "event-1",
            "category": "event",
            "date": "2026-10-12T09:00:00Z",
            "title": "Robotics Challenge",
            "status": "earned",
            "visibility": "public",
        }
    ]
    result = build_service(
        monkeypatch,
        achievements=achievements,
        user_error=httpx.ConnectError("offline"),
    ).get_my_passport("token")

    assert result.profile is None
    assert len(result.items) == 1
    assert result.partial
    assert result.errors == {"profile": "User service unavailable: ConnectError"}


def test_missing_user_is_not_reported_as_a_partial_outage(monkeypatch):
    service = build_service(monkeypatch, profile=None)

    with pytest.raises(LookupError, match="User not found"):
        service.get_my_passport("token")


def test_achievement_503_is_not_silently_returned_as_empty(monkeypatch):
    request = httpx.Request("GET", "http://achievement-service/api/achievements/me")
    response = httpx.Response(503, request=request)
    client = AchievementServiceClient(
        SimpleNamespace(
            ACHIEVEMENT_SERVICE_URL="http://achievement-service",
            HTTP_TIMEOUT=1,
            HTTP_MAX_RETRIES=1,
        )
    )

    class HttpClient:
        def get(self, *_args, **_kwargs):
            return response

    client._client = HttpClient()

    with pytest.raises(httpx.HTTPStatusError):
        client.get_my_achievements("token")


def test_achievement_client_uses_configured_attempt_limit():
    attempts = 0

    def fail_request(request):
        nonlocal attempts
        attempts += 1
        raise httpx.ConnectError("offline", request=request)

    client = AchievementServiceClient(
        SimpleNamespace(
            ACHIEVEMENT_SERVICE_URL="http://achievement-service",
            HTTP_TIMEOUT=1,
            HTTP_MAX_RETRIES=1,
        )
    )
    client._client = httpx.Client(transport=httpx.MockTransport(fail_request))

    try:
        with pytest.raises(httpx.ConnectError):
            client.get_my_achievements("token")
        assert attempts == 1
    finally:
        client.close()


def test_user_client_uses_direct_service_route():
    def handle_request(request):
        assert request.url.path == "/me"
        return httpx.Response(200, json={"data": PROFILE})

    client = UserServiceClient(
        SimpleNamespace(
            USER_SERVICE_URL="http://user-service:8001",
            HTTP_TIMEOUT=1,
            HTTP_MAX_RETRIES=1,
        )
    )
    client._client = httpx.Client(transport=httpx.MockTransport(handle_request))

    try:
        assert client.get_me("token") == PROFILE
    finally:
        client.close()


def test_endpoint_returns_partial_response_when_dependency_is_unavailable(monkeypatch):
    class PartialPassportService:
        def __init__(self, _config):
            pass

        def get_my_passport(self, _access_token):
            return PassportResponse(
                profile=None,
                items=[],
                partial=True,
                errors={"profile": "User service unavailable: ConnectError"},
            )

        def close(self):
            pass

    monkeypatch.setattr(
        passport_controller,
        "PassportService",
        PartialPassportService,
    )
    app = Flask(__name__)
    app.config.update(
        JWT_SECRET_KEY="test-secret-that-is-at-least-32-bytes-long",
        JWT_TOKEN_LOCATION=["headers"],
    )
    JWTManager(app)
    app.register_blueprint(passport_bp)
    with app.app_context():
        token = create_access_token(identity="student-1")

    response = app.test_client().get(
        "/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json["data"]["profile"] is None
    assert response.json["data"]["partial"] is True
    assert response.json["data"]["errors"]["profile"].startswith(
        "User service unavailable:"
    )
