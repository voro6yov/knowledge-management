# knowledge-management

One marketplace repository for Claude Code and Codex CLI. Both clients install the
same plugin directories, Markdown skills and workflows. No build step is needed.

## Install

In Claude Code:

```text
/plugin marketplace add voro6yov/knowledge-management
/plugin install wiki-scaffold@knowledge-management
/plugin install adr-log@knowledge-management
```

In a terminal with Codex CLI:

```sh
codex plugin marketplace add voro6yov/knowledge-management
codex plugin add wiki-scaffold@knowledge-management
codex plugin add adr-log@knowledge-management
```

Start a fresh session. To test a branch, use the absolute path to a local checkout
instead of the GitHub repository name in the marketplace add command.

## Workflows

| Skill | Use |
| --- | --- |
| new-wiki | Collect goals and questions, derive a schema from samples, then verify answers after first ingest |
| adopt | Add a wiki around existing notes without rewriting them |
| evolve-schema | Review a proposed diff before updating the current schema and pages |
| wiki-operation | Run a wiki's own ingest, query, lint or unify by path |
| create-adr | Start an ADR or resume a stage of the advice process |

For example, invoke `/wiki-scaffold:new-wiki` in Claude Code or select
`$wiki-scaffold:new-wiki` in Codex. For an existing wiki open its root and ask
“Use wiki-operation to query this wiki for decisions about storage.”
For ADRs, try “Use create-adr to draft an ADR about storage in records/ADR-004.md.”
The original six Claude ADR agents remain available. Their instructions live
in workflows/ and are also executed directly by create-adr.

## Default ingest in newly scaffolded wikis

Use `/ingest <source>` or supply several sources together. Add `--review`
to see a numbered plan before any wiki pages change. The default workflow
(G) extracts evidence per source, resolves the batch against a compact
catalog, checks coverage during synthesis and reviews all links together.
Contextual links reuse existing words. Only schema-defined relationships
get reciprocal fields. The portable Python helper works locally on drafts
with the standard library. The client handles semantic judgments.

In 0.6.0, inventory the source before summarizing it. Extract all useful
contributions in scope without per-file or per-entry length quotas. Check
methods with fresh inputs and decisions with relevant exceptions. The
helper rejects missing checks and undisclosed exclusions. It cannot detect
details omitted from the initial inventory. Use high effort or above for
Claude Code ingest.

Existing wikis keep local skills. When adopting this workflow, update the
ingest instructions, contract, review template and helper together. Start
a fresh scratch plan with the required inventory. Existing wiki pages need
no migration.

## Query in newly scaffolded wikis

Query handles a single lookup directly. For a compound question it plans
separate searches for independent methods, assumptions and exceptions.
When an index is available, it matches needs to page titles and checks
that the plan covers each requested output before opening pages. Within
a page budget it takes distinct results across searches first, then checks
missing premises with focused follow-ups. A missing search result alone does not justify adding a new page.

When drafting an answer, it checks each part of the question against the
pages it read. It places `[[wikilinks]]`
beside the claims they support and distinguishes source claims, commentary
attributed to its author when known, and the assistant's own inferences.
It preserves relevant steps, figures, conditions, exceptions and disagreements
and flags questions the evidence leaves open.

To apply this change to an existing wiki, merge steps 1–3 from the
[query template](plugins/wiki-scaffold/skills/templates/skills/query/index.md)
into the wiki's local query skill, keeping any local rules.

## Wiki compatibility

- Existing wikis keep their original CLAUDE.md and .claude/skills, including
  local edits. Installing this plugin does not upgrade a wiki. In Codex use
  wiki-operation for legacy skills that are not discovered automatically.
- New wikis have one AGENTS.md schema and one .agents/skills tree. CLAUDE.md
  imports the schema. Each .claude/skills entry is a relative directory symlink.
  Use Python 3.8+ and a checkout that preserves symlinks (on Windows, enable
  symlinks and Git core.symlinks). Verify links after cloning.
- Independent AGENTS.md and CLAUDE.md files require manual resolution before
  evolution. Never run adopt or the link helper to upgrade an existing wiki.
- Unification needs a fresh context for each page, in sequence. In Codex
  authorize delegation or use separate sessions. Review gates still apply.

## Development

Edit skills once under plugins/<plugin>/skills. Keep executable instructions
in the plugin workflows and client-specific choices in adapters or agent
wrappers. Template entry files stay named index.md until copied into a wiki.
Keep the versions in both plugin manifests aligned.

Run `python3 -B -m unittest discover -s tests -v`. To inspect an existing wiki
without writing to it, run
`python3 plugins/wiki-scaffold/scripts/wiki_layout.py inspect /path/to/wiki`.

For a manual smoke test, start new-wiki in one client. State a goal and two
questions before sharing samples.
Use one question the samples answer and one they leave open. Check that the
proposal maps each question to a reader outcome, an observable check and
a design choice or gap. After approval and first
ingest, verify the wiki README preserves both questions and cites actual pages
for the answer. Check the unsupported premise against the samples. A correct
refusal must not create a new fact in the wiki. Try the approved tasks on
disposable inputs and verify that task results are separate from answer support.

Check sufficiency with two cases. When an existing page already supports the
task, verify that its content stays unchanged. When a duplicate check misses
repeated index entries, verify that only the missing check is added to the
procedure and that the original task is replayed.

In the other client, query the wiki, ingest a sample with --review and review an evolve-schema diff.
Switch back and check that both views resolve to the same schema and skills.
Repeat on a disposable legacy wiki and verify no .agents or AGENTS.md is added.
