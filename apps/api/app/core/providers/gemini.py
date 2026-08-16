import os
import json
import logging
from typing import Optional
from google import genai
from google.genai import types
from app.core.providers.base import BaseProvider, ProviderCapabilities

logger = logging.getLogger(__name__)

class GeminiProvider(BaseProvider):
    provider_name = "gemini"
    capabilities = ProviderCapabilities(
        latency_optimized=False,
        structured_output_strength=10,
        reasoning_strength=8,
        fallback_breadth=False
    )
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        # Use provided key or fallback to env for platform calls
        self._key = self.api_key or os.environ.get("GEMINI_API_KEY")
        if self._key:
            self.client = genai.Client(api_key=self._key)
        else:
            self.client = None

    async def get_available_models(self) -> list[str]:
        if not self.client:
            return []
        try:
            models = []
            for model in self.client.models.list():
                if "generateContent" in model.supported_actions and model.name.startswith("models/"):
                    models.append(model.name.replace("models/", ""))
            return models
        except Exception as e:
            logger.error(f"Error fetching Gemini models: {e}")
            return []

    async def check_health(self) -> bool:
        if not self.client:
            return False
        try:
            # Minimal health check
            models = await self.get_available_models()
            if not models:
                return False
            self.client.models.get(name=f"models/{models[0]}")
            self.record_success()
            return True
        except Exception:
            self.record_error()
            return False

    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        if not self.client:
            # For testing/mocking when no key is provided
            return json.dumps({}) if response_schema else "This is a mock response from Gemini Provider."
            
        try:
            config = types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_tokens
            )
            
            if response_schema:
                config.response_mime_type = "application/json"
                # Gemini expects response_schema as a dict or pydantic model in the new SDK
                config.response_schema = response_schema

            # Prepend models/ if not present
            target_model = model if model.startswith("models/") else f"models/{model}"
            
            response = self.client.models.generate_content(
                model=target_model,
                contents=prompt,
                config=config,
            )
            self.record_success()
            return response.text
        except Exception as e:
            self.record_error()
            logger.error(f"Gemini generate error: {e}")
            raise
