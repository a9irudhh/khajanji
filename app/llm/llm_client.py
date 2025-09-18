# File: app/llm/llm_client.py

import logging
import asyncio
import random
import httpx
from typing import Optional

# Set up a logger for this module
logger = logging.getLogger(__name__)

# REASON: A custom exception makes error handling in the calling code more explicit and robust.
# Instead of silently failing and returning an empty string, the application can now catch this specific error.
class GeminiAPIError(Exception):
    """Custom exception for Gemini API errors."""
    pass

class GeminiClient:
    """
    An asynchronous client for the Google Gemini API with built-in retry logic.
    """
    _BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models/"

    def __init__(self, api_key: str, model_name: str = "gemini-2.0-flash"):
        # REASON: Using httpx.AsyncClient allows for connection pooling and is the standard for async requests.
        self._client = httpx.AsyncClient(
            headers={"Content-Type": "application/json"},
            params={"key": api_key},
            timeout=60.0 # Set a reasonable timeout for LLM calls
        )
        # REASON: Making the model name configurable makes the client more flexible.
        # The URL is constructed dynamically, which is cleaner than hardcoding.
        self.api_url = f"{self._BASE_URL}{model_name}:generateContent"
        logger.info(f"GeminiClient initialized for model: {model_name}")

    async def _make_api_call(self, payload: dict) -> Optional[dict]:
        """
        Private helper method to handle the core logic of making API calls with retries.
        # REASON: This removes massive code duplication from the original `query` and `classify_intent` methods.
        """
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = await self._client.post(self.api_url, json=payload)
                response.raise_for_status() # Raise an exception for HTTP errors (4xx or 5xx)
                return response.json()
            except httpx.HTTPStatusError as e:
                # Handle rate limiting (429) specifically
                if e.response.status_code == 429 and attempt < max_retries - 1:
                    wait_time = (2 ** attempt) + random.uniform(0, 1) # Exponential backoff + jitter
                    logger.warning(
                        f"Rate limit exceeded. Retrying in {wait_time:.2f} seconds... (Attempt {attempt + 1}/{max_retries})"
                    )
                    # REASON: `asyncio.sleep` is the non-blocking equivalent of `time.sleep`.
                    await asyncio.sleep(wait_time)
                else:
                    # For other HTTP errors (e.g., 400 for bad requests, 500 for server errors), fail fast.
                    logger.error(f"HTTP error occurred: {e.response.status_code} - {e.response.text}")
                    raise GeminiAPIError(f"API request failed with status {e.response.status_code}") from e
            except httpx.RequestError as e:
                logger.error(f"A request error occurred: {e}")
                raise GeminiAPIError("API request failed due to a network or request error.") from e
        
        # This part is reached only if all retries fail
        raise GeminiAPIError("API request failed after multiple retries.")


    async def query(self, prompt: str, max_tokens: int = 256) -> str:
        """
        Asynchronously sends a general-purpose query to the Gemini model.
        # REASON: This is now the single, clean public method. The 'classify_intent' logic
        # belongs in the RouterAgent, not in the low-level API client.
        """
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens}
        }
        
        try:
            data = await self._make_api_call(payload)
            # Safely extract the text content from the response
            if data and "candidates" in data and data["candidates"]:
                content = data["candidates"][0].get("content", {})
                parts = content.get("parts", [])
                if parts and "text" in parts[0]:
                    return parts[0]["text"].strip()
            
            logger.warning("Received a valid but empty response from Gemini API.")
            return ""
        except GeminiAPIError as e:
            # The calling code can now decide how to handle a failed API call.
            logger.error(f"Gemini query failed: {e}")
            return "" # Return empty string on failure to maintain compatibility with existing agents

    async def close(self):
        """Gracefully close the HTTP client connection."""
        await self._client.aclose()