# Ingest working files

Use Python 3.8+ from the wiki root. Set `helper` to the absolute path of
`ingest.py` beside this skill. Make a private temporary directory outside the
wiki. Set `plan` to its absolute `plan.json` path. Copy only the pages being
edited into the same relative directories beside the plan, as **regular files**.
Keep the unlinked drafts for amendments. Never use links to live files.
The plan and review notes are temporary working data, not wiki metadata.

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
    "inventory": [["p. 4", "When to seal", ""]],
    "units": [["s1.u1", "p. 4", "Water storage", "Seal containers before transport.", ["sealed storage"]]],
    "checks": [["s1.u1", "p. 4", "When to seal", "water-storage", "Seal containers before transport."]]
  }],
  "relations": [],
  "routes": [["s1.u1", "water-storage", "page", "How should water be stored?"]],
  "mirrors": {},
  "links": []
}
```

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
  Keep decisions to defer, internalize or use a map in the review notes.

## Commands in order

1. `python3 "$helper" catalog "$plan"` reads units and existing concepts.
   Values are [kind, summary] for the best matches and their neighbors,
   null for ID-only rows. Inspect other definitions directly when needed.
2. `python3 "$helper" candidates "$plan"` reads completed routes, checks and
   unlinked drafts overlaid on the catalog. It checks provenance and coverage,
   projects relation endpoints, and returns filed definitions, selected
   candidates with excerpts, and existing pairs. Join with the staged
   contributions and the unit ledger for the single relationship review.
3. `python3 "$helper" wire "$plan"` validates accepted pairs together and
   edits **only scratch concept drafts**, including reciprocal endpoints.
   Run once on clean unlinked drafts with all original typed rows preserved.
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
