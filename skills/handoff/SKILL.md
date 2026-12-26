---
name: handoff
description: >-
  Inventory a long chat and save what matters to durable storage before the
  chat is condensed, a new chat or agent is started, or context would otherwise
  be lost. Use when the user asks for a handoff, says "prep for clear", or wants
  context saved out of a long conversation.
---
# Handoff

Goal: move everything that matters out of this conversation into durable places, with the user's approval, so it survives automatic condensing of long chats, a move to a new chat or agent, or a reset.

## Ground rules
- Read-only until the user says go. Do not save, edit, commit, or push anything before approval.
- Never delete, reset, or clear anything yourself.
- Never commit or push code. Only touch docs or files the user approved item by item.
- No new work: this run only inventories and saves context.
- Keep it short and plain. Put the actual answers in your messages, not only in your reasoning.

## Steps
1. **Inventory the chat.** Read back through this conversation, including earlier parts beyond the current summary if available, and list what exists only in the chat:
   - Open threads and work in progress (what's next, what it waits on)
   - Decisions made and still pending, with dates
   - Standing rules or preferences the user gave in conversation
   - Key identifiers: branch names, file paths, IDs, confirmation numbers, links
   - Promises or offers you made that are still open
2. **Check what's already durable.** Compare the inventory against durable storage: saved memory, docs, repo files, task lists, routines, and skills. Drop anything already saved accurately, and flag anything saved but out of date.
3. **Show the handoff plan.** Send one compact message that groups items by where each would go: memory (rules, decisions, project state), docs or files (only if a doc is the natural home), tasks, or nothing (no longer relevant). Also list stale saved facts you'd correct. End by asking for go. Change nothing yet.
4. **Apply on go.** Save the approved items to the places named in the plan. Correct stale facts by replacing them, not by leaving both versions. Edit docs or files only for items approved specifically. Apply the user's edits to the list in the same pass.
5. **Confirm.** Reply with a one-line confirmation of what was saved, then a short restart note in a code block the user can paste into a fresh chat, like: "Picking up after a handoff on <date>. Check <durable location> for <project>; next up is <item>."
