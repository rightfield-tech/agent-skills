---
name: ui-unslop
description: >-
  Audit a web app or site's UI and remove AI-generated clutter, visual noise,
  excess copy, and layout inconsistencies. Use when auditing or cleaning up a
  web UI, or when the user asks to ui-unslop a screen or app.
---
# UI unslop

Audit a web app or site to remove generic AI-generated UI clutter and tighten visual hierarchy. Inspect actual source code, shared components, styles, and layouts.

## Workflow
1. Audit only first. Do not edit files until the user approves the scope.
2. Skip screenshots unless the user explicitly asks for them.
3. Preserve existing functionality, business logic, brand identity, and accessibility. Do not introduce a new design system or extra dependencies.
4. Present findings grouped by screen or shared component, prioritized by usability impact. For each item, state what is wrong, why it hurts the user, and the concrete change.
5. Once approved, fix shared components at their source, delete obsolete styles and dead code left behind, and run existing builds and tests.

## 1. Remove unnecessary text
- Cut every sentence a user can complete their task without.
- Remove redundant descriptions, repeated headings, sublabels, and filler helper text. Keep helper text only when needed for completion or error recovery.
- Use plain customer language and one consistent term per concept. Remove internal engineering or database terms.
- Show each piece of information once per screen.
- Replace generic button labels like "Submit" with specific actions.
- Remove decorative eyebrow labels, unnecessary uppercase, zero-padded numbering, slogans, and "X, not Y" contrast lines.
- Do not join unrelated metadata with dots or pipes. Separate it with layout and spacing.

## 2. Eliminate visual noise
- Cut unnecessary cards, nested cards, and nested borders. Use the fewest borders needed to show structure.
- Remove decorative colored left borders.
- Reserve badges for exceptions, warnings, or states that need attention. Remove badges on default states or ordinary metadata.
- Remove unnecessary gradients, glows, heavy shadows, pulsing dots, and generic sparkle icons. Keep icons only when they aid recognition or signal an action.
- Cut non-actionable KPI tiles, counters, timestamps, and sharing controls.
- Hide sections irrelevant to the current context. Show actionable empty states only when the user can supply the missing data.

## 3. Fix layout and hierarchy
- Give every screen one clear visual anchor and an obvious primary action.
- Keep related items close and widen gaps between unrelated groups. Put controls right beside what they affect.
- Check that primary content sits above the fold on a 14-inch laptop and verify layouts from 1440px down to 390px mobile.
- Give sibling controls consistent heights and alignment. Trim oversized headers and artificial whitespace that forces extra scrolling.
- Prevent layout shifts on hover, tap, selection, or loading. Never change font weight on selection if it shifts neighbors.

## 4. Tighten typography and spacing
- Use a small, consistent type scale and existing design tokens instead of arbitrary margins and padding.
- Cut unnecessary bold text and avoid different font sizes for items of equal weight.
- Keep border radii consistent across equivalent components.
- Use monospace only for code, commands, identifiers, or established tabular themes. Align numbers consistently in tables.
- Check text contrast and readability without sacrificing information density.

## 5. Fix interactions and states
- Make navigable rows and cards clickable across their full area, with a visible cue before hover, while keeping keyboard access and independent row actions intact.
- Use one filled primary button per view where possible, with clear distinction between primary, secondary, and destructive actions.
- Avoid nested modals. Prefer inline interactions, drawers, or dedicated views.
- Use a single accurate loading skeleton instead of chained spinners, and never flash an empty state while data is loading.
- Prevent accidental duplicate submissions and cut animations that delay interaction.

## 6. Standardise across the app
- Inventory and reuse existing shared components before adding new ones, and merge duplicates.
- Apply fixes consistently across sibling pages, headers, navigation, and interactive states (hover, focus, disabled, selected, error).
- Keep icon style, size, and stroke width consistent, and preserve accessible names on icon-only controls.
- Remove decorative charts that give no actionable insight.

## Final sanity check
Before presenting the audit (and again after approved edits), check every screen against three questions:
1. Can a user understand this screen within five seconds?
2. Is the next action immediately clear?
3. Can anything else be removed without losing usefulness?

---
Inspired by @Sujay__Raj's X post: https://x.com/Sujay__Raj/status/2136447337807429837
