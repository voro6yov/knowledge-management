---
name: relationships
description: Author and check reciprocal links using the active wiki schema.
user-invocable: false
---

# Relationships

Read Relationships in `AGENTS.md` before writing or linting. Its mapping includes
both directions. A symmetric verb maps to itself. An inverse verb is equally
valid as a starting point. If the mapping is missing or ambiguous, report it
and skip automatic changes to the affected edges.

## Authoring

In the concept's `## Relationships` section write `<verb> :: [[target]]` using
the exact registered verb. A row may have multiple targets. For each existing
target add the mapped mirror pointing back, once. If the target is missing,
record a pending mirror and report it. Do not create a page to satisfy a link.

## Context and navigation

Use a typed field only when the claim holds at the scope of both pages.
For a particular application, condition or example, link an existing
meaningful phrase in the paragraph to the destination with an alias that
preserves the visible wording. Keep the evidence and qualifications nearby.
A contextual link is directional navigation. Never infer a typed relationship
or add a reciprocal field from an inline link, provenance link or map.
Use enabled maps for multi-step routes. Leave unsupported links unresolved.

## Lint

Check every target independently. Add a missing mirror only for an unambiguous
registered edge with two existing endpoints. Flag unknown verbs or conflicting
links for review. Never substitute a similar verb or silently change semantics.
Report pending mirrors even when this wiki has no lint operation.
