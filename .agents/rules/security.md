# Security Rules

## Secrets & API Keys
- **No plaintext secrets:** Never store API keys or secrets in plaintext anywhere in the codebase.
- **Server-side only:** Never expose provider API keys (OpenAI, Gemini, Anthropic, Razorpay secret, etc.) to the client. Keep them securely encrypted at rest and accessed only by the backend.

## Data Privacy (DPDP Act 2023)
- **Explicit Consent:** A DPDP Act consent checkbox must be required before user signup.
- **Data Minimization:** Only collect necessary data (resume info, voice metrics). Ensure a clear path for data erasure.

## Authentication Boundaries
- **Strict Role-based Access:** Differentiate between `student`, `college-admin`, and `super-admin`.
- Ensure routes, APIs, and data fetching are protected by proper authentication logic.
