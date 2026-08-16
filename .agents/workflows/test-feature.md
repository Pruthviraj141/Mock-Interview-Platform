# Test Feature Workflow

Follow these steps to run the test suite and verify "green" status.

## Frontend (`apps/web`)
1. Run linting: `pnpm run lint`
2. Run unit tests (if applicable): `pnpm run test`
3. Run E2E Playwright tests: `pnpm run test:e2e`

## Backend (`apps/api`)
1. Ensure virtual environment is active.
2. Run pytest: `pytest`

## Failure Protocol
- If a test fails, **fix the underlying issue.**
- Do not skip, `.skip`, or comment out a test merely to pass the suite.
- Re-run the specific failing test after your fix, then the whole suite to ensure no regressions.
