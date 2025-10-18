"""Prompt generator service using Claude API for conversation suggestions."""

import logging
import os
import time
from typing import Any

from anthropic import AsyncAnthropic
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.conversation import Conversation
from src.models.message import Message
from src.models.profile import Profile
from src.services.performance import PerformanceMonitor

logger = logging.getLogger(__name__)


class PromptGenerator:
    """Service for generating conversation prompts using Claude API."""

    def __init__(self):
        """Initialize prompt generator with Anthropic client."""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")

        self.client = AsyncAnthropic(api_key=api_key)
        self.model = "claude-3-5-sonnet-20241022"

    async def generate_conversation_prompts(
        self,
        session: AsyncSession,
        conversation_id: str,
        conversation_stage: str,
        max_suggestions: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Generate 3-5 contextual conversation prompts using Claude.

        Args:
            session: Database session
            conversation_id: Conversation to analyze
            conversation_stage: Detected stage (initial/mid/stalled/transition)
            max_suggestions: Maximum prompts to generate (3-5)

        Returns:
            List of prompt dictionaries with:
                - prompt_text: Suggested message
                - relevance_score: 0-100 score
                - prompt_type: question/observation/transition/icebreaker
                - context_explanation: Why this is relevant
                - suggested_for_stage: Which stage this fits
        """
        # Fetch conversation and messages
        conv_stmt = select(Conversation).where(Conversation.id == conversation_id)
        conv_result = await session.execute(conv_stmt)
        conversation = conv_result.scalar_one_or_none()

        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        # Fetch messages
        msg_stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.sent_at.asc())
        )
        msg_result = await session.execute(msg_stmt)
        messages = list(msg_result.scalars().all())

        # Fetch profiles for context
        profile_stmt = select(Profile).where(
            Profile.user_id.in_([conversation.user1_id, conversation.user2_id])
        )
        profile_result = await session.execute(profile_stmt)
        profiles = list(profile_result.scalars().all())

        # Build context for Claude
        context = self._build_conversation_context(messages, profiles, conversation_stage)

        # Generate prompts using Claude
        prompts = await self._call_claude_api(context, conversation_stage, max_suggestions)

        # Score and format prompts
        formatted_prompts = self._format_and_score_prompts(
            prompts, conversation_stage, messages
        )

        # Return top N prompts sorted by relevance
        formatted_prompts.sort(key=lambda p: p["relevance_score"], reverse=True)
        return formatted_prompts[:max_suggestions]

    def _build_conversation_context(
        self, messages: list[Message], profiles: list[Profile], stage: str
    ) -> str:
        """Build conversation context for Claude prompt."""
        context_parts = []

        # Add conversation stage
        context_parts.append(f"Conversation Stage: {stage}")
        context_parts.append("")

        # Add profile information
        if profiles:
            context_parts.append("Profile Context:")
            for profile in profiles:
                if profile.bio:
                    context_parts.append(f"- Bio: {profile.bio}")
                if profile.interests:
                    context_parts.append(f"- Interests: {profile.interests}")
            context_parts.append("")

        # Add conversation history
        context_parts.append("Conversation History:")
        if not messages:
            context_parts.append("(No messages yet)")
        else:
            for msg in messages[-10:]:  # Last 10 messages
                sender = "User A" if msg.sender_id == messages[0].sender_id else "User B"
                context_parts.append(f"{sender}: {msg.content}")

        return "\n".join(context_parts)

    async def _call_claude_api(
        self, context: str, stage: str, max_suggestions: int
    ) -> list[str]:
        """Call Claude API to generate conversation suggestions."""
        stage_guidance = {
            "initial": "getting-to-know-you questions and building rapport",
            "mid": "deepening the conversation and finding common interests",
            "stalled": "conversation restarters, topic shifts, or transitioning to planning a date",
            "transition": "planning logistics for a date or meetup",
        }

        guidance = stage_guidance.get(stage, "continuing the conversation naturally")

        system_prompt = f"""You are a dating conversation assistant. Generate {max_suggestions} natural, engaging conversation suggestions.

Focus on: {guidance}

Requirements:
- Each suggestion should be 10-500 characters
- Be natural and authentic, not scripted
- Avoid generic questions like "How was your day?"
- Reference specific details from the conversation when possible
- Include mix of question types: questions, observations, transitions, or icebreakers
- Suggestions should feel personal and contextual

Output format (one suggestion per line):
[TYPE] suggestion text

Where TYPE is one of: QUESTION, OBSERVATION, TRANSITION, ICEBREAKER

Example:
QUESTION What kind of music do you listen to? I saw you mentioned loving live music!
OBSERVATION It sounds like we both love trying new restaurants - that's awesome!
"""

        # Track API call performance
        start_time = time.perf_counter()
        success = False

        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=1000,
                temperature=0.7,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": f"Generate {max_suggestions} conversation suggestions based on this context:\n\n{context}",
                    }
                ],
            )

            success = True

            # Parse response
            content = response.content[0].text
            suggestions = []

            for line in content.strip().split("\n"):
                line = line.strip()
                if not line:
                    continue

                # Extract type and text
                if " " in line:
                    parts = line.split(" ", 1)
                    if len(parts) == 2:
                        type_part, text = parts
                        # Remove brackets if present
                        type_part = type_part.strip("[]")
                        if type_part.upper() in [
                            "QUESTION",
                            "OBSERVATION",
                            "TRANSITION",
                            "ICEBREAKER",
                        ]:
                            suggestions.append(text.strip())

            return suggestions

        except Exception as e:
            logger.error(f"Claude API call failed: {e}", exc_info=True)
            success = False
            # Return fallback suggestions
            return self._get_fallback_suggestions(stage)

        finally:
            # Log performance
            end_time = time.perf_counter()
            latency_ms = (end_time - start_time) * 1000
            PerformanceMonitor.log_external_api_call(
                "Claude", "generate_prompts", latency_ms, success
            )

    def _get_fallback_suggestions(self, stage: str) -> list[str]:
        """Return fallback suggestions when Claude API fails."""
        fallbacks = {
            "initial": [
                "What do you like to do for fun on weekends?",
                "I'd love to hear more about your interests!",
                "What's something you're passionate about?",
            ],
            "mid": [
                "That's really interesting! Tell me more about that.",
                "We seem to have a lot in common!",
                "What else should I know about you?",
            ],
            "stalled": [
                "Hey! How's your week been going?",
                "I've been thinking about our conversation - would love to continue chatting!",
                "Would you like to grab coffee sometime and chat in person?",
            ],
            "transition": [
                "When would be a good time for you to meet up?",
                "Where would you like to go?",
                "I'm free this weekend if that works for you!",
            ],
        }

        return fallbacks.get(stage, fallbacks["mid"])

    def _format_and_score_prompts(
        self, prompts: list[str], stage: str, messages: list[Message]
    ) -> list[dict[str, Any]]:
        """Format and score generated prompts."""
        formatted = []

        for prompt_text in prompts:
            # Determine prompt type from content
            prompt_type = self._classify_prompt_type(prompt_text)

            # Calculate relevance score
            relevance_score = self._calculate_relevance_score(
                prompt_text, stage, messages
            )

            # Generate context explanation
            context_explanation = self._generate_context_explanation(
                prompt_text, stage, messages
            )

            formatted.append(
                {
                    "prompt_text": prompt_text,
                    "relevance_score": relevance_score,
                    "prompt_type": prompt_type,
                    "context_explanation": context_explanation,
                    "suggested_for_stage": stage,
                }
            )

        return formatted

    def _classify_prompt_type(self, text: str) -> str:
        """Classify prompt type based on content."""
        text_lower = text.lower()

        # Question
        if "?" in text or text_lower.startswith(("what", "how", "where", "when", "why", "who", "do you", "have you", "would you")):
            return "question"

        # Transition
        if any(
            word in text_lower
            for word in ["meet", "coffee", "dinner", "date", "weekend", "plans"]
        ):
            return "transition"

        # Icebreaker
        if any(
            word in text_lower
            for word in ["hey", "hi", "hello", "nice", "great", "cool", "awesome"]
        ):
            return "icebreaker"

        # Observation (default)
        return "observation"

    def _calculate_relevance_score(
        self, prompt_text: str, stage: str, messages: list[Message]
    ) -> float:
        """Calculate relevance score for a prompt (0-100)."""
        score = 70.0  # Base score

        # Bonus for stage appropriateness
        prompt_lower = prompt_text.lower()

        if stage == "initial" and any(
            word in prompt_lower for word in ["you", "your", "about", "what", "how"]
        ):
            score += 15.0

        if stage == "stalled" and any(
            word in prompt_lower for word in ["hey", "hi", "been", "thinking"]
        ):
            score += 15.0

        if stage == "transition" and any(
            word in prompt_lower for word in ["meet", "coffee", "date", "weekend"]
        ):
            score += 15.0

        # Bonus for referencing conversation content
        if messages:
            recent_content = " ".join(
                [msg.content.lower() for msg in messages[-5:]]
            )
            # Check if prompt references topics from recent messages
            prompt_words = set(prompt_lower.split())
            content_words = set(recent_content.split())
            common_words = prompt_words & content_words
            if len(common_words) > 2:
                score += 10.0

        # Cap at 100
        return min(score, 100.0)

    def _generate_context_explanation(
        self, prompt_text: str, stage: str, messages: list[Message]
    ) -> str:
        """Generate explanation for why this prompt is relevant."""
        explanations = {
            "initial": "Helps build rapport and get to know each other",
            "mid": "Deepens the conversation and explores shared interests",
            "stalled": "Re-engages the conversation with fresh energy",
            "transition": "Moves toward planning an in-person meeting",
        }

        base_explanation = explanations.get(stage, "Continues the conversation naturally")

        # Add context if prompt references conversation
        if messages and len(messages) > 0:
            # Check if prompt seems to reference recent topics
            prompt_lower = prompt_text.lower()
            recent_content = " ".join(
                [msg.content.lower() for msg in messages[-3:]]
            )

            # Simple heuristic: check for common words
            prompt_words = set(prompt_lower.split())
            content_words = set(recent_content.split())
            common_words = prompt_words & content_words - {
                "a",
                "the",
                "is",
                "and",
                "or",
                "to",
                "i",
                "you",
            }

            if len(common_words) > 1:
                return f"{base_explanation}. Builds on earlier conversation topics"

        return base_explanation


# Singleton instance
_prompt_generator: PromptGenerator | None = None


def get_prompt_generator() -> PromptGenerator:
    """
    Get singleton instance of PromptGenerator.

    Returns:
        PromptGenerator instance
    """
    global _prompt_generator
    if _prompt_generator is None:
        _prompt_generator = PromptGenerator()
    return _prompt_generator
