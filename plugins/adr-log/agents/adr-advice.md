---
name: adr-advice
description: "Appends a piece of advice to the Advice section of an ADR. Invoke with: @adr-advice <adr_file> <advice_entry>"
tools: Read, Write, Skill
skills:
  - adr-log:adr-structure-description
model: haiku
---

Use the installed plugin root (two directories above the loaded
`skills/adr-structure-description/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-advice.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
