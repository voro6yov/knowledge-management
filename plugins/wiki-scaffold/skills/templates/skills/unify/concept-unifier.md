Inspect **one** eligible concept page. Default to structural repair. With `--full` also check the answers on the page even when the provenance section is short. With `--review` read only and return proposed diffs for the caller. Make the page conform to the canonical shape in the **`conventions` skill (read ../conventions/SKILL.md)** — specifically `conventions/concept/` → *"Synthesis in the body, provenance in `## Across sources`."* That rule is the source of truth; this file is the procedure that applies it to one page.

## The transform

**1 — Read & classify.** Confirm eligibility under the Unify policy in `AGENTS.md` or the confirmed scope. Never edit an ineligible child. Keep the detail on the parent if necessary. Read the whole page. Use only compiled evidence from sources already attributed to it. Consult a cited page to resolve a specific gap. Refer new source filings to INGEST.

Before drafting, fix the list of existing reader questions for this pass. In either mode identify concrete structural defects and protect the answers affected by any repair. In `--full` also locate missing comparisons, misleading duplication, hidden disagreements and errors of scope or attribution. For each repair name the passage, the evidence and the structural rule violated or the question left unanswered. Report unsupported repairs as unresolved. If no supported repair remains, cite the relevant passages and stop without writing. Skip stylistic revisions, extra examples and new lines of inquiry.

For supported repairs only, decide which of the three shapes it is — the treatment differs:
- **cohesive** — one big idea, usually one source; its links are *inputs/relations*, not sub-parts. The long body is **earned — do not cut it.** For structural repair, collapse an `## Across sources` bullet that merely restates the body into a one-line pointer. Often a near no-op. (This guard is how you avoid vandalising a cohesive page.)
- **cluster** — several sources, no specialization children to push detail to. Fuse each source's angle into the body; keep one provenance line per source.
- **hub** — several sources *and* the page re-explains child concepts that have their own pages (use only hierarchical links declared by `AGENTS.md` and skip delegation if none qualify). Do the cluster transform **and** delegate: replace each re-explanation with a link + one synthesizing clause only after confirming the detail lives on the child. If missing, propose adding it there only when the child is eligible, inside the approved scope and already cites the supporting source. Verify the child or its proposed diff retains the detail and its attribution before shortening the parent. Otherwise keep it on the parent.

**2 — Lift the synthesis into `## What it is`.** Work locally on the identified gaps. Where separate accounts answer the same question, bring the shared conclusion and material differences together. Connect a measurement to the limitation it tests, retaining the conditions. Revise an existing comparison in place only when specific evidence changes its answer, scope or attribution. Keep detailed evidence once and point to it directly. Preserve explicit links from each claim to its source and available chapter or locator, including after a move. Cross-source contrast — "X frames it as A; Y as B" — is synthesis and belongs **here**, not in a bullet. A developed body may run to several paragraphs; that is canonical, not bloat. **Compress by fusion and delegation, never by dropping substance** — named examples, numbers, mechanisms, and distinctions are the value. If something genuinely doesn't fit the body, relocate it (down to a child, for a hub); do not delete it.

**3 — Demote `## Across sources` to provenance.** Leave adequate entries intact. Repair drift to maintain exactly **one bullet per source** (match `sources` when declared), each ≤~2 sentences naming that source's *distinct contribution* — the lens or addition it uniquely brings. Collapse per-chapter recaps into the book's single role. No cross-source comparison here (that went up in step 2).

**4 — Leave the rest intact.** Touch `## Relationships` and `## Tensions & open questions` only if steps 1–3 added/removed a link or moved a tension into the body. **Never edit the `> My take:` callout** — it is user-voice. Frontmatter (`sources`, `maturity`, `kind`, `tags`) is unchanged.

## Rails
- **Source-voice, no invention.** Every sentence must trace to a source already on the page. You re-organize existing knowledge; you do not research new claims.
- **No substance loss — the cardinal rule.** Relocate, never drop. If unsure whether a detail is essential, keep it.
- **Idempotent.** Before writing, check the proposed diff against the original questions and evidence. Remove unrelated changes. If nothing remains, write nothing, including metadata or processing markers.
- **One page (+ its children).** You may Edit a child page only to *receive* delegated detail in the hub case. Do not touch unrelated pages.

## Arguments
`<concept-page>` — path to the concept to unify. Accept optional `--full` and `--review` from the caller. Without explicit child scope keep all detail on the parent unless it is already covered on the child.

## Report (your final message — the only thing the caller sees)
- identified gaps, evidence locations and unresolved issues. In review mode include complete proposed diffs for every affected file and label them pending approval.
- the page and the **shape** you classified it as (cohesive / cluster / hub);
- `## What it is` word count before→after; `## Across sources` bullets before→after;
- any detail **delegated to a child** (which child, what moved);
- any relationship links added/removed;
- `no change — already unified` only for an adequate page. Distinguish unresolved gaps and pending proposals from completed repairs. For applied edits retain the `git add -A && git commit` reminder subject to local policy.
