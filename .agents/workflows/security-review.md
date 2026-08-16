# Security Review Workflow

Before shipping any phase or significant change, verify the following:

- [ ] **No Secrets in Git:** Ensure `.env` and other secret files are gitignored and no plaintext keys are present in history.
- [ ] **Client-Exposed Keys:** Verify no provider API keys are bundled to the client.
- [ ] **Auth Boundaries:** Verify role-gated routes (e.g., `/college/dashboard`) correctly restrict access.
- [ ] **Dependencies:** Run dependency vulnerability checks (e.g., `pnpm audit`).
- [ ] **DPDP Compliance:** Ensure user tracking and data collection is minimized and consent flows are respected.
