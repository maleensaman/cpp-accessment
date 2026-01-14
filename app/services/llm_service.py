"""
LLM Service for interacting with Claude API.
Handles prompt construction, API calls, and response parsing.
"""

import json
import logging
from typing import Any

from anthropic import Anthropic, APIError, APITimeoutError

from app.config import Settings

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for LLM interactions with intentional prompt design.
    Separates AI logic from business logic for maintainability.
    """

    def __init__(self, settings: Settings):
        """Initialize the LLM service with configuration."""
        self.settings = settings
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.llm_model
        self.max_tokens = settings.llm_max_tokens
        self.temperature = settings.llm_temperature

    def _build_system_prompt(self) -> str:
        """
        Construct the system prompt with clear instructions.
        This defines the AI's role and output format.
        """
        return """You are an expert business analyst assistant helping operations staff understand structured data and notes.

Your task is to analyze the provided information and generate:
1. A concise summary (2-3 sentences)
2. Key insights and points
3. Actionable next steps

**Output Format Requirements:**
Return ONLY a valid JSON object with this exact structure (no markdown, no code blocks):
{
  "summary": "string - concise 2-3 sentence summary",
  "key_points": [
    {
      "point": "string - the key insight",
      "category": "string - one of: business_health, opportunity, risk, customer_feedback, operational",
      "importance": "string - one of: high, medium, low"
    }
  ],
  "next_actions": [
    {
      "action": "string - specific action to take",
      "priority": "string - one of: high, medium, low",
      "deadline": "string - suggested timeframe (e.g., 'within 1 week', 'before meeting')"
    }
  ],
  "confidence_score": number between 0 and 1
}

**Guidelines:**
- Be specific and actionable in your suggestions
- Prioritize the most important insights
- Base recommendations on the data provided
- Include 3-5 key points maximum
- Include 2-4 next actions maximum
- Use clear, professional language
- Confidence score should reflect data completeness and clarity"""

    def _build_user_prompt(
        self, structured_data: dict[str, Any], notes: list[str], context: str | None = None
    ) -> str:
        """
        Build the user prompt with structured data and notes.
        Manages context size by formatting data clearly.
        """
        prompt_parts = []

        if context:
            prompt_parts.append(f"**Context:** {context}\n")

        prompt_parts.append("**Structured Data:**")
        try:
            structured_json = json.dumps(structured_data, indent=2)
            prompt_parts.append(f"```json\n{structured_json}\n```\n")
        except (TypeError, ValueError) as e:
            logger.warning(f"Failed to serialize structured data: {e}")
            prompt_parts.append(f"{structured_data}\n")

        if notes:
            prompt_parts.append("**Notes:**")
            for i, note in enumerate(notes, 1):
                prompt_parts.append(f"{i}. {note}")

        prompt_parts.append(
            "\nPlease analyze this information and provide your response in the required JSON format."
        )

        return "\n".join(prompt_parts)

    async def analyze(
        self, structured_data: dict[str, Any], notes: list[str], context: str | None = None
    ) -> tuple[dict[str, Any], int]:
        """
        Analyze structured data and notes using AI, then returns the parsed response along with token usage.
        """
        system_prompt = self._build_system_prompt()
        user_prompt = self._build_user_prompt(structured_data, notes, context)

        logger.info(f"Making LLM request with model: {self.model}")
        logger.debug(f"User prompt length: {len(user_prompt)} chars")

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

            response_text = response.content[0].text
            tokens_used = response.usage.input_tokens + response.usage.output_tokens

            logger.info(f"LLM response received. Tokens used: {tokens_used}")
            logger.debug(f"Raw response: {response_text[:200]}...")

            parsed_response = self._parse_response(response_text)

            return parsed_response, tokens_used

        except APITimeoutError as e:
            logger.error(f"LLM API timeout: {e}")
            raise
        except APIError as e:
            logger.error(f"LLM API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during LLM analysis: {e}")
            raise

    def _parse_response(self, response_text: str) -> dict[str, Any]:
        """
        Parse and validate the LLM response.
        Handles potential formatting issues and validates structure.
        """
        # Remove markdown code blocks if present (defensive parsing)
        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            # Remove ```json or ``` prefix
            lines = cleaned_text.split("\n")
            cleaned_text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        try:
            parsed = json.loads(cleaned_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response as JSON: {e}")
            logger.error(f"Response text: {response_text}")
            raise ValueError(f"Invalid JSON response from LLM: {e}") from e

        # Validate required fields
        required_fields = ["summary", "key_points", "next_actions", "confidence_score"]
        missing_fields = [field for field in required_fields if field not in parsed]

        if missing_fields:
            logger.error(f"Missing required fields in LLM response: {missing_fields}")
            raise ValueError(f"Incomplete LLM response. Missing fields: {missing_fields}")

        # Validate confidence score
        confidence = parsed.get("confidence_score", 0)
        if not isinstance(confidence, int | float) or not 0 <= confidence <= 1:
            logger.warning(f"Invalid confidence score: {confidence}. Setting to 0.5")
            parsed["confidence_score"] = 0.5

        return parsed

    async def health_check(self) -> bool:
        """Perform a health check on the LLM service."""
        try:
            response = self.client.messages.create(
                model=self.model, max_tokens=10, messages=[{"role": "user", "content": "Hello"}]
            )
            return response is not None
        except Exception as e:
            logger.error(f"LLM health check failed: {e}")
            return False
