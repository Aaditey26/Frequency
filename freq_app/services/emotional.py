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
        """Convert emotional profile to Frequency VirtualPerson format (legacy dict format).

        This is used ONLY for the simulation, never exposed to other users.
        """
        result = {}

        if profile.big_five:
            bf = profile.big_five
            # Convert 0-1 float to 0-10 int
            result["personality"] = {
                "openness": int(round(bf.get("openness", 0.5) * 10)),
                "conscientiousness": int(round(bf.get("conscientiousness", 0.5) * 10)),
                "extraversion": int(round(bf.get("extraversion", 0.5) * 10)),
                "agreeableness": int(round(bf.get("agreeableness", 0.5) * 10)),
                "neuroticism": int(round(bf.get("neuroticism", 0.5) * 10)),
            }

        if profile.attachment:
            att = profile.attachment
            # Determine dominant attachment style
            max_style = max(att.items(), key=lambda x: x[1])[0] if att else "secure"
            style_map = {
                "secure": "secure",
                "anxious": "anxious",
                "avoidant": "avoidant",
                "disorganized": "mixed",
            }
            result["attachment"] = {
                "secure": att.get("secure", 0.5),
                "anxious": att.get("anxious", 0.2),
                "avoidant": att.get("avoidant", 0.2),
                "disorganized": att.get("disorganized", 0.1),
            }

        if profile.conflict_style:
            cs = profile.conflict_style
            # Determine dominant conflict style
            max_style = max(cs.items(), key=lambda x: x[1])[0] if cs else "talk_it_out"
            style_map = {
                "pursue": "talk_it_out",
                "withdraw": "avoid",
                "escalate": "escalate",
                "need_space_first": "need_space_first",
                "check_in_gently": "talk_it_out",
            }
            result["conflict_style"] = {
                "pursue": cs.get("pursue", 0.3),
                "withdraw": cs.get("withdraw", 0.3),
                "escalate": cs.get("escalate", 0.2),
                "need_space_first": cs.get("need_space_first", 0.3),
                "check_in_gently": cs.get("check_in_gently", 0.3),
            }

        if profile.social_energy:
            se = profile.social_energy
            # Convert 0-1 float to 1-10 int
            result["social_energy"] = {
                "recharges_alone": max(1, int(round(se.get("recharges_alone", 0.5) * 10))),
                "recharges_with_others": max(1, int(round(se.get("recharges_with_others", 0.5) * 10))),
                "group_comfort": max(1, int(round(se.get("group_comfort", 0.5) * 10))),
                "one_on_one_preference": max(1, int(round(se.get("one_on_one_preference", 0.5) * 10))),
            }

        # Easy situations - convert list of strings to dict with default rating 5
        if profile.easy_situations:
            result["easy_situations"] = {
                situation: 5 for situation in profile.easy_situations
            }

        # Hard situations - convert list of {situation, trait_rating, what_helps} to dict
        if profile.hard_situations:
            result["hard_situations"] = {
                item.get("situation"): item.get("trait_rating", 5)
                for item in profile.hard_situations
                if item.get("situation")
            }

            # What helps - extract from hard_situations
            what_helps_dict = {}
            for item in profile.hard_situations:
                action = item.get("what_helps")
                rating = item.get("trait_rating", 5)
                if action:
                    # Use the highest rating if same action appears multiple times
                    what_helps_dict[action] = max(what_helps_dict.get(action, 0), rating)
            if what_helps_dict:
                result["what_helps"] = what_helps_dict

        return result

    def profile_to_frequency_emotional_profile(self, profile: EmotionalProfile):
        """Convert database EmotionalProfile to Frequency EmotionalProfile model."""
        from frequency.emotional.models import (
            EmotionalProfile as FreqEmotionalProfile,
            PersonalityProfile,
            SocialEnergy,
            AttachmentStyle,
            ConflictStyle,
            SituationRating,
            WhatHelpsRating,
        )

        # Convert Big Five (0-1 float -> 0-10 int)
        big_five = profile.big_five or {}
        personality = PersonalityProfile(
            openness=int(round(big_five.get("openness", 0.5) * 10)),
            conscientiousness=int(round(big_five.get("conscientiousness", 0.5) * 10)),
            extraversion=int(round(big_five.get("extraversion", 0.5) * 10)),
            agreeableness=int(round(big_five.get("agreeableness", 0.5) * 10)),
            neuroticism=int(round(big_five.get("neuroticism", 0.5) * 10)),
        )

        # Convert attachment (determine dominant style)
        attachment = profile.attachment or {}
        if attachment:
            dominant = max(attachment.items(), key=lambda x: x[1])[0]
            style_map = {
                "secure": AttachmentStyle.SECURE,
                "anxious": AttachmentStyle.ANXIOUS,
                "avoidant": AttachmentStyle.AVOIDANT,
                "disorganized": AttachmentStyle.MIXED,
            }
            attachment_style = style_map.get(dominant, AttachmentStyle.SECURE)
        else:
            attachment_style = AttachmentStyle.SECURE
        personality.attachment_style = attachment_style

        # Convert conflict style (determine dominant style)
        conflict = profile.conflict_style or {}
        if conflict:
            dominant = max(conflict.items(), key=lambda x: x[1])[0]
            style_map = {
                "pursue": ConflictStyle.TALK_IT_OUT,
                "withdraw": ConflictStyle.AVOID,
                "escalate": ConflictStyle.ESCALATE,
                "need_space_first": ConflictStyle.NEED_SPACE_FIRST,
                "check_in_gently": ConflictStyle.TALK_IT_OUT,
            }
            conflict_style = style_map.get(dominant, ConflictStyle.TALK_IT_OUT)
        else:
            conflict_style = ConflictStyle.TALK_IT_OUT
        personality.conflict_style = conflict_style

        # Convert social energy (0-1 float -> 1-10 int)
        se = profile.social_energy or {}
        social_energy = SocialEnergy(
            time_with_people_feels_good=max(1, int(round(se.get("recharges_with_others", 0.5) * 10))),
            alone_time_needed=max(1, int(round(se.get("recharges_alone", 0.5) * 10))),
            meet_frequency=max(1, int(round(se.get("group_comfort", 0.5) * 10))),
        )

        # Convert easy situations
        easy_situations = []
        if profile.easy_situations:
            for s in profile.easy_situations:
                easy_situations.append(SituationRating(situation=s, rating=5))

        # Convert hard situations and what_helps
        hard_situations = []
        what_helps = []
        if profile.hard_situations:
            for item in profile.hard_situations:
                situation = item.get("situation")
                trait_rating = item.get("trait_rating", 5)
                what_helps_action = item.get("what_helps")
                if situation:
                    hard_situations.append(SituationRating(situation=situation, rating=trait_rating))
                if what_helps_action:
                    what_helps.append(WhatHelpsRating(action=what_helps_action, rating=trait_rating))

        return FreqEmotionalProfile(
            user_id=str(profile.user_id),
            personality=personality,
            social_energy=social_energy,
            easy_situations=easy_situations,
            hard_situations=hard_situations,
            what_helps=what_helps,
        )