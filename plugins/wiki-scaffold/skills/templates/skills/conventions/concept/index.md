---
name: concept
description: How to author a concept page — the spine of the KB. Frontmatter, the canonical section order (What it is / Relationships / Across sources / Tensions / My take), voice separation, granularity, and the maturity lifecycle (authoring + lint).
user-invocable: false
---

# Concept pages

**Applies to:** `concepts/<kebab>.md`

> A concept page captures exactly **one idea** and is the unit the whole KB compounds around. Sources come and go; concepts accrete angles. Keep each page about a single idea, in source-voice, with your own opinions fenced into a `> My take:` callout, and connect it to useful neighbours at the appropriate scope.

## Conventions

### One idea per page, kebab-case filename

- **Rule:** Each concept page is one idea — a single concept of one `kind` (from the registry in `AGENTS.md`). Filename is the kebab-case concept name. If a page starts covering two ideas, split it and link the halves.
- **Lint:** flag a concept page whose body clearly describes two distinct ideas (two unrelated `## What it is` paragraphs) — propose a split.

### Frontmatter

Use the concept keys in `AGENTS.md`. Select a registered kind and initialize
maturity from its Maturity section. If declared, keep `sources` synchronized
with the source links in Across sources. Lint missing declared fields, invalid
states and unresolved source links.

### Canonical section order

- **Rule:** Sections, in this order: `# <Name>` + a one-sentence plain-language definition; `## What it is` (the synthesized core — typically 2–4 sentences for a simple new page, expanding into a fuller *idea-organized* treatment as sources accrue; source-voice; **all** cross-source synthesis lives here); `## Relationships` (typed, reciprocal — see [relationships/](../relationships/)); `## Across sources` (**thin provenance** — one bullet per source, each its distinct angle in ≤2 sentences; never a per-chapter ledger or a home for synthesis); `## Tensions & open questions`; an optional owner-supplied `> My take:` callout. Omit `## Tensions` only if there genuinely are none; never omit `## Relationships` or `## Across sources`.
- **Shape:**
  ```markdown
  # <Concept>
  <one-sentence definition>

  ## What it is
  <2–4 sentences, neutral>

  ## Relationships
  <registered verb> :: [[target]]

  ## Across sources
  - [[source]] — <angle>

  ## Tensions & open questions
  - <unresolved>

  > My take: <opinion>
  ```
- **Lint:** flag a concept missing `## Relationships` or `## Across sources`; treat the `> My take:` callout as canonical (do not flag it as informal).

### Voice separation

- **Rule:** `## What it is` and `## Across sources` are **source-voice** — neutral, attributable. All opinion, heuristics, and war stories go in the `> My take:` callout. Never blend them.
- **Lint:** flag first-person opinion ("I think", "in my experience") appearing outside a `> My take:` callout — move it in.

### Synthesis in the body, provenance in `## Across sources`

- **Rule:** As a concept gains sources, the synthesis of what they jointly say belongs in **`## What it is`** — which may grow past the initial 2–4 sentences into a fuller, *idea-organized* treatment (organized by sub-idea, **never** source-by-source). **`## Across sources` stays thin provenance**: one bullet per source (matching `sources` when declared), each naming that source's distinct contribution in ≤2 sentences. It is **not** a per-chapter ledger, and cross-source comparison ("X frames it as A, Y as B") is *synthesis* — it lives in the body, not in a bullet. Three page shapes scale this, and unification compresses by **fusion and delegation, never by dropping substance** (relocate named examples, numbers, and distinctions — up into the body, or down into a child — don't delete them):
  - **cohesive** — one big idea, usually one source; its links are inputs/relations, not sub-parts. The long body is **earned** — don't cut it; `## Across sources` is a one-line pointer.
  - **cluster** — several sources, no specialization children; fuse their angles into the body, keep one provenance line per source.
  - **hub** — several sources *and* it re-explains child concepts that have their own pages; additionally **delegate** that detail to the child (link + one synthesizing clause), after confirming the detail lives there.
- **Claim attribution.** Keep each material claim traceable to its source and available locator in the body when shortening the ledger. Preserve scope, numbers, uncertainty and disagreements. Distinguish original evidence, dependent retellings and reviewer interpretation. Repetition alone adds no independent support. Never infer a chapter or strengthen an attribution beyond the evidence.
- **Lint:** flag an `## Across sources` bullet that runs to a paragraph, recaps a source chapter-by-chapter, or carries cross-source comparison — that's accretion drift; the repair is to lift the synthesis into `## What it is` and reduce the bullet to provenance. When `sources` is declared, flag `#bullets > #sources` (per-chapter ledger). Do **not** flag a long `## What it is` on a developed page — a fuller synthesized body is canonical. This repair is exactly what `/unify` and the `concept-unifier` agent perform.

### Granularity follows the reader's task

- **Rule:** Give an independent reusable question a page with enough context
  to answer it. Use a subsection for a related subquestion and enrich an
  existing passage for evidence, conditions, examples or exceptions. Keep
  independently changing constraints or relationships at their proper scope.
  A single source can justify a page. No quota of pages, sources or links.
- **Lint:** A short isolated page merits inspection. Keep it if it answers
  an independent question. Surface missing entry points without inventing edges.

### Maturity lifecycle

Apply the initial value, transition rules and review guidance in `AGENTS.md`.
Preserve a valid current state unless a declared transition applies. Report
unknown values for review instead of silently resetting them.

## Pitfalls

- **Stub concepts.** A page with a title and nothing else. Either enrich (definition and supported content) or fold into a richer concept.
- **Two ideas, one page.** Split on the seam and link.
- **Opinion leakage.** Editorializing in `## What it is`. Move it to `> My take:`.
- **Orphan concept.** No inbound links — wire it from a source's `## Filed into` or a neighbour's relationships, or it's invisible.
- **Accretion ledger.** `## Across sources` swollen into per-chapter walls while `## What it is` stayed thin — the synthesis leaked into the provenance section. Lift it into the body; reduce `## Across sources` to one provenance line per source. (`/unify` automates this.)
