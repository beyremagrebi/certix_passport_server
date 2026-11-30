import httpx
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import Config


class AchievementServiceClient:
    def __init__(self, config: Config):
        self.base_url = config.ACHIEVEMENT_SERVICE_URL.rstrip("/")
        self.timeout = config.HTTP_TIMEOUT
        self.max_retries = config.HTTP_MAX_RETRIES
        self._client = None

    @property
    def client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=self.timeout)
        return self._client

    def _auth_headers(self, access_token: str) -> dict:
        return {"Authorization": f"Bearer {access_token}"}

    def get_my_achievements(self, access_token: str) -> list[dict]:
        """Get achievements for current user from Achievement Service."""
        retrying = Retrying(
            wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
            stop=stop_after_attempt(self.max_retries),
            retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
            reraise=True,
        )
        return retrying(self._get_my_achievements, access_token)

    def _get_my_achievements(self, access_token: str) -> list[dict]:
        try:
            response = self.client.get(
                f"{self.base_url}/api/achievements/me",
                headers=self._auth_headers(access_token),
            )
            response.raise_for_status()
            data = response.json()
            achievements = data.get("data", [])
            if not isinstance(achievements, list) or not all(
                isinstance(achievement, dict) for achievement in achievements
            ):
                raise TypeError("Achievement service returned an invalid data payload")
            return achievements
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise ValueError("Invalid or expired token")
            raise

    def close(self):
        if self._client:
            self._client.close()
            self._client = None