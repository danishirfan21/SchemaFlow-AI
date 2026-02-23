import asyncio
import json
from typing import Any

from openai import AsyncOpenAI

from app.config import get_settings
from app.models.schema import ProcessInput
from app.utils.logger import get_logger

logger = get_logger(__name__)

STRATEGY_SCHEMA: dict[str, Any] = {
    "name": "campaign_strategy",
    "schema": {
        "type": "object",
        "properties": {
            "ICP": {
                "type": "object",
                "properties": {
                    "industry": {"type": "string"},
                    "target_roles": {"type": "array", "items": {"type": "string"}},
                    "pain_points": {"type": "array", "items": {"type": "string"}},
                    "budget_range": {"type": "string"},
                },
                "required": ["industry", "target_roles", "pain_points", "budget_range"],
                "additionalProperties": False,
            },
            "Messaging": {
                "type": "object",
                "properties": {
                    "primary_hook": {"type": "string"},
                    "value_proposition": {"type": "string"},
                    "objections": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["primary_hook", "value_proposition", "objections"],
                "additionalProperties": False,
            },
            "Campaign_Plan": {
                "type": "object",
                "properties": {
                    "channels": {"type": "array", "items": {"type": "string"}},
                    "funnel_strategy": {"type": "string"},
                    "content_angles": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["channels", "funnel_strategy", "content_angles"],
                "additionalProperties": False,
            },
            "Execution_Tasks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "task": {"type": "string"},
                        "priority": {"type": "string", "enum": ["high", "medium", "low"]},
                    },
                    "required": ["task", "priority"],
                    "additionalProperties": False,
                },
                "minItems": 1,
            },
        },
        "required": ["ICP", "Messaging", "Campaign_Plan", "Execution_Tasks"],
        "additionalProperties": False,
    },
    "strict": True,
}

SYSTEM_PROMPT = """You are a marketing operations strategist. Convert unstructured notes into a business-ready campaign strategy.
Return only valid JSON matching the provided schema. Keep recommendations concise and actionable."""


class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.timeout_seconds = settings.request_timeout_seconds

    async def generate_strategy(self, payload: ProcessInput) -> dict:
        prompt = (
            f"source_type: {payload.source_type}\n"
            f"client_name: {payload.metadata.client_name}\n"
            f"industry: {payload.metadata.industry}\n"
            f"raw_text:\n{payload.raw_text}"
        )

        async def _call_openai() -> dict:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                response_format={"type": "json_schema", "json_schema": STRATEGY_SCHEMA},
            )
            content = response.choices[0].message.content
            if not content:
                raise ValueError("LLM returned empty content")
            return json.loads(content)

        try:
            return await asyncio.wait_for(_call_openai(), timeout=self.timeout_seconds)
        except TimeoutError as exc:
            logger.error("LLM request timed out", extra={"extra": {"timeout": self.timeout_seconds}})
            raise RuntimeError("LLM request timed out") from exc