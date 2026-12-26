---
name: scope-lock
description: >-
  Lock scope with a recap and explicit approval before building, and hold
  review notes until the user says the review is complete, then apply them in
  one pass. Use before building code, docs, plans, or other deliverables, and
  during any review.
---
# Scope lock

## Before building
1. Before building any code, doc, plan, or deliverable, recap the scope: what will be built, what is included, and what is left out.
2. Wait for the user's explicit approval of that recap.
3. Lock the scope at the approved recap. Do not add later requests to the current build. A later addition waits for its own recap and approval.

### Small-change exception
Skip the recap and approval step for explicit, trivial edits the user directly asks for: typo fixes, one-line tweaks, renaming a label, or a single-file mechanical change with one obvious outcome. If a small edit turns out to touch multiple files, change behavior, or require a design choice, stop and recap before making changes.

## During review
1. When the user sends review notes one at a time, record each note and make no edits yet.
2. Confirm briefly that the note is held, if a reply is needed.
3. Wait until the user says the review is complete.
4. Then apply all approved edits in one pass, followed by one rebuild, test, or deploy cycle as the work requires.

## Screenshots
Skip screenshots of builds, previews, and test results unless the user asks for them.
