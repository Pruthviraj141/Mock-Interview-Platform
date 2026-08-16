# Architecture Rules

## Layering
- **Frontend (apps/web):** Next.js App Router. State management via TanStack Query and Zustand.
- **Backend (apps/api):** FastAPI. Contains business logic, interview orchestration (LangGraph), and AI Gateway.
- **Shared Types (packages/shared-types):** Contains TS and Python types/schemas used across boundaries.

## Provider-Agnostic Core
- **Never call a provider directly** from business logic. Always use a gateway interface.
  - E.g., Use `AIGateway.generate()` instead of `gemini.generate()`.
  - Use `VoiceProvider` interface for realtime audio.
  - Use `BillingProvider` interface for payments.

## Responsibilities
- AI/Voice/Billing implementation details must be contained within their specific gateway/provider modules.
- New code must be placed in the appropriate layer according to its responsibility.
