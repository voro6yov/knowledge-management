---
name: adr-init
description: "Creates a new ADR file with empty sections and DRAFT metadata from the template. Invoke with: @adr-init <decision_topic> <output_path>"
tools: Read, Write, Skill
skills:
  - adr-log:adr-template
model: haiku
---

Use the installed plugin root (two directories above the loaded
`skills/adr-template/SKILL.md`, or the parent of this agent's directory).
Read `workflows/adr-init.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
