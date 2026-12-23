---
name: create-adr
description: Create an architecture decision record or resume one stage of the advice process, from draft through final decision.
---

# Create or resume an ADR

Use the requested stage and file, or ask for the missing inputs. Read
`../adr-creation-steps/SKILL.md` relative to this file for the process.
Select the matching workflow under `../../workflows/`:

| Stage | File | Input |
| --- | --- | --- |
| Initialize | adr-init.md | topic and unused output path |
| Context | adr-context.md | draft and context notes |
| Options | adr-options.md | draft and alternatives |
| Propose | adr-propose.md | draft and proposed choice |
| Advice | adr-advice.md | draft and actual advice received |
| Finalize | adr-finalize.md | draft and confirmed decision |

Read and follow the selected file directly, resolving its relative paths from
the workflow directory. Claude Code can also run the corresponding named agent.
Never run both for one stage. Preserve existing records. For a guided session,
review the updated draft between stages, ask for missing information and wait
for the author's choice, advice and decision. Never fabricate stakeholder input.
