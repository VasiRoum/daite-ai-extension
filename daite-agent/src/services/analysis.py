"""Analysis services for conversation patterns, profile consistency, and conversation stages."""

import json
import logging
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile

logger = logging.getLogger(__name__)


class AnalysisService:
    """Service for analyzing conversations, profiles, and patterns."""

    async def analyze_conversation_patterns(
        self, session: AsyncSession, conversation_id: str
    ) -> dict[str, Any]:
        """
        Analyze conversation for automated responses and inconsistencies.

        Args:
            session: Database session
            conversation_id: Conversation to analyze

        Returns:
            Dictionary with:
                - automated_responses_detected: Boolean
                - message_count: Total messages analyzed
                - flags: List of detected concerns
        """
        # Fetch messages
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.asc())
        )
        result = await session.execute(stmt)
        messages = result.scalars().all()

        message_count = len(messages)
        flags = []

        # Check for automated responses
        if message_count < 3:
            return {
                "automated_responses_detected": False,
                "message_count": message_count,
                "flags": [],
            }

        # Detect patterns
        generic_responses = [
            "hi",
            "hello",
            "hey",
            "how are you",
            "nice to meet you",
            "hi beautiful",
            "hi handsome",
        ]

        # Check for too many generic responses
        generic_count = sum(
            1
            for msg in messages
            if msg.content.lower().strip() in generic_responses
        )

        if generic_count > message_count * 0.5:
            flags.append("high_generic_response_rate")

        # Check for copy-paste patterns (identical messages)
        message_texts = [msg.content for msg in messages]
        unique_messages = set(message_texts)

        if len(unique_messages) < len(message_texts) * 0.7:
            flags.append("repetitive_messages")

        # Check message timing (too fast responses suggest bot)
        if message_count >= 2:
            rapid_responses = 0
            for i in range(1, len(messages)):
                time_diff = (
                    messages[i].sent_at - messages[i - 1].sent_at
                ).total_seconds()
                if time_diff < 2:  # Less than 2 seconds between messages
                    rapid_responses += 1

            if rapid_responses > message_count * 0.3:
                flags.append("rapid_response_pattern")

        automated_detected = len(flags) >= 2

        return {
            "automated_responses_detected": automated_detected,
            "message_count": message_count,
            "flags": flags,
        }

    async def analyze_profile_consistency(
        self, session: AsyncSession, profile_id: str, conversation_id: str
    ) -> dict[str, Any]:
        """
        Analyze profile for internal consistency.

        Checks if bio matches conversation content, interests align, etc.

        Args:
            session: Database session
            profile_id: Profile to analyze
            conversation_id: Conversation context

        Returns:
            Dictionary with:
                - consistency_score: 0-100 score
                - inconsistencies_found: List of inconsistencies
        """
        # Fetch profile
        profile_stmt = select(Profile).where(Profile.id == profile_id)
        profile_result = await session.execute(profile_stmt)
        profile = profile_result.scalar_one_or_none()

        if not profile:
            return {"consistency_score": 0.0, "inconsistencies_found": ["profile_not_found"]}

        # Fetch messages from this user
        msg_stmt = (
            select(Message)
            .join(Conversation)
            .where(
                Message.conversation_id == conversation_id,
                Message.sender_id == profile.user_id,
            )
        )
        msg_result = await session.execute(msg_stmt)
        messages = msg_result.scalars().all()

        inconsistencies = []
        score = 100.0

        # Parse interests from profile
        interests = []
        if profile.interests:
            try:
                interests = json.loads(profile.interests)
            except json.JSONDecodeError:
                interests = []

        # Check if messages mention interests
        if messages and interests:
            messages_text = " ".join([msg.content.lower() for msg in messages])
            interests_mentioned = sum(
                1 for interest in interests if interest.lower() in messages_text
            )

            # If bio has interests but they're never mentioned, flag it
            if len(interests) > 0 and interests_mentioned == 0:
                inconsistencies.append("interests_not_mentioned_in_conversation")
                score -= 15

        # Check bio consistency with conversation
        if profile.bio and messages:
            bio_lower = profile.bio.lower()
            messages_text = " ".join([msg.content.lower() for msg in messages])

            # Extract key topics from bio
            bio_topics = set(re.findall(r"\b\w{4,}\b", bio_lower))
            message_topics = set(re.findall(r"\b\w{4,}\b", messages_text))

            # Check for overlap
            overlap = bio_topics.intersection(message_topics)
            if len(bio_topics) > 3 and len(overlap) < len(bio_topics) * 0.2:
                inconsistencies.append("bio_topics_not_in_conversation")
                score -= 10

        # Very short bio or no bio
        if not profile.bio or len(profile.bio) < 20:
            inconsistencies.append("minimal_bio")
            score -= 10

        # No interests listed
        if not interests:
            inconsistencies.append("no_interests")
            score -= 10

        return {
            "consistency_score": max(0.0, score),
            "inconsistencies_found": inconsistencies,
        }

    def calculate_three_tier_classification(
        self, confidence_score: float
    ) -> str:
        """
        Map confidence score to three-tier classification.

        Args:
            confidence_score: Confidence score (0-100)

        Returns:
            Tier classification string
        """
        if confidence_score < 70:
            return "insufficient_data"
        elif confidence_score < 85:
            return "some_concerns"
        else:
            return "high_confidence_concerns"

    async def extract_interests_from_conversation(
        self, session: AsyncSession, conversation_id: str
    ) -> list[str]:
        """
        Extract interests and activity preferences from conversation.

        Analyzes conversation messages to identify interests that can be used
        for location suggestions (e.g., "coffee", "music", "hiking").

        Args:
            session: Database session
            conversation_id: Conversation to analyze

        Returns:
            List of detected interests/keywords
        """
        # Fetch messages
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.asc())
        )
        result = await session.execute(stmt)
        messages = result.scalars().all()

        if not messages:
            return []

        # Combine all message content
        messages_text = " ".join([msg.content.lower() for msg in messages])

        # Interest keywords to look for
        interest_keywords = {
            "coffee": ["coffee", "cafe", "espresso", "latte", "cappuccino"],
            "music": ["music", "concert", "band", "live music", "acoustic"],
            "food": ["food", "restaurant", "dinner", "lunch", "breakfast", "eat"],
            "drinks": ["drink", "drinks", "bar", "beer", "wine", "cocktail"],
            "active": ["hike", "hiking", "bike", "biking", "run", "running", "gym", "exercise", "active"],
            "outdoor": ["outdoor", "park", "nature", "walk", "walking"],
            "movie": ["movie", "film", "cinema"],
            "art": ["art", "gallery", "museum", "exhibit"],
            "game": ["game", "games", "bowling", "arcade"],
        }

        # Extract matched interests
        detected_interests = []
        for interest, keywords in interest_keywords.items():
            if any(keyword in messages_text for keyword in keywords):
                detected_interests.append(interest)

        logger.info(f"Extracted interests: {detected_interests}")
        return detected_interests

    def calculate_venue_relevance(
        self,
        venue: dict[str, Any],
        interests: list[str],
        distance_meters: int,
    ) -> tuple[float, str]:
        """
        Calculate relevance score for a venue based on conversation interests.

        Args:
            venue: Venue data dictionary
            interests: List of conversation interests
            distance_meters: Distance from user in meters

        Returns:
            Tuple of (relevance_score, explanation)
        """
        score = 50.0  # Base score

        # Adjust for rating
        rating = venue.get("rating")
        if rating:
            # Rating contributes up to 20 points (4.0+ rating gets full 20)
            score += min(20, (rating - 2.0) * 10)

        # Adjust for distance (closer is better)
        # Within 1km: +15, 1-2km: +10, 2-3km: +5, 3km+: 0
        if distance_meters < 1000:
            score += 15
        elif distance_meters < 2000:
            score += 10
        elif distance_meters < 3000:
            score += 5

        # Adjust for price level (moderate price gets bonus)
        price_level = venue.get("price_level")
        if price_level == 2:  # $$ - ideal for first dates
            score += 5
        elif price_level in [1, 3]:  # $ or $$$ - acceptable
            score += 2

        # Check if venue types match interests
        venue_types = venue.get("types", [])
        matched_interests = []

        interest_type_mapping = {
            "coffee": ["cafe", "coffee_shop"],
            "music": ["night_club", "bar", "music_venue"],
            "food": ["restaurant"],
            "drinks": ["bar"],
            "active": ["gym", "park"],
            "outdoor": ["park"],
            "movie": ["movie_theater"],
            "art": ["art_gallery", "museum"],
            "game": ["bowling_alley", "amusement_park"],
        }

        for interest in interests:
            if interest in interest_type_mapping:
                expected_types = interest_type_mapping[interest]
                if any(vtype in venue_types for vtype in expected_types):
                    matched_interests.append(interest)
                    score += 10  # +10 per matched interest

        # Build explanation
        explanation_parts = []
        if matched_interests:
            explanation_parts.append(f"Matches interests: {', '.join(matched_interests)}")
        if rating and rating >= 4.0:
            explanation_parts.append(f"Highly rated ({rating}/5.0)")
        if distance_meters < 1000:
            explanation_parts.append("Very close by")

        if not explanation_parts:
            explanation_parts.append("Popular venue in the area")

        explanation = "; ".join(explanation_parts)

        # Cap score at 100
        final_score = min(100.0, score)

        return (final_score, explanation)

    async def detect_conversation_stage(
        self, session: AsyncSession, conversation_id: str
    ) -> str:
        """
        Detect current stage of conversation.

        Args:
            session: Database session
            conversation_id: Conversation to analyze

        Returns:
            Stage: 'initial', 'mid', 'stalled', or 'transition'
        """
        # Fetch conversation and messages
        conv_stmt = select(Conversation).where(Conversation.id == conversation_id)
        conv_result = await session.execute(conv_stmt)
        conversation = conv_result.scalar_one_or_none()

        if not conversation:
            return "initial"

        msg_stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.desc())
        )
        msg_result = await session.execute(msg_stmt)
        messages = list(msg_result.scalars().all())

        message_count = len(messages)

        # Initial stage: < 5 messages
        if message_count < 5:
            return "initial"

        # Stalled: No messages in last 24 hours
        if conversation.last_message_at:
            from datetime import datetime, timedelta

            if datetime.utcnow() - conversation.last_message_at > timedelta(hours=24):
                return "stalled"

        # Transition: Messages mention "meet", "date", "plans", etc.
        recent_messages = messages[:5]  # Last 5 messages
        messages_text = " ".join([msg.content.lower() for msg in recent_messages])

        transition_keywords = [
            "meet",
            "date",
            "coffee",
            "dinner",
            "lunch",
            "weekend",
            "plans",
            "together",
        ]

        if any(keyword in messages_text for keyword in transition_keywords):
            return "transition"

        # Mid conversation (default)
        return "mid"


# Singleton instance
_analysis_service: AnalysisService | None = None


def get_analysis_service() -> AnalysisService:
    """
    Get singleton instance of AnalysisService.

    Returns:
        AnalysisService instance
    """
    global _analysis_service
    if _analysis_service is None:
        _analysis_service = AnalysisService()
    return _analysis_service
