# Numbered review

### Plan format  (`--review` only)
```
## Review — <Title>, <chapter or section>

S1   CREATE|UPDATE  sources/<kebab>.md   — <note, e.g. "append ch.3; Coverage → chs.1–3">
A1   CREATE authors/<kebab>.md           — <focus>            (omit if none)

Concepts to create
C1   <name> (<kind>) — <one-line definition>
       rels: <verb> [[x]], <verb> [[y]]
Concepts to update
C2   <name> — <what this chapter adds>   [maturity: <current>→<permitted state>]
       new rels: <verb> [[z]]

Relationships to wire   (→ directed, ↔ symmetric; reciprocal mirror added on apply)
R1   [[a]] —<registered directed verb>→ [[b]]
R2   [[c]] ↔ <registered symmetric verb> ↔ [[d]]
L1   context [[a]] → [[b]] — existing phrase and reader need
D1   deferred or source-only — reason and evidence location

E1   excluded or unreadable — source location and reason
T1   application check — inputs or exception, outcome and gaps

K1   new kind: <kind> — <why>                                  (omit if none)
X1   tension: <claim> vs [[existing]] → record on [[existing]] (omit if none)

Open questions (decide before apply)
Q1   "<chapter term>" — same as existing [[concept]], or a new concept?
```
If the chapter adds nothing new, say so plainly ("ch.4 adds no new concepts — proposes R1, R2 only") rather than padding the plan. End with: **"Reply `apply` to write this, or amend by item id."**
