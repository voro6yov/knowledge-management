---
name: lint
description: Audit the knowledge base for bookkeeping problems and fix the mechanical ones — relationship reciprocity, orphan concepts, missing contributions, invalid states, contradictions, broken wikilinks; propose domain maps for dense clusters. Use periodically or after a batch of ingests.
---
# Lint the knowledge base

Input: optional domain/tag to scope the audit (else the whole KB).

First load the **`conventions`** reference skill (`.agents/skills/conventions/`) and read each theme's **Lint** bullets — they define what is canonical (never flag) versus what to **auto-fix**. Then check, auto-fix mechanical issues, and surface judgment calls in a report:

- **Relationship reciprocity** — follow the exact mapping in `AGENTS.md` and the repair rules in `conventions/relationships/`. Flag undeclared verbs without rewriting them.
- **Section structure** (surface) — a page missing a required section for its type (a concept with no `## Relationships`, a source with no thesis or `## Filed into`). (`conventions/<type>/`)
- **Kind validity** (surface) — a concept whose `kind` isn't in the `AGENTS.md` registry; propose adding it or recategorizing. (`conventions/kinds/`)
- **Concept/category separation** (surface) — flag a page whose `kind` reads like a standalone idea that deserves its own `concept` page, or a `concept` so thin it's really a tag (the intrinsic-identity test: a real concept has a definition and answers an independent reader question). Keeping *meaning* (concepts) distinct from *filing* (kinds) is the prism's founding rule; this is where it drifts. (`conventions/kinds/`, `conventions/concept/`)
- **Orphans** (surface) — distinguish missing source references from concepts unreachable through other concepts. Check inbound and outbound paths separately. Count contextual links for navigation only. Suggest useful entry points without forcing a typed edge.
- **Missing contributions** (surface) — inspect empty Filed into sections unless coverage explains why the material stays at source level.
- **Schema** — check declared fields by page type and apply the Maturity rules in `AGENTS.md`. Report missing keys and unknown states without resetting them.
- **Contradictions** (surface) — conflicting claims across concept pages.
- **Broken wikilinks** (auto-fix when unambiguous) — fix obvious typos. Report missing destinations without fabricating pages.
- **Map proposal** (surface) — a tag/domain cluster past ~10 concepts with no `maps/` page → propose one. (`conventions/map/`)

End with a summary: counts fixed vs flagged, and recommended next actions.
