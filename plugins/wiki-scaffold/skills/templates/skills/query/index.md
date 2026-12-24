---
name: query
description: Answer a question from the knowledge base and file durable findings back. Searches concept and source pages, synthesizes a cited answer, and follows the registered relationships. Use for any KB lookup.
---
# Query the knowledge base

Input: the question.

1. **Search** `concepts/` then `sources/` for relevant pages; follow relationships registered in `AGENTS.md` to neighbours.
2. **Synthesize** the answer. Cite supporting pages with `[[wikilinks]]` next to the claims they support. Distinguish source claims, recorded commentary (credit its author when known), and your own inferences.
   Before replying, check each part of the question against the evidence already read. Include the reasons, concrete steps, figures, conditions, exceptions, and disagreements that affect the answer. State what the evidence leaves unresolved.
3. **Gaps** — if the answer reveals something not yet captured (a missing concept, an un-wired relationship, a fresh tension), file it back per the ingest conventions in `AGENTS.md`.
4. **Log** only if the query produced a durable change: append a terse two-line entry to `log.md` — the heading `## [YYYY-MM-DD] query | <question>`, then **one** plain line on what changed. No `[[wikilinks]]` in the log (keep refs in `index.md` / the concept pages).
