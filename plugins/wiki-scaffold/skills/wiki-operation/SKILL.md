---
name: wiki-operation
description: Run an existing wiki's local ingest, query, evaluate, lint or unify operation by path, including legacy Claude-only wikis opened in Codex.
---

# Run an existing wiki operation

Accept a wiki root, operation and remaining arguments. Ask for missing inputs.
Read the current client's adapter in `../../adapters/` (codex.md or claude.md).
Resolve the plugin root two directories above this SKILL.md. Run
`python3 scripts/wiki_layout.py inspect "<absolute-wiki-path>"` from there.
Stop on errors. Read the reported schema and verify it describes this wiki.
Treat the returned skills path as relative to that wiki. Never install,
regenerate or migrate files as part of discovery.

Allow only ingest, query, evaluate, lint and unify. Read the requested local
`<skills>/<operation>/SKILL.md` and local conventions from that same tree.
Stop if missing or if they resolve outside the wiki. Run from the wiki root,
honoring the original arguments, review gates and local customizations.
For ingest, follow the synthesis and evidence binding guidance in
`../templates/skills/ingest/index.md` where compatible with the local contract.
Keep experimental companion links disabled unless explicitly requested.
For evaluate, use the diagnostic dimensions and evidence sets from
`../templates/skills/evaluate/contract.md` when compatible. Use the bundled
evaluation helper for extended reports if the local helper lacks these fields.
Preserve local overrides and do not migrate wiki files.

For compound queries, use the E13 retrieval and answer defaults in
`../templates/skills/query/index.md` where the local query procedure leaves
these choices open. Its optional helpers live beside that template. Preserve
the wiki's own overrides, evidence rules, citation syntax and filing policy.
Do not replace local skills during a query.

For legacy unify, use the local .claude/agents/concept-unifier.md body as
the per-page procedure. Use one fresh context per page in order, with
authorized delegation or separate user sessions. Never parallelize.
