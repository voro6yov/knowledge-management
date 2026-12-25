---
name: unify
description: Repair structural drift on eligible concept pages or request a full editorial review with --full. Use --review to approve the worklist and proposed changes.
---
# Unify concept pages

Accept an optional concept name or tag/domain and two independent flags in either order. Remove the flags before resolving scope. Empty scope means all eligible concepts. Stop for clarification on an unknown flag or ambiguous scope. An unmatched scope selects nothing.

- Default to structural repair. INGEST integrates incoming evidence during its own synthesis. Run UNIFY separately on compiled knowledge.
- `--full` inspects existing answers even on structurally tidy pages.
- `--review` requires approval before dispatch and again before writing each proposed change. It does not expand scope.

First load the **`conventions`** skill and read `conventions/concept/` → *"Synthesis in the body, provenance in `## Across sources`"* — the canonical target shape this skill enforces. It is the same rule the `concept-unifier` agent applies; the agent repairs **one** page, this skill **selects and orchestrates**.

## 1 — Detect the worklist
Read Maturity in `AGENTS.md`. Select only states listed under Unify. If unspecified, confirm eligible states before writing and pass the confirmed scope to each worker. Apply scope and maturity in both modes. **By default**, a page is a **candidate** when its `## Across sources` shows accretion drift — any of:
- a bullet that runs to a paragraph (heuristic ≳ 50 words) — buried synthesis or a per-chapter wall;
- `#bullets > #sources` — a per-chapter ledger;
- a single bullet that recaps a source chapter-by-chapter.

A bash sweep over `concepts/*.md` computes these (per-source bullet count vs the frontmatter `sources` count when declared, otherwise count distinct cited sources; max bullet word-count). Rank by severity (worst single bullet, then total `## Across sources` words). **Exclude nothing on body length alone** — a long `## What it is` is fine; the agent decides cohesive-vs-cluster-vs-hub per page and leaves cohesive pages essentially untouched.

With `--full`, include every eligible page in scope. Use the structural signals for ordering only. List the reader questions to inspect from each page's definition and existing sections. A place on the list authorizes inspection only.

## 2 — Order & dispatch
Order the worklist so a **child concept is unified before any hub that delegates to it** (so the hub can safely push detail to an already-finished page). With `--review`, show the ordered list with selection reasons and **STOP** for approval before dispatch. Respect any narrowed scope.

Run **one fresh context per page, sequentially** — never in parallel: hub delegation writes into neighbour (child) pages, and concurrent agents would clobber shared neighbours. Claude Code uses `@concept-unifier <page>` with the active flags. In Codex, when authorized, give a fresh worker the wiki root, page and this skill's sibling `concept-unifier.md`. Without authorization provide the ordered worklist and ask the user to run that workflow in a fresh session for each page, waiting for the previous report. For either client or a manual handoff pass the mode, approved scope, eligible children and review requirements with the page. Preserve review gates and do not claim pending pages as complete.

## 3 — Gate & report
- With `--review`, the worker returns proposed diffs without writing. Show all affected files together, including children. **STOP** for approval. The caller applies only approved diffs to unchanged inputs. If inputs changed, reassess and seek fresh approval. Keep parent and child changes together or skip both.
- Otherwise apply page by page under local rules. Report the defect repaired, evidence retained and any delegation.

Summarize changed, adequate, unresolved and pending pages separately. Count applied edits only. For applied edits retain the existing `git add -A && git commit && git push` reminder subject to local policy.
