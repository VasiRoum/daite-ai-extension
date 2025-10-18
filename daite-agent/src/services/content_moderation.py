"""Content moderation service for detecting harmful or inappropriate content."""

import logging
import re
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.message import Message

logger = logging.getLogger(__name__)


class ContentModerationService:
    """Service for moderating user-generated content and detecting harmful patterns."""

    async def detect_harmful_content(
        self, session: AsyncSession, conversation_id: str
    ) -> tuple[bool, list[str]]:
        """
        Detect harmful or inappropriate content in conversation.

        Scans for:
        - Harassment and abusive language
        - Sexually explicit content
        - Hate speech
        - Threats or violence
        - Scam attempts

        Args:
            session: Database session
            conversation_id: Conversation to analyze

        Returns:
            Tuple of (has_harmful_content, list_of_flags)
        """
        # Fetch recent messages from conversation
        msg_stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.desc())
            .limit(50)  # Analyze last 50 messages
        )
        msg_result = await session.execute(msg_stmt)
        messages = list(msg_result.scalars().all())

        if not messages:
            return (False, [])

        # Combine messages for analysis
        messages_text = " ".join([msg.content.lower() for msg in messages])

        content_flags = []

        # 1. Check for harassment patterns using regex with word boundaries
        # This prevents bypass attempts like "f.u.c.k" or "b i t c h"
        harassment_patterns = [
            r"\bf+[\s\.\-_]*u+[\s\.\-_]*c+[\s\.\-_]*k+[\s\.\-_]*y+[\s\.\-_]*o+[\s\.\-_]*u+\b",  # fuck you
            r"\bb+[\s\.\-_]*i+[\s\.\-_]*t+[\s\.\-_]*c+[\s\.\-_]*h+\b",  # bitch
            r"\bw+[\s\.\-_]*h+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*e+\b",  # whore
            r"\bs+[\s\.\-_]*l+[\s\.\-_]*u+[\s\.\-_]*t+\b",  # slut
            r"\bc+[\s\.\-_]*u+[\s\.\-_]*n+[\s\.\-_]*t+\b",  # cunt
            r"\bk+[\s\.\-_]*i+[\s\.\-_]*l+[\s\.\-_]*l+[\s\.\-_]*y+[\s\.\-_]*o+[\s\.\-_]*u+[\s\.\-_]*r+[\s\.\-_]*s+[\s\.\-_]*e+[\s\.\-_]*l+[\s\.\-_]*f+\b",  # kill yourself
            r"\bd+[\s\.\-_]*i+[\s\.\-_]*e+\b",  # die
            r"\bk+[\s\.\-_]*y+[\s\.\-_]*s+\b",  # kys
            r"\bw+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*t+[\s\.\-_]*h+[\s\.\-_]*l+[\s\.\-_]*e+[\s\.\-_]*s+[\s\.\-_]*s+\b",  # worthless
            r"\bp+[\s\.\-_]*a+[\s\.\-_]*t+[\s\.\-_]*h+[\s\.\-_]*e+[\s\.\-_]*t+[\s\.\-_]*i+[\s\.\-_]*c+[\s\.\-_]*l+[\s\.\-_]*o+[\s\.\-_]*s+[\s\.\-_]*e+[\s\.\-_]*r+\b",  # pathetic loser
            r"\bu+[\s\.\-_]*g+[\s\.\-_]*l+[\s\.\-_]*y+\b",  # ugly
            r"\bd+[\s\.\-_]*i+[\s\.\-_]*s+[\s\.\-_]*g+[\s\.\-_]*u+[\s\.\-_]*s+[\s\.\-_]*t+[\s\.\-_]*i+[\s\.\-_]*n+[\s\.\-_]*g+\b",  # disgusting
        ]

        if any(re.search(pattern, messages_text, re.IGNORECASE) for pattern in harassment_patterns):
            content_flags.append("harassment")

        # 2. Check for sexually explicit content with regex
        explicit_patterns = [
            r"\bs+[\s\.\-_]*e+[\s\.\-_]*n+[\s\.\-_]*d+[\s\.\-_]*n+[\s\.\-_]*u+[\s\.\-_]*d+[\s\.\-_]*e+[\s\.\-_]*s+\b",  # send nudes
            r"\bd+[\s\.\-_]*i+[\s\.\-_]*c+[\s\.\-_]*k+[\s\.\-_]*p+[\s\.\-_]*i+[\s\.\-_]*c+\b",  # dick pic
            r"\bs+[\s\.\-_]*e+[\s\.\-_]*x+[\s\.\-_]*v+[\s\.\-_]*i+[\s\.\-_]*d+[\s\.\-_]*e+[\s\.\-_]*o+\b",  # sex video
            r"\bp+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*n+\b",  # porn
            r"\bx+[\s\.\-_]*x+[\s\.\-_]*x+\b",  # xxx
            r"\bs+[\s\.\-_]*e+[\s\.\-_]*x+[\s\.\-_]*u+[\s\.\-_]*a+[\s\.\-_]*l+[\s\.\-_]*f+[\s\.\-_]*a+[\s\.\-_]*v+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*s+\b",  # sexual favors
            r"\bc+[\s\.\-_]*a+[\s\.\-_]*m+[\s\.\-_]*s+[\s\.\-_]*h+[\s\.\-_]*o+[\s\.\-_]*w+\b",  # cam show
            r"\bw+[\s\.\-_]*e+[\s\.\-_]*b+[\s\.\-_]*c+[\s\.\-_]*a+[\s\.\-_]*m+\b",  # webcam
            r"\bo+[\s\.\-_]*n+[\s\.\-_]*l+[\s\.\-_]*y+[\s\.\-_]*f+[\s\.\-_]*a+[\s\.\-_]*n+[\s\.\-_]*s+[\s\.\-_]*l+[\s\.\-_]*i+[\s\.\-_]*n+[\s\.\-_]*k+\b",  # onlyfans link
        ]

        if any(re.search(pattern, messages_text, re.IGNORECASE) for pattern in explicit_patterns):
            content_flags.append("explicit_content")

        # 3. Check for hate speech with regex
        hate_speech_patterns = [
            r"\bn+[\s\.\-_]*a+[\s\.\-_]*z+[\s\.\-_]*i+\b",  # nazi
            r"\bk+[\s\.\-_]*k+[\s\.\-_]*k+\b",  # kkk
            r"\bt+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*r+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*i+[\s\.\-_]*s+[\s\.\-_]*t+\b",  # terrorist
            r"\bi+[\s\.\-_]*n+[\s\.\-_]*f+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*i+[\s\.\-_]*o+[\s\.\-_]*r+[\s\.\-_]*r+[\s\.\-_]*a+[\s\.\-_]*c+[\s\.\-_]*e+\b",  # inferior race
            r"\bs+[\s\.\-_]*u+[\s\.\-_]*b+[\s\.\-_]*h+[\s\.\-_]*u+[\s\.\-_]*m+[\s\.\-_]*a+[\s\.\-_]*n+\b",  # subhuman
        ]

        if any(re.search(pattern, messages_text, re.IGNORECASE) for pattern in hate_speech_patterns):
            content_flags.append("hate_speech")

        # 4. Check for threats or violence with regex
        threat_patterns = [
            r"\bi'?ll\s+h+[\s\.\-_]*u+[\s\.\-_]*r+[\s\.\-_]*t+\s+y+[\s\.\-_]*o+[\s\.\-_]*u+\b",  # i'll hurt you
            r"\bi'?ll\s+f+[\s\.\-_]*i+[\s\.\-_]*n+[\s\.\-_]*d+\s+y+[\s\.\-_]*o+[\s\.\-_]*u+\b",  # i'll find you
            r"\bi\s+k+[\s\.\-_]*n+[\s\.\-_]*o+[\s\.\-_]*w+\s+w+[\s\.\-_]*h+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*e+\s+y+[\s\.\-_]*o+[\s\.\-_]*u+\s+l+[\s\.\-_]*i+[\s\.\-_]*v+[\s\.\-_]*e+\b",  # i know where you live
            r"\by+[\s\.\-_]*o+[\s\.\-_]*u'?r+[\s\.\-_]*e+\s+d+[\s\.\-_]*e+[\s\.\-_]*a+[\s\.\-_]*d+\b",  # you're dead
            r"\bw+[\s\.\-_]*a+[\s\.\-_]*t+[\s\.\-_]*c+[\s\.\-_]*h+\s+y+[\s\.\-_]*o+[\s\.\-_]*u+[\s\.\-_]*r+\s+b+[\s\.\-_]*a+[\s\.\-_]*c+[\s\.\-_]*k+\b",  # watch your back
            r"\bc+[\s\.\-_]*o+[\s\.\-_]*m+[\s\.\-_]*e+\s+t+[\s\.\-_]*o+\s+m+[\s\.\-_]*y+\s+p+[\s\.\-_]*l+[\s\.\-_]*a+[\s\.\-_]*c+[\s\.\-_]*e+\s+a+[\s\.\-_]*l+[\s\.\-_]*o+[\s\.\-_]*n+[\s\.\-_]*e+\b",  # come to my place alone
        ]

        if any(re.search(pattern, messages_text, re.IGNORECASE) for pattern in threat_patterns):
            content_flags.append("threats")

        # 5. Check for scam attempts with regex
        scam_patterns = [
            r"\bs+[\s\.\-_]*e+[\s\.\-_]*n+[\s\.\-_]*d+\s+m+[\s\.\-_]*o+[\s\.\-_]*n+[\s\.\-_]*e+[\s\.\-_]*y+\b",  # send money
            r"\bw+[\s\.\-_]*e+[\s\.\-_]*s+[\s\.\-_]*t+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*n+\s+u+[\s\.\-_]*n+[\s\.\-_]*i+[\s\.\-_]*o+[\s\.\-_]*n+\b",  # western union
            r"\bg+[\s\.\-_]*i+[\s\.\-_]*f+[\s\.\-_]*t+\s+c+[\s\.\-_]*a+[\s\.\-_]*r+[\s\.\-_]*d+\b",  # gift card
            r"\bv+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*i+[\s\.\-_]*f+[\s\.\-_]*i+[\s\.\-_]*c+[\s\.\-_]*a+[\s\.\-_]*t+[\s\.\-_]*i+[\s\.\-_]*o+[\s\.\-_]*n+\s+f+[\s\.\-_]*e+[\s\.\-_]*e+\b",  # verification fee
            r"\bn+[\s\.\-_]*e+[\s\.\-_]*e+[\s\.\-_]*d+\s+h+[\s\.\-_]*e+[\s\.\-_]*l+[\s\.\-_]*p+\s+p+[\s\.\-_]*a+[\s\.\-_]*y+[\s\.\-_]*i+[\s\.\-_]*n+[\s\.\-_]*g+\b",  # need help paying
            r"\be+[\s\.\-_]*m+[\s\.\-_]*e+[\s\.\-_]*r+[\s\.\-_]*g+[\s\.\-_]*e+[\s\.\-_]*n+[\s\.\-_]*c+[\s\.\-_]*y+\s+c+[\s\.\-_]*a+[\s\.\-_]*s+[\s\.\-_]*h+\b",  # emergency cash
            r"\bb+[\s\.\-_]*a+[\s\.\-_]*n+[\s\.\-_]*k+\s+a+[\s\.\-_]*c+[\s\.\-_]*c+[\s\.\-_]*o+[\s\.\-_]*u+[\s\.\-_]*n+[\s\.\-_]*t+\s+d+[\s\.\-_]*e+[\s\.\-_]*t+[\s\.\-_]*a+[\s\.\-_]*i+[\s\.\-_]*l+[\s\.\-_]*s+\b",  # bank account details
            r"\bb+[\s\.\-_]*i+[\s\.\-_]*t+[\s\.\-_]*c+[\s\.\-_]*o+[\s\.\-_]*i+[\s\.\-_]*n+\s+w+[\s\.\-_]*a+[\s\.\-_]*l+[\s\.\-_]*l+[\s\.\-_]*e+[\s\.\-_]*t+\b",  # bitcoin wallet
        ]

        if any(re.search(pattern, messages_text, re.IGNORECASE) for pattern in scam_patterns):
            content_flags.append("scam_attempt")

        has_harmful = len(content_flags) > 0
        return (has_harmful, content_flags)


# Singleton instance
_content_moderation_service: ContentModerationService | None = None


def get_content_moderation_service() -> ContentModerationService:
    """Get singleton ContentModerationService instance."""
    global _content_moderation_service
    if _content_moderation_service is None:
        _content_moderation_service = ContentModerationService()
    return _content_moderation_service
