# agent-skills

Reusable agent skills maintained by RightField Technologies. A skill is a folder with a `SKILL.md` file: instructions an agent loads when a task matches the skill's description. The format follows the [Agent Skills specification](https://agentskills.io/specification).

## Layout

```text
agent-skills/
├── README.md
├── LICENSE
└── skills/
    └── <name>/
        └── SKILL.md
```

## Install

### Agent Skills directory

Copy the skill folders you want into a directory your agent reads. Many agents read `.agents/skills/` in a project, or `~/.agents/skills/` for personal skills. Some agents use `.github/skills/` or `.claude/skills/` instead, so check your agent's docs.

```bash
git clone https://github.com/rightfield-tech/agent-skills.git
mkdir -p .agents/skills
cp -R agent-skills/skills/bro agent-skills/skills/unslop .agents/skills/
```

For personal skills, copy into `~/.agents/skills/` instead of `.agents/skills/`.

### Manual copy

If your agent does not load a skills directory, copy a skill's `SKILL.md` into wherever that agent keeps its instructions, or paste the file into the chat and ask the agent to follow it.

## Skills

| Skill | What it does |
| --- | --- |
| [bro](skills/bro/SKILL.md) | Restates the last message in plain language with no jargon. |
| [unslop](skills/unslop/SKILL.md) | Edits copy to remove AI-sounding writing patterns. |
| [ui-unslop](skills/ui-unslop/SKILL.md) | Audits a web UI and removes clutter, visual noise, and excess copy. |
| [guided-discovery](skills/guided-discovery/SKILL.md) | Asks multiple-choice rounds to pin down, describe, or brainstorm something the user can't quite name. |
| [decision-cards](skills/decision-cards/SKILL.md) | Asks the user to choose with decision cards, or lettered plain-text options, for fast low-typing feedback. |
| [handoff](skills/handoff/SKILL.md) | Inventories a long chat and saves what matters to durable storage, with approval, before context is lost. |
| [free-time](skills/free-time/SKILL.md) | Runs bounded, budget-capped autonomous research sessions that write notes only. |
| [scope-lock](skills/scope-lock/SKILL.md) | Recaps and locks scope before building, and batches review notes into one pass. |
| [plain-spec](skills/plain-spec/SKILL.md) | Writes rules and specs in light Simplified Technical English so each rule has one reading. |
| [final-pass](skills/final-pass/SKILL.md) | Reviews a deliverable for what would break its first real use, then stops. |
| [md-to-docx](skills/md-to-docx/SKILL.md) | Converts Markdown to Word with Pandoc without mangling currency or adding an unwanted table of contents. |
| [html-to-pdf](skills/html-to-pdf/SKILL.md) | Renders a print-ready single-page PDF brief from HTML and CSS with headless Chrome. |

## License

MIT. See [LICENSE](LICENSE).

## Credits

- `bro` and `unslop` are adapted from [pstack](https://github.com/cursor/plugins/tree/main/pstack) by Lauren Tan, MIT License, Copyright (c) 2026 Lauren Tan.
- `ui-unslop` is inspired by [@Sujay__Raj's post on X](https://x.com/Sujay__Raj/status/2136447337807429837).
