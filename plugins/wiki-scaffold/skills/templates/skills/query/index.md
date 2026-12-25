---
name: query
description: Answer a question from the knowledge base and file durable findings back. Searches concept and source pages, synthesizes a cited answer, and follows the registered relationships. Use for any KB lookup.
---
# Query the knowledge base

Input: the question.

1. **Plan retrieval.** For a simple lookup search directly. For a compound question silently list the requested outputs and what evidence each requires. Keep the user's exact technical terms, symbols and abbreviations alongside their expansions in each relevant subquery. Preserve identifying values, versions and units. Avoid adding an anticipated answer.
   - For each independent calculation, seek the defining formula or procedure matching the supplied inputs, period and denominator. A mention, screening list or example alone may leave the method unknown.
   - When several measures inform the same decision, explicitly look for a page that names both or explains their complementary signals. Include that comparison page in the first selection alongside the formulas, even when the question asks for calculations without explicitly asking for a comparison. Establish what each measure captures, its time basis, and why readings can diverge. Include exceptions that change the decision.
   - For a decision, seek the limits of the inference, alternative explanations and an observable check that could change the decision. For a sensitivity, distinguish the scenario from the evidence needed to calibrate it.
   - Use the most specific titles in the index. Open direct matches for the requested methods and their comparison before selecting general decision guidance. Prefer a page that closes several needs. Prioritize unsupported methods and decision-changing conditions over repetitive background. When the budget permits, reserve some capacity for gaps discovered after reading.

2. **Search and check coverage.** Search `concepts/` then `sources/` as needed. Inspect relevant sections, preserving surrounding conditions. For each requested output track the page and passage that actually supports it. Treat titles, links and search snippets as leads. Check that each method is usable with the given inputs and that every comparison can be explained.
   - For a gap, search the original wording plus aliases, exact symbols and related concepts. Follow a registered relationship in `AGENTS.md` when it can supply missing evidence. Use remaining slots for the best evidence regardless of whether it is a neighbour. Never displace the only support for another output. Count each page once.
   - Stop at coverage, exhausted search or the agreed budget. Distinguish a retrieval miss from confirmed absence in the wiki.

3. **Synthesize and verify.** Answer the user's decision directly. Cite supporting pages with `[[wikilinks]]` next to the claims they support. Distinguish the source's account, attributed commentary and your own inferences.
   - Show the rule and substitution behind each calculation, including units and timing where relevant. Check signs and denominators. Cite the actual method. If the method is missing, say so. Do not silently import a familiar formula. Label conditional assumptions clearly and respect evidence-only requests.
   - For measures used together, explain what each captures and how their interpretation differs, including time basis where relevant. Explain how the evidence changes this specific case. Tie each practical check to the decision it informs. State which outcome would change the conclusion. Keep a condition attached to the rule it qualifies. Separate illustrative scenarios from calibrated forecasts and identify what would justify choosing among them.
   - Before replying, verify each requested output against its cited evidence. Preserve material exceptions, uncertainty and disagreements. Avoid presenting a correct number as proof of source support.
4. **Gaps** — if the answer reveals something not yet captured (a missing concept, an un-wired relationship, a fresh tension), file it back per the ingest conventions in `AGENTS.md`.
5. **Log** only if the query produced a durable change: append a terse two-line entry to `log.md` — the heading `## [YYYY-MM-DD] query | <question>`, then **one** plain line on what changed. No `[[wikilinks]]` in the log (keep refs in `index.md` / the concept pages).
