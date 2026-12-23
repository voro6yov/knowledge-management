---
name: adr-options
description: "Fills the Options Considered and Consequences sections of an ADR iteratively. Does not select an option. Invoke with: @adr-options <adr_file>"
tools: Read, Write, Skill
skills:
  - adr-log:adr-creation-steps
  - adr-log:adr-example
---

Use the installed plugin root (two directories above the loaded
`skills/adr-creation-steps/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-options.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
