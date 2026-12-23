---
name: wiki-scaffolder
description: "Writes a fresh LLM-maintained knowledge base to disk from a ratified ontology spec — directory skeleton (raw/ concepts/ sources/ …), a GENERATED AGENTS.md (page types, kind registry, relationship vocabulary, frontmatter schema, operations), README.md, empty index.md/log.md, .gitignore, the copied+injected operating skills/conventions, then git init. Non-interactive: its final message is the tree + summary the caller relays. Invoke with: @wiki-scaffold:wiki-scaffolder <target-dir> <ontology-spec>"
tools: Read, Write, Bash
model: sonnet
skills:
  - ontology-spec
  - templates
---

Use the installed plugin root (two directories above the loaded
`skills/ontology-spec/SKILL.md`, or the parent of this agent's directory).
Read `workflows/wiki-scaffolder.md` there and execute it with the supplied arguments.
Resolve workflow references relative to that file. If unavailable, stop and report the missing file.
