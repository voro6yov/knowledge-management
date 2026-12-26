# E13 for compound questions

Use the wiki's local index and search first. Work in private scratch space.
The Python 3.8+ helper reads local JSON only. Do not copy private review data
into a wiki page or the answer prompt. Simple lookups can skip this procedure.

1. Keep the original question intact. For each of 2–5 independently answerable
   needs, form one search string with the subquestion and short aliases.
   Preserve technical spelling, scope and constraints. Avoid guessing answers.
2. Run `python3 search.py prepare input.json` from the query skill directory.
   Supply `question`, `needs` (ordered strings) and `blocks` (page@ordinal IDs
   mapped to heading, newline and passage). Use IDs that resolve to wiki pages.
   Supply `baseline` as ordered passage IDs from the original search when
   available. Otherwise the helper ranks the whole question locally. The
   screening `limit` defaults to 4800 words and final `budget` to 2400 words.
   Each passage costs one ID plus all words including its heading. Reduce both
   for stricter reading limits. Do not use companion indexes by default.
3. Review only the returned pool. Add a `reviews` array to the returned JSON,
   in needs order. Each row is a pair of supporting passage IDs and a gap
   string, for example `[["concepts/example@2"], "missing unit"]`. Use an
   empty string for full support. An empty list of IDs needs a specific gap.
   Check every claim against actual text, including competing accounts.
4. Run `python3 search.py handoff review.json`. Whole support groups are
   packed in order before filling space with baseline and other screened
   passages. Check the result privately for lost support. If a group did not
   fit, try a smaller sufficient group within the same limits. Do not count
   missing evidence as proof of absence.
5. Pass only the returned `question` and `evidence` to answer synthesis.
   Keep citation IDs, distinguish source claims from deductions and disclose
   limitations justified by the final evidence. The normal analytical limit
   is 400 words. Respect the user's format and length preferences.

For diagnostics, `search` accepts the lower-level candidate inputs and
`assemble` accepts blocks, pool, reviews, budget and baseline without the
question or needs. Their ranking and gap details are private retrieval data.
