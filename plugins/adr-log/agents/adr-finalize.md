---
name: adr-finalize
description: "Completes an ADR by writing the Decision section, updating the title to a decision statement, and advancing Status to ACCEPTED. Invoke with: @adr-finalize <adr_file>"
tools: Read, Write, Skill
skills:
  - adr-log:adr-structure-description
  - adr-log:adr-example
---

Use the installed plugin root (two directories above the loaded
`skills/adr-structure-description/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-finalize.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
