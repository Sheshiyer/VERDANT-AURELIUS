UI Refactoring Decisions and Rationale

Summary
We refactored the playground UI to align with atomic design, WCAG 2.1 AA accessibility, and mobile-first responsiveness, while keeping the single-file structure lightweight.

Key Changes
1) Accessibility
- Added skip link for keyboard users
- Applied :focus-visible outlines for all focusable elements
- Annotated roles: header (banner), main, aside (navigation), lists and listitems
- Prompt editor explicitly role="textbox" with aria-multiline
- Theme toggle uses aria-pressed state
- Stage tree supports keyboard activation (Enter/Space)

2) Mobile-first
- Ensured single-column layout below 960px
- Increased button tap targets and padding below 480px

3) Environment validation
- Backend endpoint /api/env/validate and startup warnings
- Header now surfaces env validation status

4) Testing and CI
- Added Playwright E2E tests: header/theme, models list, chat default model, pipeline execution
- Simple performance benchmarks for health/models/pipeline
- GitHub Actions workflow to run tests in CI

5) Documentation
- setup_env.md updated with DEFAULT_MODEL
- New style_guide.md describing components, tokens, interactions

Rationale
- Atomic design improves maintainability by clarifying responsibilities and promoting reuse
- WCAG compliance broadens accessibility and reduces usability barriers
- Mobile-first ensures the app is usable on constrained viewports from the outset
- Automated testing and CI provide regression protection and reproducibility

Follow-ups
- Consider componentizing UI into separate HTML partials or a lightweight framework if future complexity grows
- Expand keyboard support for the stage tree (arrow key navigation)
- Tighten performance thresholds after additional optimizations
