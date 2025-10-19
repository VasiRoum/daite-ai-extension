"""GPT-5 chat service for dating conversation simulation."""

import logging
import os

from openai import AsyncOpenAI, APIError, RateLimitError, APIConnectionError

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
        # OpenAI recommends using Responses API for GPT-5 series
        self.model = "gpt-5"

        logger.info(f"GPTChatService initialized with model: {self.model}")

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

        # Try Responses API first (recommended for GPT-5)
        try:
            logger.info(f"Generating response with Responses API, model: {self.model}")

            # Build conversation history for Responses API
            # Responses API uses simple role/content format
            input_messages = []
            for msg in conversation_history:
                input_messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })

            response = await self.client.responses.create(
                model=self.model,
                instructions=system_prompt,  # System prompt goes in instructions parameter
                input=input_messages,
            )

            # Get output text from response
            content = getattr(response, "output_text", None)
            if not content:
                # Try alternative attribute names
                content = getattr(response, "text", None)

            if content:
                content = content.strip()

            # If Responses API succeeds, return the content
            if content:
                logger.info(f"Successfully generated response via Responses API: {content[:50]}...")
                return content

            logger.warning("Responses API returned empty content, trying Chat Completions API")

        except AttributeError:
            # Responses API not available in this SDK version, fall back to Chat Completions
            logger.info("Responses API not available, falling back to Chat Completions API")
        except (APIError, RateLimitError, APIConnectionError) as e:
            logger.warning(
                f"Responses API failed ({type(e).__name__}: {e}), falling back to Chat Completions API"
            )
        except Exception as e:
            logger.warning(
                f"Unexpected error with Responses API ({type(e).__name__}: {e}), "
                f"falling back to Chat Completions API",
                exc_info=True,
            )

        # Fallback to Chat Completions API
        try:
            logger.info(f"Using Chat Completions API with model: {self.model}")
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    *conversation_history,
                ],
                max_completion_tokens=1024,
                temperature=1.0,  # GPT-5 default value
            )

            content = response.choices[0].message.content
            if content:
                content = content.strip()

            # Ensure we have valid content
            if not content:
                logger.warning("Chat Completions API returned empty response, using fallback")
                return "That sounds interesting! Tell me more about that."

            logger.info(f"Successfully generated response via Chat Completions: {content[:50]}...")
            return content

        except RateLimitError as e:
            logger.error(f"Rate limit exceeded: {e}", exc_info=True)
            return "I'm getting a lot of messages right now. Could you try again in a moment?"
        except APIConnectionError as e:
            logger.error(f"API connection failed: {e}", exc_info=True)
            return "Sorry, I'm having trouble connecting right now. Please try again!"
        except APIError as e:
            logger.error(
                f"OpenAI API error ({e.status_code}): {e}",
                exc_info=True,
                extra={
                    "model": self.model,
                    "conversation_length": len(conversation_history),
                    "status_code": getattr(e, "status_code", None),
                },
            )
            return "That sounds interesting! Tell me more about that."
        except Exception as e:
            logger.error(
                f"Unexpected error during chat generation with {type(e).__name__}: {e}",
                exc_info=True,
                extra={
                    "model": self.model,
                    "conversation_length": len(conversation_history),
                    "error_type": type(e).__name__,
                },
            )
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
