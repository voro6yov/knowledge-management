---
name: templates
description: Copy, rename and fill the operating skills and agent templates for a new wiki. Internal scaffolding reference.
user-invocable: false
disable-model-invocation: true
---

# Wiki templates (copy-in payload)

**Type:** Reference / resource group (the `spec-core:modules` pattern).

This skill registers one catalog entry; the real content is the **payload** in sibling
folders — operating skills and agents that are **copied verbatim (then slot-filled) into a
scaffolded wiki**, never loaded as this plugin's own skills. They are the
*foundational ontology* layer: the domain-agnostic mechanism shared by every wiki this
plugin mints (the per-wiki domain ontology lives in the generated `AGENTS.md`).

Provenance: lifted from the reference KB at `~/dev/wiki/knowledge-base/.claude/`. The
reference copies are software-architecture-specific; these are the **generic** version and
are **free to diverge** — no byte-sync obligation back to the reference (it's an instance,
this is the template).

## Resolution rule

The scaffolder cannot rely on `${CLAUDE_PLUGIN_ROOT}` in agent Bash. Instead it resolves
`<templates_dir>` as **the directory containing this `SKILL.md`** (loading the skill reveals
its own path), then copies from `<templates_dir>/skills` and `<templates_dir>/agents`.

## Payload layout

```
<templates_dir>/
├── skills/
│   ├── ingest/index.md          (operating skill)
│   ├── query/index.md
│   ├── lint/index.md
│   ├── unify/{index.md,concept-unifier.md}
│   └── conventions/
│       ├── index.md             (umbrella)
│       ├── concept/index.md     (themes — copied verbatim)
│       ├── source/index.md
│       ├── author/index.md
│       ├── map/index.md
│       ├── kinds/index.md
│       ├── relationships/index.md
│       └── raw-books/index.md
└── agents/
    └── concept-unifier.md
```

Entry-file bodies are stored as `index.md` (not `SKILL.md`) so this plugin's loader never
registers them. They become `SKILL.md` on copy (see rename rule).

## Copy procedure (the scaffolder runs this)

1. **Select** by the spec's `operations`:
   - `ingest`, `query` — always.
   - `lint` — iff `lint ∈ operations`.
   - `unify` — iff `unify ∈ operations` (and copy the `concept-unifier` agent with it).
   - `conventions/` (umbrella + all themes) — always, **in full** (the umbrella's catalog
     requires every theme folder to resolve; `raw-books/` is harmless if the wiki has no books).
2. **Copy** the selected `skills/<name>/` dirs → `<wiki>/.agents/skills/<name>/`, and the
   selected `agents/*.md` → `<wiki>/.claude/agents/`. The only agent is `concept-unifier`,
   copied iff `unify ∈ operations` (see above); a wiki with no `unify` gets no `agents/`.
3. **Rename entry files** `index.md → SKILL.md` for exactly these top-level skill dirs:
   `ingest/`, `query/`, `lint/`, `unify/`, `conventions/`. Theme files
   (`conventions/<theme>/index.md`) **stay `index.md`** — that is already their target name.
4. **Substitute slots** (below) across every copied file.

5. **Connect both clients** after filling slots. From the plugin root (two levels above <templates_dir>) run
   `python3 scripts/wiki_layout.py link "<wiki>"` with the absolute target path.
   This creates the import and relative Claude skill links. Stop on errors.
   Never run link on an existing wiki. Check the result with
   `python3 scripts/wiki_layout.py inspect "<wiki>"` before committing.

## Slot registry

Minimal by design — most payload text is verbatim mechanism, and the per-wiki kind registry
+ relationship vocabulary live in the generated `AGENTS.md` that the copied skills already
reference ("from the registry — see AGENTS.md"). Only four slots:

| Slot | Filled from (ontology spec) | Replaces |
| --- | --- | --- |
| `{{WIKI_NAME}}` | `wiki_name` | the KB's name in prose |
| `{{ONE_LINER}}` | `one_liner` | the "what this KB is" line |
| `{{DOMAIN}}` | `one_liner` (noun phrase) | "software architecture & engineering" |
| `{{EXAMPLE_CONCEPT}}` | `examples[0]` (else `seed_concepts[0].name`) | the worked-example page name (was `microservices.md`) |

After substitution there must be **no `{{…}}` left**; the scaffolder greps for residual
slots and aborts if any remain.

## Divergence policy

- These templates are the canonical *portable* operating skills; evolve them here.
- They intentionally do **not** track the reference KB. If a genuinely generic improvement
  lands in the reference, port it deliberately; never auto-sync.
- Adding a new portable skill: add `skills/<name>/index.md`, list it in the payload layout
  and the copy procedure's selection rule.
