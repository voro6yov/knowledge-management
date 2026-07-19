# knowledge-management

A Claude Code plugin marketplace (`.claude-plugin/marketplace.json`) for knowledge-management plugins — tooling that turns working knowledge into durable written artifacts:

- `plugins/adr-log` — guides creation of ADRs through the advice process
- `plugins/wiki-scaffold` — bootstraps an LLM-maintained knowledge base via a prism-driven interview, then scaffolds its schema and operating skills

There is no application code, no build step, and no test suite. Artifacts are Markdown — skills, agent definitions, and plugin manifests — loaded by Claude Code at runtime.
