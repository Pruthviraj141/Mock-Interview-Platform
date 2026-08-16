import os
import json
import logging
from typing import Optional, Any
from app.core.providers.base import BaseProvider
from app.core.providers.gemini import GeminiProvider
from app.core.providers.groq import GroqProvider
from app.core.providers.openai import OpenAIProvider
from app.core.providers.anthropic import AnthropicProvider
from app.core.providers.openrouter import OpenRouterProvider

logger = logging.getLogger(__name__)

class AIGateway:
    def __init__(self, user_id: Optional[str] = None, user_provider_pref: Optional[str] = None, user_model_pref: Optional[str] = None, user_api_key: Optional[str] = None):
        self.user_id = user_id
        self.user_provider_pref = user_provider_pref
        self.user_model_pref = user_model_pref
        
        # Initialize providers
        self.providers: dict[str, BaseProvider] = {
            "gemini": GeminiProvider(api_key=user_api_key if user_provider_pref == "gemini" else None),
            "groq": GroqProvider(api_key=user_api_key if user_provider_pref == "groq" else None),
            "openai": OpenAIProvider(api_key=user_api_key if user_provider_pref == "openai" else None),
            "anthropic": AnthropicProvider(api_key=user_api_key if user_provider_pref == "anthropic" else None),
            "openrouter": OpenRouterProvider(api_key=user_api_key if user_provider_pref == "openrouter" else None),
        }
        
    async def _log_usage(self, provider: str, model: str, task_type: str, estimated_tokens: int):
        if not self.user_id:
            return
        from app.database import AsyncSessionLocal
        from app.models.usage_log import UsageLog
        
        try:
            async with AsyncSessionLocal() as session:
                log = UsageLog(
                    user_id=self.user_id,
                    provider=provider,
                    model=model,
                    task_type=task_type,
                    estimated_tokens=estimated_tokens
                )
                session.add(log)
                await session.commit()
        except Exception as e:
            logger.error(f"Failed to log usage: {e}")

    async def _select_provider(self, task_type: str) -> tuple[BaseProvider, str]:
        # 1. BYOK Override
        if self.user_provider_pref and self.user_provider_pref in self.providers:
            provider = self.providers[self.user_provider_pref]
            if provider.is_healthy():
                if self.user_model_pref and self.user_model_pref != "default":
                    return provider, self.user_model_pref
                
                # Fetch provider default from DB
                from app.database import AsyncSessionLocal
                from app.models.config import PlatformConfig
                from sqlalchemy.future import select
                try:
                    async with AsyncSessionLocal() as session:
                        res = await session.execute(select(PlatformConfig).filter(PlatformConfig.key == f"default_model_{self.user_provider_pref}"))
                        cfg = res.scalars().first()
                        if cfg:
                            return provider, cfg.value
                except Exception as e:
                    logger.error(f"Failed to fetch default model for {self.user_provider_pref}: {e}")
                
                # Ultimate fallback (should be configured in DB, but if missing, provider must handle or we raise)
                return provider, "default"
            else:
                logger.warning(f"User preferred provider {self.user_provider_pref} is unhealthy. Falling back.")

        # 2. Task-Based Routing (Automatic Free Tier)
        # Fetch from DB config
        from app.database import AsyncSessionLocal
        from app.models.config import PlatformConfig
        from sqlalchemy.future import select
        
        fallback_order = []
        try:
            async with AsyncSessionLocal() as session:
                res = await session.execute(select(PlatformConfig).filter(PlatformConfig.key == f"route_{task_type}"))
                cfg = res.scalars().first()
                if cfg:
                    # Expecting format: "provider1:model1,provider2:model2"
                    pairs = cfg.value.split(",")
                    for p in pairs:
                        parts = p.split(":")
                        if len(parts) == 2:
                            fallback_order.append((parts[0].strip(), parts[1].strip()))
        except Exception as e:
            logger.error(f"Failed to fetch route config for {task_type}: {e}")
            
        # Circuit breaker checking
        for provider_name, model in fallback_order:
            provider = self.providers.get(provider_name)
            if provider and provider.is_healthy():
                return provider, model

        # Last resort fallback if all preferred are unhealthy
        for name, provider in self.providers.items():
            if provider.is_healthy():
                # Attempt to get default model for this provider
                model = "default"
                try:
                    async with AsyncSessionLocal() as session:
                        res = await session.execute(select(PlatformConfig).filter(PlatformConfig.key == f"default_model_{name}"))
                        cfg = res.scalars().first()
                        if cfg:
                            model = cfg.value
                except Exception:
                    pass
                return provider, model
                
        # If absolutely everything fails (or mock mode without keys)
        return self.providers["gemini"], "default"

    async def generate(self, prompt: str, *, temperature: float = 0.7, max_tokens: int = 1024, task_type: str = "general", response_schema: dict | None = None) -> str:
        provider, model = await self._select_provider(task_type)
        
        # Estimate token usage (rough approximation: 1 token = 4 chars)
        estimated_tokens = len(prompt) // 4 + max_tokens
        
        # Fast retry logic
        retries = 1
        last_error = None
        for attempt in range(retries + 1):
            try:
                response = await provider.generate(
                    prompt=prompt,
                    model=model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_schema=response_schema
                )
                
                # Log usage
                await self._log_usage(provider.provider_name, model, task_type, estimated_tokens)
                return response
            except Exception as e:
                last_error = e
                logger.warning(f"Provider {provider.provider_name} failed on attempt {attempt+1}: {e}")
                
        # If we exhausted retries on the primary provider, force a failover
        provider.record_error()
        logger.error(f"Failing over after provider {provider.provider_name} failed completely.")
        
        # Select fallback provider (temporarily mark the primary as unhealthy in our instance)
        provider._circuit_open = True 
        fallback_provider, fallback_model = await self._select_provider(task_type)
        if fallback_provider.provider_name == provider.provider_name:
            raise Exception(f"All providers failed. Last error: {last_error}")
            
        # Try once with fallback
        try:
            response = await fallback_provider.generate(
                prompt=prompt,
                model=fallback_model,
                temperature=temperature,
                max_tokens=max_tokens,
                response_schema=response_schema
            )
            await self._log_usage(fallback_provider.provider_name, fallback_model, task_type, estimated_tokens)
            return response
        except Exception as e:
            fallback_provider.record_error()
            raise Exception(f"Fallback provider {fallback_provider.provider_name} also failed: {e}")

    async def embed(self, texts: list[str]) -> list[list[float]]:
        # Using Gemini for embedding consistently, or a fallback.
        # This keeps the existing embed signature working for Phase 5/6.
        provider = self.providers["gemini"]
        if not provider._key:
            return [[0.1] * 768 for _ in texts]
            
        from google import genai
        try:
            client = genai.Client(api_key=provider._key)
            result = await client.aio.models.embed_content(
                model='text-embedding-004',
                contents=texts,
            )
            return [e.values for e in result.embeddings]
        except Exception as e:
            logger.error(f"Error embedding texts: {e}")
            raise e
