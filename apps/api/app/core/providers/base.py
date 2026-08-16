import time
import abc
from pydantic import BaseModel
from typing import Optional

class ProviderCapabilities(BaseModel):
    latency_optimized: bool = False
    structured_output_strength: int = 0
    reasoning_strength: int = 0
    fallback_breadth: bool = False

class BaseProvider(abc.ABC):
    provider_name: str
    capabilities: ProviderCapabilities
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self._error_count = 0
        self._last_error_time = 0
        self._circuit_open = False
        self._cooldown_seconds = 60

    @abc.abstractmethod
    async def get_available_models(self) -> list[str]:
        """Fetch available models dynamically from the provider API"""
        pass

    @abc.abstractmethod
    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        """Generate response with the specified model"""
        pass
        
    @abc.abstractmethod
    async def check_health(self) -> bool:
        """Lightweight health check against the provider"""
        pass

    def record_error(self):
        self._error_count += 1
        self._last_error_time = time.time()
        if self._error_count >= 3:
            self._circuit_open = True

    def record_success(self):
        self._error_count = 0
        self._circuit_open = False

    def is_healthy(self) -> bool:
        if self._circuit_open:
            if time.time() - self._last_error_time > self._cooldown_seconds:
                # Half-open state
                self._circuit_open = False
                self._error_count = 0
                return True
            return False
        return True
