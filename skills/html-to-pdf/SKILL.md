---
name: html-to-pdf
description: >-
  Build a clean, print-ready single-page PDF brief from HTML and CSS with
  headless Chrome or Chromium, and verify it fits on one page. Use when making
  a one-page PDF summary, snapshot, or brief.
---
# HTML to PDF

Render a one-page PDF brief from HTML and CSS with headless Chrome or Chromium.

## Page setup
Set the page size and margins in CSS, and keep backgrounds:

```css
@page {
  size: Letter;
  margin: 0.5in;
}

html {
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
```

- Control overflow: set explicit widths, avoid fixed heights that clip content, and keep content inside the printable area.
- Tighten spacing, font size, or content before letting the brief spill onto a second page.
- Use `break-inside: avoid` on blocks that should not split.

## Render
```bash
google-chrome --headless --disable-gpu --no-pdf-header-footer --print-to-pdf=brief.pdf brief.html
```

Use `chromium` if that is the installed binary. `--no-pdf-header-footer` removes the browser's date, URL, and page-number headers.

## Verify
```bash
pdfinfo brief.pdf | grep Pages
```

The page count must be 1. If it is 2 or more, reduce spacing or content and render again. Check that colors and backgrounds printed, and that nothing is clipped at the margins.
