"""
LLM Client with automatic fallback from OpenAI to Groq
When OpenAI quota is exceeded, automatically switches to Groq
"""
import logging
import re
import json
from typing import Optional, List, Dict, Any
from openai import AsyncOpenAI
import os

logger = logging.getLogger(__name__)


def extract_json_from_text(text: str) -> str:
    """
    Extract JSON from text that might have extra content around it.
    Useful for Groq responses that don't strictly follow JSON format.
    """
    if not text:
        return text

    # Try to find JSON object
    json_match = re.search(r'\{[\s\S]*\}', text)
    if json_match:
        try:
            # Validate it's actually JSON
            json.loads(json_match.group())
            return json_match.group()
        except json.JSONDecodeError:
            pass

    # Try to find JSON array
    array_match = re.search(r'\[[\s\S]*\]', text)
    if array_match:
        try:
            json.loads(array_match.group())
            return array_match.group()
        except json.JSONDecodeError:
            pass

    return text

class LLMClient:
    """
    Unified LLM client that tries OpenAI first, falls back to Groq on quota errors.
    Uses the same interface for both providers.
    """

    # Groq models mapping (OpenAI model -> Groq equivalent)
    GROQ_MODELS = {
        "gpt-4o": "llama-3.3-70b-versatile",
        "gpt-4o-mini": "llama-3.1-8b-instant",
        "gpt-4-turbo": "llama-3.3-70b-versatile",
        "gpt-4": "llama-3.3-70b-versatile",
        "gpt-3.5-turbo": "llama-3.1-8b-instant",
    }

    def __init__(self, openai_api_key: str, groq_api_key: str):
        self.openai_api_key = openai_api_key
        self.groq_api_key = groq_api_key

        # Initialize clients
        self.openai_client = AsyncOpenAI(api_key=openai_api_key) if openai_api_key else None
        self.groq_client = AsyncOpenAI(
            api_key=groq_api_key,
            base_url="https://api.groq.com/openai/v1"
        ) if groq_api_key else None

        # Track which provider to use
        self._use_groq_fallback = False
        self._quota_error_count = 0

    def _get_groq_model(self, openai_model: str) -> str:
        """Convert OpenAI model name to Groq equivalent"""
        return self.GROQ_MODELS.get(openai_model, "llama-3.3-70b-versatile")

    def _is_quota_error(self, error: Exception) -> bool:
        """Check if error is a quota/billing error"""
        error_str = str(error).lower()
        return any(keyword in error_str for keyword in [
            "insufficient_quota",
            "exceeded your current quota",
            "billing",
            "rate_limit",
            "429"
        ])

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        response_format: Optional[Dict] = None,
        **kwargs
    ) -> Optional[str]:
        """
        Generate chat completion with automatic fallback.
        Returns the content of the response message.
        """

        # Try OpenAI first (unless we're already in fallback mode)
        if self.openai_client and not self._use_groq_fallback:
            try:
                logger.debug(f"Trying OpenAI with model {model}")

                params = {
                    "model": model,
                    "messages": messages,
                    "temperature": temperature,
                }
                if max_tokens:
                    params["max_tokens"] = max_tokens
                if response_format:
                    params["response_format"] = response_format

                response = await self.openai_client.chat.completions.create(**params)

                # Reset error count on success
                self._quota_error_count = 0
                return response.choices[0].message.content

            except Exception as e:
                if self._is_quota_error(e):
                    self._quota_error_count += 1
                    logger.warning(f"OpenAI quota error ({self._quota_error_count}x): {e}")

                    # After 2 consecutive quota errors, switch to Groq for this session
                    if self._quota_error_count >= 2:
                        self._use_groq_fallback = True
                        logger.info("Switching to Groq fallback for remaining requests")
                else:
                    logger.error(f"OpenAI error (non-quota): {e}")
                    raise

        # Fallback to Groq
        if self.groq_client:
            try:
                groq_model = self._get_groq_model(model)
                logger.info(f"Using Groq fallback with model {groq_model}")

                # Check if JSON output is expected
                expects_json = response_format and response_format.get("type") == "json_object"
                messages_text = " ".join(m.get("content", "") for m in messages).lower()
                expects_json = expects_json or "json" in messages_text

                # Prepare messages for Groq
                groq_messages = list(messages)  # Copy to avoid modifying original

                # Add JSON instruction if needed
                if expects_json and groq_messages:
                    # Add explicit JSON instruction to system message
                    if groq_messages[0]["role"] == "system":
                        groq_messages[0] = {
                            "role": "system",
                            "content": groq_messages[0]["content"] + "\n\nIMPORTANT: Respond with ONLY valid JSON, no extra text before or after."
                        }
                    else:
                        groq_messages.insert(0, {
                            "role": "system",
                            "content": "Respond with ONLY valid JSON, no extra text before or after."
                        })

                params = {
                    "model": groq_model,
                    "messages": groq_messages,
                    "temperature": temperature,
                }
                if max_tokens:
                    # Groq has different token limits
                    params["max_tokens"] = min(max_tokens, 8000)

                response = await self.groq_client.chat.completions.create(**params)
                content = response.choices[0].message.content

                # Extract JSON if expected
                if expects_json and content:
                    content = extract_json_from_text(content)

                return content

            except Exception as e:
                logger.error(f"Groq fallback also failed: {e}")
                raise

        raise RuntimeError("No LLM provider available")

    def reset_fallback(self):
        """Reset fallback state (e.g., at start of new day)"""
        self._use_groq_fallback = False
        self._quota_error_count = 0
        logger.info("LLM fallback state reset")

    @property
    def current_provider(self) -> str:
        """Return the name of the currently active provider"""
        if self._use_groq_fallback:
            return "Groq"
        return "OpenAI"


# Singleton instance
_llm_client: Optional[LLMClient] = None

def get_llm_client() -> LLMClient:
    """Get or create the singleton LLM client"""
    global _llm_client
    if _llm_client is None:
        from config import config
        _llm_client = LLMClient(
            openai_api_key=config.OPENAI_API_KEY,
            groq_api_key=config.GROQ_API_KEY
        )
    return _llm_client

def reset_llm_client():
    """Reset the LLM client fallback state"""
    global _llm_client
    if _llm_client:
        _llm_client.reset_fallback()
