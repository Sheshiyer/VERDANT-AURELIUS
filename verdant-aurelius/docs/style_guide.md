Verdant Aurelius UI Style Guide

Design Principles
- Atomic design: atoms (buttons, inputs, labels), molecules (toolbars, cards), organisms (sidebar, pipeline panel), templates (page layout), pages (playground)
- Mobile-first: layout stacks on small screens; tap targets >= 40px high
- Accessibility (WCAG 2.1 AA): focus-visible outlines, ARIA roles/labels, keyboard interaction for navigational lists, live regions for status updates
- Consistency: use Inter font, spacing scale 8/12/16, border radius 6–8px, color variables via CSS custom properties

Color Tokens
- --bg, --fg, --muted, --accent, --border
- Light theme overrides using [data-theme="light"]

Components
- Button (atom): default, disabled; focus-visible outline; aria-pressed for toggles
- Input/Textarea (atom): full-width, labeled; placeholder for hints
- Card (molecule): background #0e1319, 1px border, 8px radius
- Toolbar (molecule): horizontal actions with 8px gaps
- Editor (molecule): role="textbox"; contenteditable; min-height 160px
- Sidebar (organism): navigation role; Stage tree as role="list" with listitems; breadcrumbs
- Pipeline Panel (organism): controls, progress bar with fill, stage status grid
- Response Panel (molecule): preformatted preview with aria-live
- Diff Panel (organism): two textareas and result preview

Interactions
- Theme toggle: updates data-theme and aria-pressed; persists state in uiState
- Stage navigation: click and keyboard (Enter/Space) activate selection; breadcrumb updates
- Pipeline execution: Start button triggers backend; progress bar updates; status renders as live region
- Prompt workflow: editor -> send -> model response -> export

Responsive Behavior
- <=960px: single-column layout; sidebar becomes top section
- <=480px: larger button tap targets; maintain focus outline

Accessibility Checklist
- Skip link to #main content
- Header role="banner", main role="main", aside role="navigation"
- All interactive elements are keyboard operable
- Text alternatives for icons (via labels or titles)
- Live status regions: serverStatus, responsePreview, modelDetails

Usage
- Follow BEM-like class naming for new components
- Use CSS variables for color and spacing
- Prefer semantic HTML elements with ARIA annotations as needed
