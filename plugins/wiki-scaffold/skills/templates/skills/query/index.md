---
name: query
description: Answer a question from the knowledge base and file durable findings back. Searches concept and source pages, synthesizes a cited answer, and follows the registered relationships. Use for any KB lookup.
---
# Query the knowledge base

Input: the original question. Follow explicit user instructions and local wiki
rules for scope, length and evidence. Use direct lookup for a simple fact.
For compound questions the default is E13. Plan and check coverage during
retrieval, then compose one answer from the original question and selected
passages. No separate agent, network request or second draft is required.

1. **Plan retrieval.** For a simple lookup search directly. For a compound question group the requested outputs into 2–5 independent search needs, each with a short set of aliases. Retain every requested constraint. Keep the user's exact technical terms, symbols and abbreviations alongside their expansions in each relevant subquery. Preserve identifying values, versions and units. Avoid adding an anticipated answer.
   - For each independent calculation, seek the defining formula or procedure matching the supplied inputs, period and denominator. A mention, screening list or example alone may leave the method unknown.
   - When several measures inform the same decision, explicitly look for a page that names both or explains their complementary signals. Include that comparison page in the first selection alongside the formulas, even when the question asks for calculations without explicitly asking for a comparison. Establish what each measure captures, its time basis, and why readings can diverge. Include exceptions that change the decision.
   - For a decision, seek the limits of the inference, alternative explanations and an observable check that could change the decision. For a sensitivity, distinguish the scenario from the evidence needed to calibrate it.
   - Use the most specific titles in the index. Open direct matches for the requested methods and their comparison before selecting general decision guidance. Prefer a page that closes several needs. Prioritize unsupported methods and decision-changing conditions over repetitive background. When the budget permits, reserve some capacity for gaps discovered after reading.

2. **Search and check coverage.** Search `concepts/` then `sources/` as needed. Inspect relevant sections, preserving surrounding conditions. For each requested output track the page and passage that actually supports it. Treat titles, links and search snippets as leads. Check that each method is usable with the given inputs and that every comparison can be explained.
   - For a gap, search the original wording plus aliases, exact symbols and related concepts. Follow a registered relationship in `AGENTS.md` when it can supply missing evidence. Use remaining slots for the best evidence regardless of whether it is a neighbour. Never displace the only support for another output. Count each page once.
   - Before expanding, identify a specific missing condition, step, unit,
     exception or comparison. Inspect the heading and nearby blocks (start
     with one on either side, widen to three if useful), then search other
     sections or pages. Prefer the smallest span completing the explanation.
     Do not automatically include a window or count unrelated neighbours as support.
   - **E13 retrieval.** Keep the initial ranking for the original question.
     For each need and the whole question, shortlist up to 20 relevant pages
     independently, then rank passages within them. Interleave the lists
     with the initial ranking. Use the existing wiki links where relevant.
     Leave experimental companion indexes off by default.
   - Review up to 4,800 words of candidates once. For every need select the
     smallest group that supports it and record any gap privately. Pack groups
     before background, counting headings and one ID per passage. Aim for
     at most 2,400 words of final evidence. Apply tighter user budgets first.
     Verify that unique evidence, units, exceptions and conflicts survived
     trimming. Keep missing evidence explicit. For structured packets use
     [the offline procedure](search.md). Otherwise follow these steps directly.
   - Only when explicitly repairing an existing fixed packet, keep the first ranking as a baseline.
     Use up to one quarter of that budget for targeted additions. Protect
     every sole supporting passage. Replace only repeats or irrelevant text.
     If nothing improves coverage, keep the original. In evaluation record
     the original IDs, protected IDs, gap, additions, displaced IDs and final
     packet. Account for search inputs separately from final answer context.
     For numbered text packets run `python3 refine.py input.json` from this
     skill directory. The JSON fields are `original` and `candidates` (disjoint
     maps of passage ID to heading plus text), `budget` (words including one
     word per ID), `protected` (original IDs), and `swaps` (ordered objects
     with a nonempty `gap` and ID arrays `add` and `drop`). Without Python,
     apply the same checks manually. Respect any stricter total reading limit.
   - Stop at coverage, exhausted search or the agreed budget. Distinguish a retrieval miss from confirmed absence in the wiki.

3. **Synthesize and verify.** For E13, give the answer step only the original
   question and final passages with citation IDs. Exclude subquestions,
   search terms, proposed answers, gap flags, review notes and rankings.
   In a single conversation, return to the original question and rely only on
   the selected evidence. Organize the answer around the user’s decision.
   For a complex analytical answer allow up to **400 words** by default.
   Use less when sufficient. A user-specified format or length takes priority.
   Check completeness against the original question in the same pass.

   Cite supporting pages with `[[wikilinks]]` next to the claims they support. Distinguish the source's account, attributed commentary and your own inferences.
   - Show the rule and substitution behind each calculation, including units and timing where relevant. Check signs and denominators. Cite the actual method. If the method is missing, say so. Do not silently import a familiar formula. Label conditional assumptions clearly and respect evidence-only requests.
   - For measures used together, explain what each captures and how their interpretation differs, including time basis where relevant. Explain how the evidence changes this specific case. Tie each practical check to the decision it informs. State which outcome would change the conclusion. Keep a condition attached to the rule it qualifies. Separate illustrative scenarios from calibrated forecasts and identify what would justify choosing among them.
   - Before replying, verify each requested output against its cited evidence. Preserve material exceptions, uncertainty and disagreements. Avoid presenting a correct number as proof of source support.
4. **Gaps** — if the answer reveals something not yet captured (a missing concept, an un-wired relationship, a fresh tension), file it back per the ingest conventions in `AGENTS.md`.
5. **Log** only if the query produced a durable change: append a terse two-line entry to `log.md` — the heading `## [YYYY-MM-DD] query | <question>`, then **one** plain line on what changed. No `[[wikilinks]]` in the log (keep refs in `index.md` / the concept pages).
