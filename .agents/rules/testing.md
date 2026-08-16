# Testing Rules

## The Golden Rule
- **Never implement a feature without a test.** 

## Test Requirements
- **Frontend (E2E):** Every user-facing feature must have at least one happy-path Playwright test.
- **Frontend (Unit):** Write at least one unit test (Vitest) for every non-trivial function.
- **Backend (Integration/Unit):** Write at least one integration test (pytest) per API endpoint.

## Independence
- Every phase must be runnable and demoable in isolation using mock data if its upstream dependency isn't built yet.
