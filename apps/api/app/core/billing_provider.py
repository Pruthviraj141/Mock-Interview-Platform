from abc import ABC, abstractmethod
import hmac
import hashlib
import os

class BillingProvider(ABC):
    @abstractmethod
    async def create_checkout_session(self, user_id: str, plan_id: str) -> dict:
        pass

    @abstractmethod
    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        pass

class RazorpayBillingProvider(BillingProvider):
    def __init__(self):
        self.key_id = os.getenv("RAZORPAY_KEY_ID", "rzp_test_stub")
        self.key_secret = os.getenv("RAZORPAY_KEY_SECRET", "stub_secret")
        self.webhook_secret = os.getenv("RAZORPAY_WEBHOOK_SECRET", "stub_webhook_secret")

    async def create_checkout_session(self, user_id: str, plan_id: str) -> dict:
        # Mocking razorpay SDK call
        return {
            "order_id": "order_stub_123",
            "key": self.key_id,
            "amount": 99900,
            "currency": "INR"
        }

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        expected = hmac.new(
            self.webhook_secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

class StripeBillingProvider(BillingProvider):
    async def create_checkout_session(self, user_id: str, plan_id: str) -> dict:
        raise NotImplementedError("Stripe not implemented")

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        raise NotImplementedError("Stripe not implemented")

def get_billing_provider() -> BillingProvider:
    return RazorpayBillingProvider()
