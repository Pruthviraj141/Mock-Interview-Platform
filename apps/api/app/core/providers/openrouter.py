import os
import json
import logging
import httpx
from typing import Optional
from app.core.providers.base import BaseProvider, ProviderCapabilities

logger = logging.getLogger(__name__)

class OpenRouterProvider(BaseProvider):
    provider_name = "openrouter"
    capabilities = ProviderCapabilities(
        latency_optimized=False,
        structured_output_strength=8,
        reasoning_strength=8,
        fallback_breadth=True
    )
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        self._key = self.api_key or os.environ.get("OPENROUTER_API_KEY")

    async def get_available_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://openrouter.ai/api/v1/models",
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                return [model["id"] for model in data.get("data", [])]
        except Exception as e:
            logger.error(f"Error fetching OpenRouter models: {e}")
            return []

    async def check_health(self) -> bool:
        if not self._key:
            return False
        return True

    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        if not self._key:
            return json.dumps({}) if response_schema else "This is a mock response from OpenRouter Provider."
            
        try:
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_schema:
                payload["response_format"] = {"type": "json_object"}
                payload["messages"].append({
                    "role": "system", 
                    "content": f"You must respond in JSON format matching this schema: {json.dumps(response_schema)}"
                })

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._key}",
                        "Content-Type": "application/json"
                    },
                    json=payload,
                    timeout=30.0
                )
                response.raise_for_status()
                self.record_success()
                return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            self.record_error()
            logger.error(f"OpenRouter generate error: {e}")
            raise
