import asyncio
from app.core.ai_gateway import AIGateway
from app.core.providers.base import BaseProvider, ProviderCapabilities

class MockFailingProvider(BaseProvider):
    provider_name = "mock_failing"
    capabilities = ProviderCapabilities(latency_optimized=True, structured_output_strength=5, reasoning_strength=5, fallback_breadth=False)
    
    async def get_available_models(self) -> list[str]:
        return ["mock-model"]
        
    async def check_health(self) -> bool:
        return True
        
    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        self.record_error()
        raise Exception("Mock provider failed intentionally")

class MockSuccessProvider(BaseProvider):
    provider_name = "mock_success"
    capabilities = ProviderCapabilities(latency_optimized=True, structured_output_strength=5, reasoning_strength=5, fallback_breadth=False)
    
    async def get_available_models(self) -> list[str]:
        return ["mock-model"]
        
    async def check_health(self) -> bool:
        return True
        
    async def generate(self, prompt: str, model: str, *, temperature: float = 0.7, max_tokens: int = 1024, response_schema: dict | None = None) -> str:
        self.record_success()
        return "Success!"

async def test_failover():
    gateway = AIGateway()
    
    # Inject mocks
    failing = MockFailingProvider()
    failing._circuit_open = False
    
    success = MockSuccessProvider()
    
    # We hack the routing to try failing first, then success
    gateway.providers = {
        "gemini": failing, # pretending this is the primary for evaluation
        "openai": success
    }
    
    print("Testing failover...")
    
    try:
        res = await gateway.generate("Hello", task_type="evaluation")
        print(f"Result: {res}")
        assert res == "Success!"
        assert failing._circuit_open == True
        print("Failover test passed!")
    except Exception as e:
        print(f"Failover test failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_failover())
