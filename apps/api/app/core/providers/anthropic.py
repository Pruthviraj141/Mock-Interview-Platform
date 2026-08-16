import os
import json
import logging
import httpx
from typing import Optional
from app.core.providers.base import BaseProvider, ProviderCapabilities

logger = logging.getLogger(__name__)

class AnthropicProvider(BaseProvider):
    provider_name = "anthropic"
    capabilities = ProviderCapabilities(
        latency_optimized=False,
        structured_output_strength=8,
        reasoning_strength=10,
        fallback_breadth=False
    )
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        self._key = self.api_key or os.environ.get("ANTHROPIC_API_KEY")

    async def get_available_models(self) -> list[str]:
        if not self._key:
            return []
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.anthropic.com/v1/models",
                    headers={"x-api-key": self._key, "anthropic-version": "2023-06-01"},
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                return [model["id"] for model in data.get("data", [])]
        except Exception as e:
            logger.error(f"Error fetching Anthropic models: {e}")
            return []

    async def check_health(self) -> bool:
        if not self._key:
            return False
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.anthropic.com/v1/models",
                    headers={"x-api-key": self._key, "anthropic-version": "2023-06-01"},
                    timeout=5.0
                )
                response.raise_for_status()
                self.record_success()
                return True
        except Exception:
            self.record_error()
            return False

    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        if not self._key:
            return json.dumps({}) if response_schema else "This is a mock response from Anthropic Provider."
            
        try:
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            if response_schema:
                # Anthropic prefers tools or just instructions
                payload["system"] = f"You must respond in JSON format matching this schema: {json.dumps(response_schema)}"

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self._key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                self.record_success()
                return response.json()["content"][0]["text"]
        except Exception as e:
            self.record_error()
            logger.error(f"Anthropic generate error: {e}")
            raise
