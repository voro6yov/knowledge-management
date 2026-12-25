# Ingest working files

Use Python 3.8+ from the wiki root. Set `helper` to the absolute path of
`ingest.py` beside this skill. Make a private temporary directory outside the
wiki. Set `plan` to its absolute `plan.json` path. Copy only the pages being
edited into the same relative directories beside the plan, as **regular files**.
Keep the unlinked drafts for amendments. Never use links to live files.
The plan and review notes are temporary working data, not wiki metadata.

## Ordered source batches

After identifying source boundaries, put the admitted inputs in a separate
scratch JSON file, for example
`{"inputs":[["book-b","ch1"],["book-a","ch1"],["book-b","ch2"]]}`.
Use stable strings including revision or range when relevant. Parts may
be relative paths. Keep the input file in a private, durable scratch directory
outside the wiki until completion. Run from the same wiki root throughout.

1. `python3 "$helper" schedule "$inputs"` persists the queue. It groups parts
   by source in first appearance order, removing exact duplicates. Repeating
   the same schedule returns progress. Use `--restart` only for an intended
   repeat after completion. A different schedule cannot replace unfinished work.
2. `python3 "$helper" next` atomically claims one source and returns its
   `id`, ordered `parts` and absolute `plan` path. Stop on `complete`.
   Use that exact path for the commands below. Here only book-b ch1 and ch2
   may be read and extracted, optionally in parallel. No work on book-a
   until book-b is published and verified. Never give workers the collection.
3. Run the plan commands below. Successful `check` records the plan and
   draft digest. Publish those exact drafts. Only successful `verify` advances
   the queue. A failed command leaves the source active. Repair and recheck
   before retrying. Then return to step 2.
4. `python3 "$helper" status` reports progress. After interruption use
   `python3 "$helper" resume` to retrieve the existing claim without advancing.
   Confirm the previous worker has stopped. Reconcile scratch and live pages
   before continuing. For ready queues use `next`. Never skip partial writes.
   To abandon a run intentionally after reconciling changes, use
   `python3 "$helper" abort --run RUN_ID`. This clears queue state only.

SQLite stores one queue per resolved wiki root under
`$XDG_STATE_HOME/wiki-scaffold` (default `~/.local/state/wiki-scaffold`).
Keep the same machine, user and state directory across clients. If the
queue is unavailable, stop and report it. Never switch directories to
bypass a claim. The helper gates plan operations, not external file reads.

Only an explicitly requested combined integration uses a standalone plan
with `"mode":"joint"` outside the queue. This is blocked during a run.
Parallel chapter extraction within a source uses the normal queue.

## JSON contract

Build one plan progressively. These are field shapes, with one illustrative
unit. Replace the paths, identifiers and vocabulary with the active wiki's.
Use unique string IDs across the batch. Group chapters of one source under
one source ID. Locations can be line ranges, pages, timestamps or sections.

```json
{
  "concepts": "concepts",
  "source_dir": "sources",
  "sources": [{
    "id": "field-notes",
    "parts": ["chapter-1"],
    "inventory": [["p. 4", "When to seal", ""]],
    "units": [["s1.u1", "p. 4", "Water storage", "Seal containers before transport.", ["sealed storage"]]],
    "checks": [["s1.u1", "p. 4", "When to seal", "water-storage", "Seal containers before transport."]]
  }],
  "relations": [],
  "bridges": [],
  "routes": [["s1.u1", "water-storage", "page", "How should water be stored?"]],
  "mirrors": {},
  "reviews": [],
  "links": []
}
```

- For queued plans copy the exact claimed `id` and `parts` into the sole source.
- Before summarizing, inventory the original as one or more
  `[locator, required detail, exclusion reason]` rows per source. Use a
  unique locator and detail pair for each item. Multiple details can share
  a location. Leave the reason empty for retained details. For excluded
  material, supply a specific reason and include the locator and reason
  together verbatim on one line in the source's Coverage section. Separate any retained part
  of a partly legible passage from its unreadable part.
- Carry each retained pair unchanged into at least one check. Keep the
  inventory independent of the generated text. The helper checks accounting
  for declared details. Only a comparison with the original can detect a
  missing inventory entry or an inaccurate paraphrase.
- Extract units as `[id, locator, subject, contribution, aliases]`. Preserve
  qualifiers in the contribution. Record relations as
  `[unitID, proposed meaning, unitID, supporting locator or passage]`.
  A proposed meaning need not be a registered verb yet.
- For a synthesis proposal involving an earlier page use
  `bridges: [[affectedSlug, existingSlug, evidenceAndReason]]` after routing.
  Both endpoints must exist in the overlaid catalog. Like unit relations
  these proposals enter review even without lexical overlap. No automatic link.
- Extract checks as `[unitID, locator, required detail, target, quote]`.
  Leave the last two strings empty until synthesis. Multiple checks may
  protect different details of one unit. Every unit needs a check.
- Resolve exactly once per unit using `[id, slug, level, question or reason]`.
  Use `page`, `section`, `enrich`, `source` or `review`. For the last two use
  the unit's source slug and set the check target to `@source`. Keep the
  qualified observation in the source draft before Filed into. A review
  route records unresolved interpretation, never an asserted relationship.
  Otherwise use the concept slug in both places. Quote the visible body
  verbatim, without link markup. A claim split across pages needs distinct units.
- Copy the complete verb-to-mirror dictionary from the schema, including both
  directions and self-mappings for symmetric verbs. Record accepted pairs as
  `[fromSlug, mode, verb, toSlug, sourceAnchor, targetExcerpt, rationale]`.
  Use `typed` and the exact verb, or `context` and an empty verb. Keep each
  excerpt literal. Use a unique unlinked plain-text phrase in What it is for
  a context anchor. Do not put links over headings, code, tables or markup.
- Set `reviews` only after relationship review. Record each remaining
  queued pair as `[slug, otherSlug, action, reason]`. Use `keep` for an existing
  link, `reject` for insufficient evidence, `defer` with the missing evidence,
  or `map` with the planned map and reader task. The helper does not create
  maps. A new link in `links` already counts as its decision. Use an empty
  list when no other decisions remain. Never auto-fill rejections.
- For batch extraction retain aliases and relation evidence per input. Use
  stable unit IDs across workers. Preserve unresolved and internal relations
  in the review notes. Do not invent aliases or require a link per page.

## Commands in order

1. `python3 "$helper" catalog "$plan"` reads units and existing concepts.
   Values are [kind, summary] for the best matches and their neighbors,
   null for ID-only rows. Inspect other definitions directly when needed.
2. `python3 "$helper" candidates "$plan"` reads completed routes, checks and
   unlinked drafts overlaid on the catalog. It checks provenance and coverage,
   projects relation endpoints, and returns filed definitions, selected
   candidates with excerpts, existing pairs and a global `queue`. Each row is
   `[slug, otherSlug, reasons, excerpt, otherExcerpt]`. The queue includes
   new-to-new pairs even when the external candidates dictionary is empty.
   Split queue rows only after global retrieval. Keep both endpoints together.
   Checkpoint decisions by unordered pair and input revision. Join with the staged
   contributions and the unit ledger for the single relationship review.
   For a large run also use `candidates "$plan" --packet-chars 24000` to stream
   one JSON array per line. Each record contains both endpoints (slug, kind,
   summary, excerpt) and proposal reasons. Adjust the character budget for
   your context. Only consume a successful run. Consult the full ledger
   for unresolved and internal relations and reopen the evidence as needed.
3. `python3 "$helper" wire "$plan"` validates accepted pairs together and
   edits **only scratch concept drafts**, including reciprocal endpoints.
   Run once on clean unlinked drafts with all original typed rows preserved.
   Missing, duplicate or unexplained decisions fail wire, check and verify.
   Restore the unlinked snapshot before revising decisions. No automatic map edits.
4. `python3 "$helper" check "$plan"` rechecks routed coverage, source
   references, anchors and mirrors before the gate. Resolve errors and rerun.
5. `python3 "$helper" verify "$plan"` also compares final live concepts and
   source pages against the staged copies. Verify auxiliary files separately.

The helper supports flat Markdown page directories, canonical English headings,
Dataview relationship rows and directory-qualified wikilinks. For custom
layouts, alternative syntax or a missing runtime, perform the same checks and
edits using the local conventions. Never bypass a reported content error.
Literal checks validate placement. Judge meaning, factual support, scope,
direction, category fit and preservation of existing claims separately.
