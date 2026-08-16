import asyncio
from app.database import AsyncSessionLocal
from app.models.config import PlatformConfig
from sqlalchemy.future import select

async def main():
    async with AsyncSessionLocal() as session:
        configs = {
            "route_realtime_reasoning": "groq:llama3-8b-8192,gemini:gemini-2.5-flash,openai:gpt-4o-mini",
            "route_structured_extraction": "gemini:gemini-2.5-flash,openai:gpt-4o,anthropic:claude-3-5-sonnet-20240620",
            "route_evaluation": "gemini:gemini-2.5-flash,openai:gpt-4o,anthropic:claude-3-5-sonnet-20240620",
            "route_general": "gemini:gemini-2.5-flash,openai:gpt-4o-mini,openrouter:openai/gpt-4o-mini",
            "default_model_groq": "llama3-8b-8192",
            "default_model_gemini": "gemini-2.5-flash",
            "default_model_openai": "gpt-4o-mini",
            "default_model_anthropic": "claude-3-haiku-20240307",
            "default_model_openrouter": "openai/gpt-4o-mini",
        }
        for k, v in configs.items():
            res = await session.execute(select(PlatformConfig).filter(PlatformConfig.key == k))
            cfg = res.scalars().first()
            if cfg:
                cfg.value = v
            else:
                session.add(PlatformConfig(key=k, value=v))
        await session.commit()
        print("Config seeded.")

if __name__ == "__main__":
    asyncio.run(main())
