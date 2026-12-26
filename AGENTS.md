# Contributing to agent-skills

Follow these rules when adding, editing, or reviewing skills in this repository.

## Layout and naming
- Put each skill in its own folder at `skills/<name>/SKILL.md`, following the [Agent Skills specification](https://agentskills.io/specification).
- Use short, memorable, lowercase hyphenated names (for example `scope-lock`, `handoff`, `plain-spec`).
- Start every `SKILL.md` with YAML frontmatter containing:
  - `name`: exact match to the parent folder name.
  - `description`: what the skill does and when to trigger it.

## Originality and attribution
- Do not mirror existing third-party skills verbatim. If an external skill is worth recommending, link to its upstream repository under **External skills we use** in `README.md` instead.
- If a skill is adapted from or inspired by someone else's work:
  - Comply with the upstream license and preserve any required license or copyright notice.
  - Add clear attribution at the bottom of the skill's `SKILL.md` (source name, author, URL, and license if applicable).
  - Add a matching entry under **Credits** in the root `README.md`.

## Portability and privacy
- This is a public repository. Never include personal names, client details, private URLs, local machine paths (such as `/home/...` or `/Users/...`), or hardcoded personal schedules, quotas, or time zones.
- Do not reference agent-specific internal tool names. Write skills so they work across any Agent Skills-compatible client.
- When a skill relies on interactive UI (such as decision cards), specify a clean plain-text fallback for clients that do not support that UI.
- When a skill uses configurable caps or budgets, provide safe suggested defaults and a first-run confirmation gate so an agent never starts uncapped.

## Quality bar
- Write in plain, direct prose with active voice and zero filler.
- Put numbered steps in true execution order.
- Never instruct an agent to mutate a user's source files in place without warning; work on a temporary copy when transforming files.
- Before committing a new or updated skill, run a first-use check (see `skills/final-pass/SKILL.md`) for missing prerequisites, ambiguous rules, or steps that would break on a fresh machine.

## README sync
- Whenever a skill is added, renamed, or removed, update the **Skills** table in `README.md`.
- Keep the **Skills** table in `README.md` strictly alphabetical by skill name.
