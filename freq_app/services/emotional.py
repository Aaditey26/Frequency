"""Emotional profile service (private data)."""
import hashlib
import json
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.emotional import EmotionalProfile
from freq_app.schemas.emotional import (
    EmotionalProfileCreate, EmotionalProfileUpdate,
    BigFive, AttachmentStyle, ConflictStyle, SocialEnergy, SituationDetail
)


class EmotionalProfileService:
    """Handle emotional profile CRUD and hash computation.

    IMPORTANT: This data is PRIVATE and never exposed to other users.
    Only used for the matching simulation.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    def _compute_input_hash(self, data: dict) -> str:
        """Compute deterministic hash of emotional profile inputs."""
        # Create canonical representation
        canonical = {}

        # Big Five
        if data.get("big_five"):
            bf = data["big_five"]
            canonical["big_five"] = {
                "openness": round(bf.get("openness", 0), 3),
                "conscientiousness": round(bf.get("conscientiousness", 0), 3),
                "extraversion": round(bf.get("extraversion", 0), 3),
                "agreeableness": round(bf.get("agreeableness", 0), 3),
                "neuroticism": round(bf.get("neuroticism", 0), 3),
            }

        # Attachment
        if data.get("attachment"):
            att = data["attachment"]
            canonical["attachment"] = {
                "secure": round(att.get("secure", 0), 3),
                "anxious": round(att.get("anxious", 0), 3),
                "avoidant": round(att.get("avoidant", 0), 3),
                "disorganized": round(att.get("disorganized", 0), 3),
            }

        # Conflict style
        if data.get("conflict_style"):
            cs = data["conflict_style"]
            canonical["conflict_style"] = {
                "pursue": round(cs.get("pursue", 0), 3),
                "withdraw": round(cs.get("withdraw", 0), 3),
                "escalate": round(cs.get("escalate", 0), 3),
                "need_space_first": round(cs.get("need_space_first", 0), 3),
                "check_in_gently": round(cs.get("check_in_gently", 0), 3),
            }

        # Social energy
        if data.get("social_energy"):
            se = data["social_energy"]
            canonical["social_energy"] = {
                "recharges_alone": round(se.get("recharges_alone", 0), 3),
                "recharges_with_others": round(se.get("recharges_with_others", 0), 3),
                "group_comfort": round(se.get("group_comfort", 0), 3),
                "one_on_one_preference": round(se.get("one_on_one_preference", 0), 3),
            }

        # Easy situations (sorted)
        if data.get("easy_situations"):
            canonical["easy_situations"] = sorted(data["easy_situations"])

        # Hard situations (sorted by situation text)
        if data.get("hard_situations"):
            canonical["hard_situations"] = sorted(
                [
                    {
                        "situation": h.get("situation", ""),
                        "trait_rating": h.get("trait_rating", 3),
                        "what_helps": h.get("what_helps", ""),
                    }
                    for h in data["hard_situations"]
                ],
                key=lambda x: x["situation"]
            )

        json_str = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(json_str.encode()).hexdigest()[:64]

    async def get_emotional_profile(self, user_id: str) -> Optional[EmotionalProfile]:
        """Get user's emotional profile (only for the owning user)."""
        result = await self.session.execute(
            select(EmotionalProfile).where(EmotionalProfile.user_id == UUID(user_id))
        )
        return result.scalar_one_or_none()

    async def create_emotional_profile(self, profile_create: EmotionalProfileCreate) -> EmotionalProfile:
        """Create a new emotional profile."""
        existing = await self.get_emotional_profile(str(profile_create.user_id))
        if existing:
            raise ValueError("Emotional profile already exists for this user")

        profile_dict = profile_create.model_dump(exclude={"user_id", "input_hash"})
        input_hash = self._compute_input_hash(profile_dict)

        profile = EmotionalProfile(
            user_id=UUID(profile_create.user_id),
            input_hash=input_hash,
        )

        # Set each field
        if profile_dict.get("big_five"):
            profile.big_five = profile_dict["big_five"]
        if profile_dict.get("attachment"):
            profile.attachment = profile_dict["attachment"]
        if profile_dict.get("conflict_style"):
            profile.conflict_style = profile_dict["conflict_style"]
        if profile_dict.get("social_energy"):
            profile.social_energy = profile_dict["social_energy"]
        if profile_dict.get("easy_situations"):
            profile.easy_situations = profile_dict["easy_situations"]
        if profile_dict.get("hard_situations"):
            profile.hard_situations = profile_dict["hard_situations"]

        self.session.add(profile)
        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def update_emotional_profile(self, user_id: str, profile_update: EmotionalProfileUpdate) -> Optional[EmotionalProfile]:
        """Update user's emotional profile."""
        profile = await self.get_emotional_profile(user_id)
        if not profile:
            return None

        update_dict = profile_update.model_dump(exclude_unset=True, exclude={"input_hash"})

        # Get current data
        current_dict = {}
        if profile.big_five:
            current_dict["big_five"] = profile.big_five
        if profile.attachment:
            current_dict["attachment"] = profile.attachment
        if profile.conflict_style:
            current_dict["conflict_style"] = profile.conflict_style
        if profile.social_energy:
            current_dict["social_energy"] = profile.social_energy
        if profile.easy_situations:
            current_dict["easy_situations"] = profile.easy_situations
        if profile.hard_situations:
            current_dict["hard_situations"] = profile.hard_situations

        # Merge updates
        for key, value in update_dict.items():
            if value is not None:
                current_dict[key] = value

        # Compute new hash
        new_hash = self._compute_input_hash(current_dict)

        if new_hash == profile.input_hash:
            return profile  # No change

        # Update
        profile.input_hash = new_hash
        if update_dict.get("big_five") is not None:
            profile.big_five = update_dict["big_five"]
        if update_dict.get("attachment") is not None:
            profile.attachment = update_dict["attachment"]
        if update_dict.get("conflict_style") is not None:
            profile.conflict_style = update_dict["conflict_style"]
        if update_dict.get("social_energy") is not None:
            profile.social_energy = update_dict["social_energy"]
        if update_dict.get("easy_situations") is not None:
            profile.easy_situations = update_dict["easy_situations"]
        if update_dict.get("hard_situations") is not None:
            profile.hard_situations = update_dict["hard_situations"]

        await self.session.flush()
        await self.session.refresh(profile)
        return profile

    async def delete_emotional_profile(self, user_id: str) -> bool:
        """Delete user's emotional profile."""
        profile = await self.get_emotional_profile(user_id)
        if not profile:
            return False
        await self.session.delete(profile)
        await self.session.flush()
        return True

    def profile_to_frequency_dict(self, profile: EmotionalProfile) -> Dict[str, Any]:
        """Convert emotional profile to Frequency VirtualPerson format.

        This is used ONLY for the simulation, never exposed to other users.
        """
        result = {}

        if profile.big_five:
            bf = profile.big_five
            result["personality"] = {
                "openness": bf.get("openness", 0.5),
                "conscientiousness": bf.get("conscientiousness", 0.5),
                "extraversion": bf.get("extraversion", 0.5),
                "agreeableness": bf.get("agreeableness", 0.5),
                "neuroticism": bf.get("neuroticism", 0.5),
            }

        if profile.attachment:
            att = profile.attachment
            result["attachment"] = {
                "secure": att.get("secure", 0.5),
                "anxious": att.get("anxious", 0.2),
                "avoidant": att.get("avoidant", 0.2),
                "disorganized": att.get("disorganized", 0.1),
            }

        if profile.conflict_style:
            cs = profile.conflict_style
            result["conflict_style"] = {
                "pursue": cs.get("pursue", 0.3),
                "withdraw": cs.get("withdraw", 0.3),
                "escalate": cs.get("escalate", 0.2),
                "need_space_first": cs.get("need_space_first", 0.3),
                "check_in_gently": cs.get("check_in_gently", 0.3),
            }

        if profile.social_energy:
            se = profile.social_energy
            result["social_energy"] = {
                "recharges_alone": se.get("recharges_alone", 0.5),
                "recharges_with_others": se.get("recharges_with_others", 0.5),
                "group_comfort": se.get("group_comfort", 0.5),
                "one_on_one_preference": se.get("one_on_one_preference", 0.5),
            }

        # Easy situations
        if profile.easy_situations:
            result["easy_situations"] = profile.easy_situations

        # Hard situations with trait ratings and what helps
        if profile.hard_situations:
            result["hard_situations"] = profile.hard_situations

        return result