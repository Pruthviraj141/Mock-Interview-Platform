import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.database import Base, engine
from main import app
from app.models.user import User

@pytest_asyncio.fixture(autouse=True)
async def db_setup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client

@pytest.mark.asyncio
async def test_signup_and_login(async_client):
    # Signup without consent should fail
    resp = await async_client.post("/api/v1/auth/signup", json={
        "name": "Test User",
        "email": "test@test.com",
        "password": "pass",
        "dpdp_consent": False
    })
    assert resp.status_code == 400
    
    # Successful signup
    resp = await async_client.post("/api/v1/auth/signup", json={
        "name": "Test User",
        "email": "test@test.com",
        "password": "pass",
        "dpdp_consent": True
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()
    token = resp.json()["access_token"]
    
    # Me endpoint
    resp2 = await async_client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert resp2.status_code == 200
    assert resp2.json()["email"] == "test@test.com"

@pytest.mark.asyncio
async def test_webhook_idempotency(async_client):
    import json
    import hmac
    import hashlib
    from app.core.billing_provider import RazorpayBillingProvider
    
    provider = RazorpayBillingProvider()
    
    # We will just test that the endpoint returns 200 and handles the event, even if we don't have full data setup.
    # Because we test idempotency by sending same request twice.
    payload = {
        "event": "subscription.charged",
        "payload": {
            "subscription": {
                "entity": {
                    "id": "sub_test123"
                }
            }
        }
    }
    payload_bytes = json.dumps(payload).encode('utf-8')
    
    signature = hmac.new(
        provider.webhook_secret.encode('utf-8'),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()
    
    # First call
    resp = await async_client.post("/api/v1/billing/webhook/razorpay", 
                                   content=payload_bytes,
                                   headers={"X-Razorpay-Signature": signature})
    assert resp.status_code == 200
    
    # Second call (idempotent)
    resp2 = await async_client.post("/api/v1/billing/webhook/razorpay", 
                                   content=payload_bytes,
                                   headers={"X-Razorpay-Signature": signature})
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "ok"
