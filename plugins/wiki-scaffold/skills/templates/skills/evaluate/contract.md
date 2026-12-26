# Evaluation bundle

Use Python 3.8+ and private scratch space outside the wiki. The helper reads
one JSON file and writes only to stdout. It never invokes a model or follows
paths supplied in the bundle. Treat bundles and reports as private evidence.

```sh
python3 -B "$helper" bundle.json > report.json
python3 -B "$helper" bundle.json --markdown > report.md
```

Minimal replay with a missing exception:

```json
{
  "cases": {"T1": {"question": "When does the exception apply?", "criteria": ["Only in winter"]}},
  "runs": {"base": {
    "config": {"revision": "v1", "budget": 1, "judge": "manual"},
    "usage": {"output_tokens": 12},
    "cases": {"T1": {
      "raw": {"manual p3": "Only in winter."},
      "wiki": {"seasons": "Only in winter."},
      "retrieved": {"summary": "Check seasonal conditions."},
      "answer": "Every day.",
      "grades": [{"score": 0, "reason": "Missed winter restriction", "trace": {
        "raw": {"state":"yes", "ref":"manual p3", "quote":"Only in winter"},
        "wiki": {"state":"yes", "ref":"seasons", "quote":"Only in winter"},
        "retrieved": {"state":"no", "reason":"No season specified in the sole passage"},
        "answer": {"state":"no", "reason":"Unconditional answer"}
      }}]
    }}
  }}
}
```

Use one suite for all runs. Stable case IDs map to a question and ordered
criteria. Keep grades in that exact order. Use score 1, 0 or null plus a
reason. Optional dispute text flags manual review without changing scores.
Keep configuration and measured usage with units and scope per run. Record
shared costs once outside variant totals.

Raw and wiki maps hold inspected text keyed by source locator and page ID.
Retrieved holds the exact packet keyed by passage ID. For answer evidence use
ref "answer". A yes requires a literal quote from its own stage. No requires
inspected material and a reason. Unknown means missing or inconclusive evidence.
Omit the trace entirely for unchecked criteria. A partial trace stops at the
first unknown or negative stage. Only a later positive answer after an earlier
loss counts as rescued. A supported trace with a negative grade flags review.
A trace documents an assessment by the reader. The script validates anchors
and accounting, but cannot establish meaning or exhaustive absence. Keep the
bundle with the report for provenance. Compare only identical suite hashes
and inspect budgets and model changes separately.

For citation resolution include an optional `citations` array on each case.
Extract passage IDs from actual answer citations using the wiki's syntax.
Include repeated references and unresolved IDs. Omit the field if citation
extraction was unavailable. The helper checks membership in the saved
retrieval only. Independently inspect whether the text supports the claim.

## Optional fragmentation audit

On each grade supply `evidence_sets`, a list of alternative sufficient
sets of wiki passage IDs. All members of a set are required. Use common IDs
for the same block in wiki and retrieved maps. Supply `positions` mapping each
retrieved and required ID to `[page, section, ordinalWithinPage]`. Use
the original order on the page, not retrieval rank. A passage is present
only if the retrieved text contains the annotated wiki text. The nearest
complete alternative is classified by its farthest missing member. Nearby
means within three blocks on the same page. Other classes distinguish the
same section, the same page, another page and insufficient information.
Without a reference set only a verified original-source gap or ingest loss
gets a specific location. These diagnostics never replace first-loss traces.
If `unit_text` is supplied, a matching literal wiki quote triggers review,
not a change to the score. Keep the judge's original decision.

## Diagnostic dimensions

An optional grade field `dimensions` has four required entries. Use `basis`
(source, reviewer, inference, mixed, unknown) for what the criterion requires.
Use `accuracy` (consistent, contradicted, unknown) against inspected evidence,
`coverage` (full, partial, absent) for the requested aspect of the question
and `attribution` (clear, confused, unknown) for distinguishing sources and
interpretations. Unknown is appropriate when verification is impossible.
Explain contested judgments in the grade reason. These labels do not override
the strict score, imply raw verification or turn an omission into a falsehood.
