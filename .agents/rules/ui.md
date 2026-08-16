# UI Rules

## Aesthetic & Mood
- **Premium & Calm:** The UI must feel like a "serious tool a placement cell would trust", not a toy.
- **Colors:** Deep blue/indigo primary, with an electric teal or amber accent (used sparingly). Avoid generic SaaS grays. Neutral grays for surfaces. Muted semantic colors (red/amber/green) for scoring.
- **Typography:** One strong display font, one clean body font (e.g., Inter).
- **Spacing:** Generous whitespace on marketing pages, tighter data density on dashboards.

## Interaction & Layout
- **Mobile-First:** Ensure responsiveness down to 375px.
- **Loading States:** No unexplained loading. Always use a skeleton loader or message. Prevent layout shift on load.
- **Dark Mode:** Mandatory support for dark/low-glare themes, especially in the interview room.

## Motion
- **Purposeful Animation:** Use motion for the AI Orb, phase transitions, and progress bars. Avoid decorative-only motion.
- Use smooth CSS transforms, running at 60fps.

## Accessibility
- **WCAG AA Minimum:** Follow standard contrast and keyboard navigation practices.
