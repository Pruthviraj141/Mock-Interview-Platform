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

@pytest.mark.asyncio
async def test_voice_session_and_turn(async_client):
    # Setup - need to get auth token
    resp = await async_client.post("/api/v1/auth/signup", json={
        "name": "Voice User",
        "email": "voice@test.com",
        "password": "pass",
        "dpdp_consent": True
    })
    token = resp.json().get("access_token")
    if not token:
        resp = await async_client.post("/api/v1/auth/login", json={"email": "voice@test.com", "password": "pass"})
        token = resp.json()["access_token"]
        
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Create session
    resp1 = await async_client.post("/api/v1/voice/session", json={
        "company_id": "google",
        "role": "swe"
    }, headers=headers)
    assert resp1.status_code == 200
    data = resp1.json()
    assert "session_id" in data
    assert "token" in data
    session_id = data["session_id"]
    
    # 2. Save turn
    resp2 = await async_client.post(f"/api/v1/voice/session/{session_id}/turn", json={
        "speaker": "student",
        "text": "Hello, I am ready.",
        "started_at": "2023-10-01T12:00:00Z",
        "ended_at": "2023-10-01T12:00:05Z",
        "was_interrupted": False
    }, headers=headers)
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "ok"

