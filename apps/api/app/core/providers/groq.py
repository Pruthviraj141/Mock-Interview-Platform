import os
import json
import logging
import httpx
from typing import Optional
from app.core.providers.base import BaseProvider, ProviderCapabilities

logger = logging.getLogger(__name__)

class GroqProvider(BaseProvider):
    provider_name = "groq"
    capabilities = ProviderCapabilities(
        latency_optimized=True,
        structured_output_strength=6,
        reasoning_strength=7,
        fallback_breadth=False
    )
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        self._key = self.api_key or os.environ.get("GROQ_API_KEY")

    async def get_available_models(self) -> list[str]:
        if not self._key:
            return []
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {self._key}"},
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                return [model["id"] for model in data.get("data", [])]
        except Exception as e:
            logger.error(f"Error fetching Groq models: {e}")
            return []

    async def check_health(self) -> bool:
        if not self._key:
            return False
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {self._key}"},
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
            return json.dumps({}) if response_schema else "This is a mock response from Groq Provider."
            
        try:
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            if response_schema:
                payload["response_format"] = {"type": "json_object"}
                # Groq doesn't natively enforce JSON schemas deeply via API yet like Gemini, 
                # but we append it to the prompt.
                payload["messages"].append({
                    "role": "system", 
                    "content": f"You must respond in JSON format matching this schema: {json.dumps(response_schema)}"
                })

            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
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
            logger.error(f"Groq generate error: {e}")
            raise
