"""Preference service."""
from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.preference import Preference
from freq_app.schemas.preference import PreferenceCreate, PreferenceUpdate


class PreferenceService:
    """Handle matching preferences CRUD."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_preferences(self, user_id: str) -> Optional[Preference]:
        """Get user's preferences."""
        result = await self.session.execute(
            select(Preference).where(Preference.user_id == (user_id if isinstance(user_id, UUID) else UUID(user_id)))
        )
        return result.scalar_one_or_none()

    async def create_preferences(self, pref_create: PreferenceCreate) -> Preference:
        """Create preferences for a user."""
        existing = await self.get_preferences(str(pref_create.user_id))
        if existing:
            raise ValueError("Preferences already exist for this user")

        pref = Preference(
            user_id=pref_create.user_id,
            min_age=pref_create.min_age,
            max_age=pref_create.max_age,
            genders_of_interest=pref_create.genders_of_interest,
            cities_of_interest=pref_create.cities_of_interest,
            max_distance_km=pref_create.max_distance_km,
        )
        self.session.add(pref)
        await self.session.flush()
        await self.session.refresh(pref)
        return pref

    async def update_preferences(self, user_id: str, pref_update: PreferenceUpdate) -> Optional[Preference]:
        """Update user's preferences."""
        pref = await self.get_preferences(user_id)
        if not pref:
            return None

        update_data = pref_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(pref, key, value)

        await self.session.flush()
        await self.session.refresh(pref)
        return pref

    async def delete_preferences(self, user_id: str) -> bool:
        """Delete user's preferences."""
        pref = await self.get_preferences(user_id)
        if not pref:
            return False
        await self.session.delete(pref)
        await self.session.flush()
        return True

    def user_matches_preferences(self, user, preferences: Preference) -> bool:
        """Check if a user matches the given preferences."""
        # Age check
        if user.age < preferences.min_age or user.age > preferences.max_age:
            return False

        # Gender check
        genders = preferences.genders_of_interest
        if "everyone" not in genders:
            if user.gender not in genders:
                return False

        # City check (if specified)
        cities = preferences.cities_of_interest
        if cities and user.city not in cities:
            return False

        return True