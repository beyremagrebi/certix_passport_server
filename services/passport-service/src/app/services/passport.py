from datetime import datetime

import httpx

from app.clients import AchievementServiceClient, UserServiceClient
from app.schemas.passport import (
    ItemSource,
    ItemStatus,
    PassportItem,
    PassportProfile,
    PassportResponse,
    Visibility,
)


class PassportService:
    def __init__(self, config):
        self.user_client = UserServiceClient(config)
        self.achievement_client = AchievementServiceClient(config)

    def get_my_passport(self, access_token: str) -> PassportResponse:
        """
        Aggregate user profile and achievements into a passport view.
        Returns partial data if a dependency is unavailable.
        """
        errors = {}
        partial = False

        # 1. Get user profile from User Service
        profile_data = None
        try:
            profile_data = self.user_client.get_me(access_token)
        except ValueError as e:
            errors["profile"] = str(e)
            partial = True
        except httpx.RequestError as e:
            errors["profile"] = f"User service unavailable: {type(e).__name__}"
            partial = True
        except httpx.HTTPStatusError as e:
            if e.response.status_code < 500 and e.response.status_code != 429:
                raise
            errors["profile"] = f"User service unavailable: {type(e).__name__}"
            partial = True

        if profile_data is None and "profile" not in errors:
            raise LookupError("User not found")

        # 2. Get achievements from Achievement Service
        achievements = []
        try:
            achievements = self.achievement_client.get_my_achievements(access_token)
        except ValueError as e:
            errors["achievements"] = str(e)
            partial = True
        except httpx.RequestError as e:
            errors["achievements"] = f"Achievement service unavailable: {type(e).__name__}"
            partial = True
        except httpx.HTTPStatusError as e:
            if e.response.status_code < 500 and e.response.status_code != 429:
                raise
            errors["achievements"] = f"Achievement service unavailable: {type(e).__name__}"
            partial = True

        # 3. Build response
        profile = None
        if profile_data is not None:
            profile = PassportProfile(
                id=str(profile_data["id"]),
                email=profile_data.get("email"),
                first_name=profile_data.get("first_name"),
                last_name=profile_data.get("last_name"),
                role=profile_data.get("role"),
                study_program=profile_data.get("study_program"),
                level=profile_data.get("level"),
                linkedin_url=profile_data.get("linkedin_url"),
                github_url=profile_data.get("github_url"),
                profile_photo_ref=profile_data.get("profile_photo_ref"),
                public_slug=profile_data.get("public_slug"),
                public_link_active=profile_data.get("public_link_active", True),
            )

        items = []
        for ach in achievements:
            category = ach["category"]
            source = (
                ItemSource.MANUAL
                if ach.get("source") == ItemSource.MANUAL.value
                or category == ItemSource.MANUAL.value
                else ItemSource.ACHIEVEMENT
            )
            items.append(
                PassportItem(
                    id=str(ach["id"]),
                    category=category,
                    date=self._parse_date(
                        ach.get("date") or ach.get("earned_at") or ach.get("created_at")
                    ),
                    title=ach["title"],
                    status=ItemStatus(ach["status"]),
                    visibility=Visibility(ach["visibility"]),
                    source=source,
                    description=ach.get("description"),
                )
            )

        return PassportResponse(
            profile=profile,
            items=items,
            partial=partial,
            errors=errors,
        )

    def _parse_date(self, date_value: datetime | str | None) -> datetime:
        if isinstance(date_value, datetime):
            return date_value
        if not date_value:
            raise ValueError("Achievement date is missing")
        try:
            return datetime.fromisoformat(date_value)
        except ValueError as e:
            raise ValueError(f"Invalid achievement date: {date_value}") from e

    def close(self):
        self.user_client.close()
        self.achievement_client.close()