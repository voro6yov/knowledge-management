---
name: new-wiki
description: Bootstrap a new LLM-maintained knowledge base via a prism-driven interview. Starts with user goals and questions, reads 2–3 sample raw inputs, derives the right page types / kinds / relationships / frontmatter (separating concepts from categories the prism way), ratifies them with you, then scaffolds the wiki and dogfoods it on your samples. Use to start a new wiki/KB from scratch, or when asked to "set up a wiki", "bootstrap a knowledge base", or "make a project wiki".
---

# New wiki (prism-driven interview)

Read `../../adapters/claude.md` in Claude Code or `../../adapters/codex.md` in Codex,
relative to this file. Resolve plugin resources from the installed plugin root.

Input: optional target directory for the new wiki (default: `./<wiki-name>` once
the name is known). If the invocation arguments names an existing non-empty directory, stop. Suggest adopt for notes or evolve-schema for an existing wiki.

You are running a **conversational interview** that derives a new knowledge base's
representation from the user's own sample inputs, then scaffolds it. This is a lightweight
KEOPS run: facts first, modalities as the questionnaire, the ontology as a commitment
proven on contact. **Load the `prism-interview` reference skill now** — it holds the
purpose prompt and seven-stage playbook (the questions, mechanisms, and defaults) and the three standing
rules. Follow it; this skill is just the driver.

## Operating rules (from `prism-interview`, restated because they're load-bearing)

- **Minimal viable ontology.** Floor: `concept` + `source`, ~3–5 kinds, ~4 relationships.
  Refuse anything richer unless a sampled fact demands it.
- **You propose, the user ratifies.** Every derived element is a draft to confirm or edit.
- **Separate meaning (concept) from filing (kind).** Never let a category masquerade as a
  concept or vice-versa.
- **No fact, no structure.** Don't design for a domain the user can't show you a sample of.

## Phase 1 — Interview (read-only)

Run stages 0–6 of `prism-interview` as a conversation. Use the adapter’s question format for the
discrete choices (kinds grouping, relationship set, operations) and free prose for the
open ones (what recurs, what it's for). Keep it tight — fold follow-ups in, take the
default and move on whenever a sample doesn't force a richer answer. Do **not** write any
wiki files in this phase (saving the pasted samples under a scratch path is fine).

As you go, assemble the **ontology spec** — the YAML hand-off whose exact fields, defaults,
and validation invariants are the `ontology-spec` reference skill (load it). Each stage in
`prism-interview` names what it emits into the spec. Use `spec_version: "2"`, including `purpose`,
`wiki_name`, `one_liner`, `raw_media`,
`page_types`, `kinds`, `frontmatter`, `relationships`, `operations`, optional `maturity_scheme` and `unify_maturities`,
`seed_concepts`, `examples`.

For new interviews include both `outcome` and `check` on every question. Explain
in `design` which existing or proposed material suffices. For extra detail,
name the specific gap it closes. A single passage can support several outcomes.

## Phase 2 — Ratify (the gate)

Present the assembled ontology spec compactly and **STOP for approval** — this is the
prism's judgment firewall and the one hard gate in the flow:

```
## Proposed wiki — <wiki_name>

Goal         <who will do what>
Questions    <id, exact question, answer criteria>
             <reader outcome → observable check → design choice or evidence gap>
             Show every question, including inferred ones, and the sample behind each choice.
Page types   concept, source[, …]
Kinds        <k1> — <when>; <k2> — <when>; …            (≤5; cut if richer than the samples)
Relations    specializes↔generalizes, requires↔required-by, trades off against, …
Frontmatter  <actual field list for each type, including source>
Maturity     <allowed states, initial value, eligible states if unify is enabled>
Operations   ingest, query, evaluate, lint[, unify]
Seed pages   <n> concepts from your samples: <a>, <b>, …

Reply `scaffold` to build this, or amend (e.g. "drop kind X, add relation Y, rename Z").
```

If the user amends, fold the edits in and re-present. Only proceed on explicit approval.

## Phase 3 — Scaffold

Run the scaffolder workflow per the adapter:

> `wiki-scaffolder <target-dir> <ontology-spec>`

It writes the directory skeleton, the **generated `AGENTS.md`** (page types, kind registry,
relationship vocabulary, frontmatter schema, operations), the copied operating
skills + conventions, `README.md`, `index.md`/`log.md`, `.gitignore`, and `git init`. It
returns a tree + summary. Relay that summary.

## Phase 4 — Dogfood (Stage 7)

Prove the ontology on contact before declaring done:

1. File the Phase-1 **samples** one source at a time, grouping its chapters. Read the newly copied
   `.agents/skills/ingest/SKILL.md` directly and follow its default workflow
   with the generated schema and conventions. Run its helper from the wiki
   root. The copied slash command may be unavailable in this session.
2. Inspect the result against the spec: a `kind` that never gets used, a missing
   relationship, a concept that should have been a tag (or vice-versa).
3. Replay every approved question from `README.md` unchanged using the local query
   instructions with gap filing and logging disabled for this check. Start from the compiled wiki. Record the pages
   actually consulted and an answer before checking against raw passages. Do not
   use the interview, criteria or previous results as evidence. Do not file answers.
4. In the README acceptance section record each ID, answer, supporting paths and
   **supported**, **correctly withheld**, or **failed**. Withholding is correct only
   after verifying the samples lack the required evidence. Label unverified cases
   **unchecked**. A plausible answer missing a required condition fails.
5. For each approved check, separately try the task using the compiled pages.
   Use disposable examples for writes. Do not act on live systems or change the
   evidence corpus. Record the input, action, observed result and supporting page
   under **passed**, **failed** or **unchecked**. Label simulations. If the reader
   has to supply an unstated step, record the gap even when the answer is supported.
   A good answer alone cannot pass the task. For older specs without a check,
   retain the answer-only report.
6. When both answer and task checks pass, keep the material unchanged for that
   outcome. An unchecked result alone does not justify expansion. For a failure,
   locate the first gap (source, ingest, representation, retrieval, reasoning or
   ambiguous question). Correct only the failing step. For example, if a reader
   can detect a duplicate file but misses duplicate index entries, add a check
   for repeated links to the existing procedure. Rerun the same check and a
   neighbouring case. Preserve the initial result and report unresolved gaps.
   Return to Phase 2 for changes to the schema, questions, criteria, outcomes or
   checks. Apply approved corrections in place without rerunning the scaffolder.
7. Report answer support and task results separately, then the final shape,
   what changed after first ingest, and the next steps
   (`cd <wiki> && /ingest <next source>` + `git add -A && git commit`; and
   `evolve-schema <wiki>` periodically, to let the ontology grow with the corpus).

## Scope

Steer to a **bounded-homogeneous** wiki — one subject area, one kind of input. Multi-domain
wikis and cross-wiki linking are later phases (see `NOTES.md`).
If the user clearly needs multi-domain, scaffold the first domain well and note the rest as
a follow-up rather than over-building now.
