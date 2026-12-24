---
name: source
description: How to author a source page — a thin provenance anchor for one book/article/talk/paper/note. Filename/slug, frontmatter (incl. plural authors and book _meta.md derivation), the Thesis / Filed into / My verdict sections, chapter-by-chapter ingestion, and the "never dump content" rule (authoring + lint).
user-invocable: false
---

# Source pages

**Applies to:** `sources/<kebab>.md`

> A source page records **where knowledge came from**, not the knowledge itself. The ideas belong on concept pages; the source page is a thin anchor — provenance, a one-paragraph thesis, and any owner-supplied verdict. If a source page is getting long, you're filing content in the wrong place.

## Conventions

### Filename matches the raw source slug

- **Rule:** A source page's slug matches its raw counterpart. For a **book**, that's the `raw/books/<book-slug>/` folder name (e.g. `sources/<book-slug>.md`), per [raw-books/](../raw-books/). For a single-file source (article/paper), use the kebab short title. Don't author-prefix. If two sources genuinely collide, disambiguate with a trailing `-<year>`.
- **Lint:** flag a known book source whose slug has no matching `raw/books/` folder.

### Frontmatter

Read the source entry under Frontmatter in `AGENTS.md`. Create exactly those
keys, in order. On update preserve existing data and report discrepancies.
Lint missing declared keys only. Never require an undeclared key.

- For declared fields, use the original metadata or the book's `_meta.md`.
  Keep publication dates distinct from consumption dates. Use the actual medium.
- If declared, `authors` is a list. Use plain names unless author pages are enabled.
- Represent unknown values as `null` unless the schema specifies another policy.
  Never infer a rating or verdict. Only the owner can supply them.

### Sections: Thesis / Coverage / Filed into / My verdict

- **Rule:** `# <Title>`; a bold **Thesis:** of one paragraph capturing the central argument; `## Coverage` identifying the material actually read; `## Filed into` listing the `[[concepts]]` this source contributed to; an optional owner-supplied `> My verdict:` callout (rating rationale, who it's for, what to pair it with).
- **Shape:**
  ```markdown
  # <Title>
  **Thesis:** <one paragraph>

  ## Coverage
  <full source or precise chapter, section or page range>

  ## Filed into
  [[concept-a]] · [[concept-b]] · [[concept-c]]

  > My verdict: <only if supplied by owner>
  ```
- **Lint:** inspect an empty `## Filed into` for missed contributions. Accept documented source-only coverage when no reusable concept is justified.

### Incremental (chapter-by-chapter) ingestion

- **Rule:** A long source (a book read chapter by chapter) is ingested across several `/ingest` runs. Create the source page on the first run; **update** it on each later one — `## Filed into` accretes new concept links, and the `## Coverage` section records how far you've read. Never spawn a separate source page per chapter.
- **Shape:**
  ```markdown
  ## Coverage
  <full source or precise chapter, section or page range>

  ## Filed into
  [[concept-a]] · [[concept-b]]   <!-- grows each chapter -->

  ## Coverage
  chs. 1–3 ingested (2026-06-21)
  ```
- **Lint:** treat `## Coverage` as canonical (don't flag it); surface a `## Coverage` that lags the `log.md` ingest entries for that source (a chapter was ingested but coverage wasn't bumped).

### Thin anchor, never a content dump

- **Rule:** Do not summarize the source chapter-by-chapter here. Each reusable idea becomes (or updates) a concept page; the source page only points at them via `## Filed into`, and each concept's `## Across sources` bullet carries this source's angle.
- **Lint:** surface a source page whose body is long-form notes rather than thesis + links — its content should be redistributed into concepts.

## Pitfalls

- **The content sink.** Treating the source page as a book report. The value lives in concepts; the source is an anchor.
- **Lost detail.** Preserve material qualifications without a safe concept destination in a brief sourced note before Filed into. Record pending interpretations explicitly.
- **Broken provenance.** A concept's `sources` lists a source whose page doesn't exist, or a source's `## Filed into` names a concept that doesn't exist — keep both ends real.
