"""GPT-5 chat service for dating conversation simulation."""

import logging
import os

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


class GPTChatService:
    """Service for generating dating conversation responses using GPT-5."""

    def __init__(self):
        """Initialize GPT chat service with OpenAI client."""
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")

        self.client = AsyncOpenAI(api_key=api_key)
        # Using GPT-5 (released August 2025)
        self.model = "gpt-5"

    async def generate_response(
        self, conversation_history: list[dict[str, str]], partner_bio: str
    ) -> str:
        """
        Generate a dating conversation response from the AI partner.

        Args:
            conversation_history: List of messages with 'role' and 'content'
            partner_bio: Bio of the AI partner for character consistency

        Returns:
            AI-generated response message
        """
        system_prompt = f"""You are Alex, a 29-year-old dating app user. Here's your profile:

{partner_bio}

You're chatting with someone you matched with on a dating app. Be:
- Friendly, warm, and genuine
- Interested in getting to know them
- Natural and conversational (not overly formal)
- Engaging and ask questions back
- Show enthusiasm for shared interests
- Suggest meeting up when the conversation flows well

Keep responses concise (1-3 sentences usually). Be authentic and human-like."""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *conversation_history,
                ],
                max_completion_tokens=1024,
                # GPT-5 only supports temperature=1 (default)
            )

            content = response.choices[0].message.content
            if content:
                content = content.strip()

            # Ensure we have valid content
            if not content:
                logger.warning("GPT-5 returned empty response, using fallback")
                return "That sounds interesting! Tell me more about that."

            return content

        except Exception as e:
            logger.error(f"GPT chat generation failed: {e}", exc_info=True)
            # Return a fallback response
            return "That sounds interesting! Tell me more about that."


# Singleton instance
_gpt_chat_service: GPTChatService | None = None


def get_gpt_chat_service() -> GPTChatService:
    """
    Get singleton instance of GPTChatService.

    Returns:
        GPTChatService instance
    """
    global _gpt_chat_service
    if _gpt_chat_service is None:
        _gpt_chat_service = GPTChatService()
    return _gpt_chat_service
