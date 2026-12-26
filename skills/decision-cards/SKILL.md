---
name: decision-cards
description: >-
  Ask the user to choose with interactive decision cards, or with a lettered
  plain-text fallback, so they can give rapid feedback with little typing. Use
  whenever you need the user to pick an option, approve a scope, or answer a
  short question.
---
# Decision cards

Goal: let the user answer with a tap or a short letter instead of typing a sentence.

## Before the choice
1. Send the explanation first: your recommendation, the reasoning, or the scope recap. The user should read it before choosing.
2. Send the card, or the plain-text choices, after that explanation, as a separate message. Do not bury the explanation inside the card prompt.
3. Before sending the card, check that the explanation was actually sent in this turn. Drafted but unsent text does not count. If it was not sent, send it now, then the card.

## Interactive cards
Use this when the agent can show decision cards, question widgets, or buttons.
- Make the card self-contained: a short prompt and option labels that make sense on their own, so the user can still decide if the explanation is missing.
- Keep option labels short and mutually exclusive.
- Always include a custom-answer option, even for yes/no or other binary choices, and on every step of a multi-step card.
- Put the card last. It ends the turn.

## Plain-text fallback
Use this when the agent or channel cannot show interactive cards.

Send the explanation, then the choices in this form:

```text
A) First option
B) Second option
C) Third option
Other: type your own
```

Tell the user they can reply with a letter, such as "B", or type their own answer. Accept a letter, the option text, or a typed answer.

## After the answer
Act on the choice. If the user typed their own answer, treat it as the decision and do not force it back into the listed options.
