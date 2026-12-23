---
name: adr-context
description: "Fills the Context section of a DRAFT ADR and updates the title to question form. Invoke with: @adr-context <adr_file> [context_notes]"
tools: Read, Write, Skill
skills:
  - adr-log:adr-creation-steps
---

Use the installed plugin root (two directories above the loaded
`skills/adr-creation-steps/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-context.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
