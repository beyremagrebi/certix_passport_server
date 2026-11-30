import httpx
from tenacity import (
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.config import Config


class UserServiceClient:
    def __init__(self, config: Config):
        self.base_url = config.USER_SERVICE_URL.rstrip("/")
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

    def get_me(self, access_token: str) -> dict | None:
        """Get current user profile from User Service."""
        retrying = Retrying(
            wait=wait_exponential(multiplier=0.5, min=0.5, max=2),
            stop=stop_after_attempt(self.max_retries),
            retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
            reraise=True,
        )
        return retrying(self._get_me, access_token)

    def _get_me(self, access_token: str) -> dict | None:
        try:
            response = self.client.get(
                f"{self.base_url}/me",
                headers=self._auth_headers(access_token),
            )
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            return data.get("data")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                raise ValueError("Invalid or expired token")
            raise
        except (httpx.TimeoutException, httpx.ConnectError):
            raise  # Let tenacity handle retry

    def close(self):
        if self._client:
            self._client.close()
            self._client = None