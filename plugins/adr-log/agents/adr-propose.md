---
name: adr-propose
description: "Provisionally selects one option in an ADR, updates Consequences language, and advances Status to PROPOSED. Invoke with: @adr-propose <adr_file>"
tools: Read, Write, Skill
skills:
  - adr-log:adr-creation-steps
---

Use the installed plugin root (two directories above the loaded
`skills/adr-creation-steps/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-propose.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
