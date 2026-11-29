"""Profile (taste) service."""
import hashlib
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.profile import Profile
from freq_app.schemas.profile import ProfileCreate, ProfileUpdate, TasteDimension


class ProfileService:
    """Handle taste profile CRUD and hash computation."""

    # The 10 taste dimensions in order
    TASTE_DIMENSIONS = [
        "music", "movies", "books", "tv_shows", "podcasts",
        "games", "food", "travel", "hobbies", "values"
    ]

    def __init__(self, session: AsyncSession):
        self.session = session

    def _compute_input_hash(self, profile_data: dict) -> str:
        """Compute deterministic hash of profile inputs for cache invalidation."""
        # Create a canonical representation
        canonical = {}
        for dim in self.TASTE_DIMENSIONS:
            dim_data = profile_data.get(dim)
            if dim_data:
                # Sort items and weights for consistency
                items = sorted(dim_data.get("items", []))
                weights = {k: dim_data.get("weights", {}).get(k, 3) for k in items}
                canonical[dim] = {"items": items, "weights": weights}

        # Hash the canonical JSON
        json_str = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(json_str.encode()).hexdigest()[:64]

    async def get_profile(self, user_id: str | UUID) -> Optional[Profile]:
        """Get user's profile."""
        uid = user_id if isinstance(user_id, UUID) else UUID(user_id)
        result = await self.session.execute(
            select(Profile).where(Profile.user_id == uid)
        )
        return result.scalar_one_or_none()

    async def create_profile(self, profile_create: ProfileCreate) -> Profile:
        """Create a new profile."""
        # Check if profile already exists
        existing = await self.get_profile(str(profile_create.user_id))
        if existing:
            raise ValueError("Profile already exists for this user")

        # Convert to dict for hash computation
        profile_dict = profile_create.model_dump(exclude={"user_id", "input_hash"})
        input_hash = self._compute_input_hash(profile_dict)

        # Create profile
        profile = Profile(
            user_id=UUID(profile_create.user_id),
            input_hash=input_hash,
            first_name=profile_dict.get("first_name"),
            bio=profile_dict.get("bio"),
        )

        # Set each dimension
        for dim in self.TASTE_DIMENSIONS:
            dim_data = profile_dict.get(dim)
            if dim_data:
                setattr(profile, dim, dim_data)

        self.session.add(profile)
        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def update_profile(self, user_id: str, profile_update: ProfileUpdate) -> Optional[Profile]:
        """Update user's profile."""
        profile = await self.get_profile(user_id)
        if not profile:
            return None

        # Convert to dict for hash computation
        update_dict = profile_update.model_dump(exclude_unset=True, exclude={"input_hash"})

        # Get current profile data
        current_dict = {}
        for dim in self.TASTE_DIMENSIONS:
            val = getattr(profile, dim)
            if val:
                current_dict[dim] = val

        # Merge updates - separate first_name and bio from taste dimensions
        taste_updates = {}
        for key, value in update_dict.items():
            if key in self.TASTE_DIMENSIONS:
                taste_updates[key] = value
            elif value is not None:
                setattr(profile, key, value)

        # Merge taste updates
        for dim, value in taste_updates.items():
            if value is not None:
                current_dict[dim] = value

        # Compute new hash (only from taste dimensions)
        new_hash = self._compute_input_hash(current_dict)

        # Check if actually changed
        if new_hash == profile.input_hash:
            # Still need to flush for first_name/bio changes
            await self.session.flush()
            await self.session.refresh(profile)
            return profile

        # Update profile
        profile.input_hash = new_hash
        for dim, value in taste_updates.items():
            if value is not None:
                setattr(profile, dim, value)

        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def delete_profile(self, user_id: str) -> bool:
        """Delete user's profile."""
        profile = await self.get_profile(user_id)
        if not profile:
            return False
        await self.session.delete(profile)
        await self.session.flush()
        return True

    def profile_to_frequency_dict(self, profile: Profile) -> Dict[str, Dict[str, float]]:
        """Convert profile to Frequency format: {category: {item: affinity}}."""
        result = {}
        for dim in self.TASTE_DIMENSIONS:
            dim_data = getattr(profile, dim)
            if dim_data and dim_data.get("items"):
                # Convert TasteDimension to frequency format
                items = dim_data.get("items", [])
                weights = dim_data.get("weights", {})
                affinity_dict = {}
                for item in items:
                    weight = weights.get(item, 3)
                    affinity = max(0.1, min(1.0, weight * 0.2))
                    affinity_dict[item] = affinity
                if affinity_dict:
                    result[dim] = affinity_dict
        return result

    def profile_to_frequency_userprofile(self, profile: Profile) -> "UserProfile":
        """Convert database Profile to Frequency UserProfile model."""
        from frequency.models import UserProfile, InterestItem, AffinityLevel

        # Map our 10 dimensions to Frequency interest categories
        # We'll use InterestItem for all dimensions since they're general interests
        freq_profile = UserProfile(
            user_id=str(profile.user_id),
            display_name=profile.user.first_name if profile.user else "User",
        )

        for dim in self.TASTE_DIMENSIONS:
            dim_data = getattr(profile, dim)
            if dim_data and dim_data.get("items"):
                items = dim_data.get("items", [])
                weights = dim_data.get("weights", {})
                for item in items:
                    weight = weights.get(item, 3)
                    # Map weight 1-5 to AffinityLevel
                    if weight >= 5:
                        affinity = AffinityLevel.OBSESSED
                    elif weight >= 4:
                        affinity = AffinityLevel.ENTHUSIAST
                    elif weight >= 3:
                        affinity = AffinityLevel.REGULAR
                    else:
                        affinity = AffinityLevel.CASUAL

                    interest = InterestItem(
                        name=item,
                        category=dim,
                        affinity=affinity,
                        affinity_weight=weight / 5.0,  # Normalize to 0-1
                    )
                    freq_profile.interests.append(interest)

        return freq_profile