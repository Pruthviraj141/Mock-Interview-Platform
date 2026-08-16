# Performance Review Workflow

Before concluding a phase, check the following performance metrics:

- [ ] **Bundle Size:** Ensure no massive regressions in the Next.js production build (`pnpm run build` in `apps/web`).
- [ ] **Database Queries:** Verify no N+1 query patterns in the backend endpoints.
- [ ] **Lighthouse:** Run Lighthouse on key frontend pages (e.g., landing page, dashboard) and capture the baseline (target: Performance >= 85, Accessibility >= 90).
- [ ] **Layout Shift:** Verify UI components do not cause cumulative layout shift (CLS) during data fetching.
