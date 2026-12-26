---
name: md-to-docx
description: >-
  Convert Markdown to a clean Word (.docx) document with Pandoc without
  mangling currency, breaking cross-document links, or adding an unwanted table
  of contents. Use when converting Markdown files to .docx.
---
# Markdown to Word

Convert Markdown to `.docx` with Pandoc, and avoid the common failures below.

## Steps
1. Copy the source Markdown to a temporary working file (for example `/tmp/input-clean.md`) so the original Markdown stays untouched.
2. In the working copy, rewrite relative links to other Markdown documents as plain section references, for example "see Pricing" instead of `[Pricing](pricing.md)`, because those links do not resolve inside the Word file.
3. Count the `$` characters in the working copy and note the count.
4. Convert the working copy with dollar math parsing disabled, so currency such as `$5,000` is not read as LaTeX math:

   ```bash
   pandoc /tmp/input-clean.md -f markdown-tex_math_dollars -o output.docx
   ```

   Do not pass `--toc` unless the user asks for a table of contents.
5. Extract the text of the `.docx` and count `$` again. The count must match the working copy. If it does not, find the mangled amounts and fix the conversion.
6. Check tables and lists in the output: header rows, column alignment, nested lists, and numbering.
7. Remove the temporary working copy, then report the output path and the dollar-sign check result.
