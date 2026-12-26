"""Portable, offline helpers for the wiki's staged ingest. Python 3.8+."""
import argparse
from contextlib import closing
import hashlib
import os
import sqlite3
import uuid
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys

LINK = re.compile(r"\[\[([^\]|#\n]+)(?:#[^\]|\n]+)?(?:\|([^\]\n]+))?\]\]")
FIELD = re.compile(r"^([^\n]+?) :: (.+)$", re.M)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inside(root, relative):
    path = root / relative
    require(relative and relative != "." and not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            f"Expected relative wiki path: {relative}")
    path.resolve().relative_to(root)
    return path


def pages(root, folder):
    directory = inside(root, folder)
    result = {}
    for file in sorted(directory.glob("*.md")):
        file.resolve().relative_to(root)
        result[file.stem] = file.read_text(encoding="utf-8")
    return result


def section(text, name):
    parts = re.split(r"^## " + re.escape(name) + r"[ \t]*$", text, maxsplit=1, flags=re.M)
    return re.split(r"^## ", parts[1], maxsplit=1, flags=re.M)[0].strip() if len(parts) > 1 else ""


def plain(text):
    return LINK.sub(lambda m: m[2] or m[1], text)


def abstract(text):
    body = re.split(r"^# ", text, maxsplit=1, flags=re.M)[-1].split("\n## ", 1)[0]
    kind = re.search(r"^kind:\s*(.+)$", text, re.M)
    return [(kind[1].strip(" \"'") if kind else ""), " ".join(plain(body).split())[:240]]


def targets(text, folder):
    prefix = folder.rstrip("/") + "/"
    for match in LINK.finditer(text):
        name = match[1]
        if name.startswith(prefix):
            name = name[len(prefix):]
        if "/" not in name:
            yield name


def edges(docs, folder):
    return Counter((slug, verb, target)
                   for slug, text in docs.items()
                   for verb, row in FIELD.findall(section(text, "Relationships"))
                   for target in targets(row, folder))


def words(text):
    return Counter(re.findall(r"[^\W_]+", text.casefold()))


class Ranker:
    """Rank locally with a length-normalized IDF score and stable ties."""

    def __init__(self, docs):
        self.rows = {k: abstract(v) for k, v in docs.items()}
        self.titles = {k: words(k + " " + row[1]) for k, row in self.rows.items()}
        self.body = {k: words(plain(section(v, "What it is"))[:1100]) for k, v in docs.items()}
        self.df = Counter(t for k in docs for t in self.titles[k].keys() | self.body[k].keys())

    def score(self, query, counts):
        return sum(math.log(1 + (len(self.rows) + 1) / (self.df[t] + 1)) * min(counts[t], 2)
                   for t in sorted(query.keys() & counts.keys())) / (1 + sum(counts.values()) / 110)

    def rank(self, query, keys):
        def order(k):
            return (-2 * self.score(query, self.titles[k]) - self.score(query, self.body[k]), k)
        return sorted(keys, key=order)


def audit_inventory(item):
    """Compare the source-side inventory with checks, before route selection."""
    slug = item["id"]
    inventory = item.get("inventory")
    require(isinstance(inventory, list) and inventory, f"Missing inventory: {slug}")
    seen, required = set(), set()
    for location, detail, reason in inventory:
        require(all(isinstance(s, str) for s in (location, detail, reason))
                and location.strip() and detail.strip() and (not reason or reason.strip()),
                f"Incomplete inventory: {slug}")
        key = (location.strip(), detail.strip())
        require(key not in seen, f"Duplicate inventory detail: {slug} {key}")
        seen.add(key)
        if not reason:
            required.add(key)
    checks = set()
    for _, loc, detail, _, _ in item["checks"]:
        require(isinstance(loc, str) and isinstance(detail, str), f"Invalid check: {slug}")
        checks.add((loc.strip(), detail.strip()))
    require(required <= checks, f"Unchecked inventory: {slug} {sorted(required - checks)}")
    require(checks <= required, f"Unexpected checks: {slug} {sorted(checks - required)}")


def schedule(plan):
    """Group interleaved chapters without sorting sources or inferring book boundaries."""
    inputs = plan.get("inputs")
    require(isinstance(inputs, list) and inputs, "Supply ordered source and part IDs")
    groups = {}
    for row in inputs:
        require(isinstance(row, list) and len(row) == 2
                and all(isinstance(s, str) and s.strip() for s in row), "Invalid source or part ID")
        source, part = row
        groups.setdefault(source, {})[part] = None
    return [{"id": source, "parts": list(parts)} for source, parts in groups.items()]


def kir(plan):
    units, checks = {}, {}
    require(plan["sources"], "No admitted sources")
    mode = plan.get("mode", "source")
    require(mode in ("source", "joint"), "Unknown ingest mode")
    require(mode == "joint" or len(plan["sources"]) == 1,
            "Use schedule and verify one source before integrating the next")
    for item in plan["sources"]:
        slug = item["id"]
        require(slug and slug not in checks, f"Duplicate source: {slug}")
        audit_inventory(item)
        checks[slug] = item["checks"]
        for uid, location, subject, fact, aliases in item["units"]:
            require(isinstance(aliases, list), f"Invalid aliases: {uid}")
            require(uid and uid not in units and location and subject and fact,
                    f"Invalid or duplicate unit: {uid}")
            units[uid] = (slug, subject + " " + fact + " " + " ".join(aliases))
        require(not item["units"] or checks[slug], f"Missing checklist: {slug}")
    for x, verb, y, evidence in plan["relations"]:
        require(x in units and y in units and x != y and verb and evidence,
                f"Invalid KIR relation: {x} {verb} {y}")
    return units, checks


def catalog(plan, docs, folder):
    units, _ = kir(plan)
    ranker = Ranker(docs)
    neighbors = edges(docs, folder)
    picks = set()
    for _, text in units.values():
        query = words(text)
        for k in ranker.rank(query, docs)[:1]:
            if query.keys() & (ranker.titles[k].keys() | ranker.body[k].keys()):
                picks.add(k)
    expanded = picks | {y for x, _, y in neighbors if x in picks}
    return {k: ranker.rows[k] if k in expanded else None for k in docs}


def resolve(plan, docs):
    units, checks = kir(plan)
    routes = {}
    for uid, slug, level, topic in plan["routes"]:
        require(uid in units and uid not in routes and topic, f"Bad route: {uid}")
        if level in ("source", "review"):
            require(slug == units[uid][0], f"Wrong source for {uid}")
        else:
            require(level in ("page", "section", "enrich") and slug in docs,
                    f"Unknown destination for {uid}: {slug}")
        routes[uid] = (slug, level)
    require(routes.keys() == units.keys(), f"Unrouted: {sorted(units.keys() - routes.keys())}")
    return units, checks, routes


def candidates(plan, docs, folder):
    """Build a global, undirected review queue before partitioning any model work."""
    units, _, routes = resolve(plan, docs)
    ranker = Ranker(docs)
    relations = edges(docs, folder)
    focus = {s for s, level in routes.values() if level not in ("source", "review")}
    selected, pairs, reasons = {}, [], {}
    contributions = {x: [] for x in focus}
    for uid, (x, level) in routes.items():
        if level not in ("source", "review"):
            contributions[x].append(units[uid][1])

    def propose(x, y, reason):
        reasons.setdefault(tuple(sorted((x, y))), set()).add(reason)

    for left, verb, right, evidence in plan["relations"]:
        (x, lx), (y, ly) = routes[left], routes[right]
        if {lx, ly} & {"source", "review"}:
            state = "unresolved"
        else:
            state = "internal" if x == y else "review"
        pairs.append([left, x, verb, right, y, state, evidence])
        if state == "review":
            propose(x, y, "source: " + verb + " — " + evidence)

    for x, y, reason in plan.get("bridges", []):
        require(x in focus and y in docs and x != y and reason.strip(),
                f"Invalid synthesis bridge: {x}, {y}")
        propose(x, y, "synthesis: " + reason)

    index = {}
    bodies = {}
    for x, text in docs.items():
        bodies[x] = plain(section(text, "What it is"))
        ranker.body[x] = words(bodies[x] + " " + " ".join(contributions.get(x, [])))
        for term in ranker.titles[x].keys() | ranker.body[x].keys():
            index.setdefault(term, []).append(x)
    ranker.df = Counter({t: len(ids) for t, ids in index.items()})
    # Restrict posting-list expansion on large corpora. Explicit hints are never capped.
    noise = set("the a an is to and or it of in for with by as are from on at that this definition".split())
    limit = max(16, int(len(docs) ** .5 * 2))
    for x in sorted(focus):
        query = ranker.titles[x] + ranker.body[x]
        terms = sorted((t for t in query if len(t) > 1 and t not in noise and len(index[t]) <= limit),
                       key=lambda t: (t not in ranker.titles[x], len(index[t]), t))[:64]
        scores = Counter()
        for t in terms:
            weight = math.log1p(len(docs) / len(index[t]))
            for y in index[t]:
                if y != x:
                    scores[y] += weight * (1 + 2 * (t in ranker.titles[x])) * (1 + 2 * (t in ranker.titles[y]))
        # Reserve room for both new and established pages.
        for same in (True, False):
            pool = (y for y in scores if (y in focus) == same)
            for y in sorted(pool, key=lambda y: (-scores[y], y))[:2]:
                shared = [t for t in terms if t in ranker.titles[y] or t in ranker.body[y]]
                propose(x, y, "terms: " + ", ".join(shared[:6]))

    sentences = {}
    def excerpt(x, y):
        if x not in sentences:
            sentences[x] = [(s, words(s)) for s in re.split(r"(?<=[.!?。])\s+|\n+", bodies[x])]
        query = ranker.titles[y] + ranker.body[y]
        best = max(sentences[x], key=lambda row: ranker.score(query, row[1]))[0]
        return best[:320]

    queue = []
    for (x, y), why in sorted(reasons.items()):
        a, b = excerpt(x, y), excerpt(y, x)
        queue.append([x, y, sorted(why), a, b])
        for k, sample in ((x, a), (y, b)):
            if k not in focus:
                selected[k] = ranker.rows[k] + [sample]
    scope = focus | selected.keys()
    return dict(filed={x: ranker.rows[x] for x in sorted(focus)}, candidates=selected,
                queue=queue, relations=pairs, existing=sorted(e for e in relations if set(e[::2]) <= scope))


def review_packets(result, budget):
    """Stream complete pair records. Partition after retrieval, never by page name."""
    packet, size = [], 2
    for x, y, why, left, right in result["queue"]:
        def endpoint(k, sample):
            row = result["filed"].get(k) or result["candidates"][k]
            return [k, *row[:2], sample]
        row = [endpoint(x, left), endpoint(y, right), why]
        length = len(json.dumps(row, ensure_ascii=False, separators=(",", ":")))
        require(length + 2 <= budget, f"Increase packet budget for {x}, {y}")
        if size + length + bool(packet) > budget:
            yield packet
            packet, size = [], 2
        size += length + bool(packet)
        packet.append(row)
    if packet:
        yield packet


def audit_review(plan, docs, folder):
    """Accepted links are decisions too. Never trust a caller-supplied shortlist."""
    require(isinstance(plan.get("reviews"), list), "Missing relationship review ledger")
    pending = {(x, y) for x, y, *_ in candidates(plan, docs, folder)["queue"]}
    seen = set()
    for x, _, _, y, anchor, proof, why in plan["links"]:
        require(anchor.strip() and proof.strip() and why.strip() and anchor in plain(docs[x])
                and proof in plain(docs[y]), f"Missing link evidence: {x}, {y}")
        seen.add(tuple(sorted((x, y))))
    for x, y, action, reason in plan["reviews"]:
        key = tuple(sorted((x, y)))
        require(key in pending and key not in seen and action in ("reject", "defer", "map", "keep")
                and reason.strip(), f"Invalid review: {x}, {y}")
        if action == "keep":
            require(y in targets(docs[x], folder) or x in targets(docs[y], folder),
                    f"No existing link: {x}, {y}")
        seen.add(key)
    require(not pending - seen, f"Unreviewed relationships: {sorted(pending - seen)[:10]}")


def bind_explanations(checks, paragraphs):
    """Bind numbered inventory checks to final prose, allowing many checks per paragraph."""
    targets = {}
    for row in paragraphs:
        target, body, indices = row
        require(isinstance(body, str) and body.strip() and "\n\n" not in body
                and not body.lstrip().startswith("#"), "Expected one explanation paragraph")
        require(isinstance(indices, list) and indices, "Empty explanation group")
        for i in indices:
            require(type(i) is int and 0 <= i < len(checks) and i not in targets,
                    f"Invalid or duplicate check index: {i}")
            require(target == checks[i][3], f"Explanation filed elsewhere: {i}")
            targets[i] = body
    require(len(targets) == len(checks), "Missing explanation checks")
    return [list(row[:4]) + [targets[i]] for i, row in enumerate(checks)]


def contains_literal(text, value):
    """Match a protected phrase without accepting a token or decimal substring."""
    left = r"(?<!\w)" if value[0].isalnum() or value[0] == "_" else ""
    right = r"(?!\w)" if value[-1].isalnum() or value[-1] == "_" else ""
    if value[0].isdigit():
        # A hyphen within a date or identifier is not a unary sign.
        left += r"(?<!\d\.)(?<!(?<!\w)[−-])"
        if "." not in value:
            left += r"(?<!\d,)"
    if value[-1].isdigit():
        right += r"(?!\.\d)" if "." in value else r"(?![.,]\d)"
    return re.search(left + re.escape(value) + right, text) is not None


def audit_synthesis(item):
    """Verify final bindings and exact details. Semantic review remains with the author."""
    if "explanations" not in item:  # Legacy plans only carry literal checks.
        require(not item.get("preserve"), "Protected details require explanations")
        return
    checks = item["checks"]
    require(bind_explanations(checks, item["explanations"]) == checks,
            "Explanation differs from final check")
    for i, detail, literals in item.get("preserve", []):
        require(type(i) is int and 0 <= i < len(checks) and isinstance(detail, str)
                and detail.strip() and isinstance(literals, list) and literals,
                "Invalid protected detail")
        for value in literals:
            require(isinstance(value, str) and value.strip() and contains_literal(checks[i][4], value),
                    f"Missing protected detail in check {i}: {detail}")


def coverage(plan, docs, sources, folder, source_dir):
    units, checks, routes = resolve(plan, docs)
    for item in plan["sources"]:
        slug = item["id"]
        audit_synthesis(item)
        scope = section(sources[slug], "Coverage")
        require(scope, f"Missing Coverage: {slug}")
        for location, detail, reason in item["inventory"]:
            if reason:
                require(any(location in line and reason in line for line in scope.splitlines()),
                        f"Undisclosed exclusion: {slug} {location} {detail}")
        require(re.search(r"^## Filed into[ \t]*$", sources[slug], re.M), f"Missing Filed into: {slug}")
    expected = set()
    for uid, (x, level) in routes.items():
        source = units[uid][0]
        if level in ("source", "review"):
            continue
        require(x in set(targets(section(sources[source], "Filed into"), folder)),
                f"Missing Filed into: {source} -> {x}")
        refs = list(targets(section(docs[x], "Across sources"), source_dir))
        require(refs.count(source) == 1, f"Expected one provenance link: {x} -> {source}")
        require(section(docs[x], "What it is"), f"Empty concept body: {x}")
        expected.add((source, x))
    covered = set()
    for slug, items in checks.items():
        for uid, location, claim, target, quote in items:
            require(uid in units and units[uid][0] == slug, f"Wrong checklist source: {uid}")
            name, level = routes[uid]
            require(target == ("@source" if level in ("source", "review") else name),
                    f"Checklist disagrees with route: {uid}")
            covered.add(uid)
            require(location and claim and quote, f"Incomplete check: {slug}")
            if target == "@source":
                text = sources[slug].split("## Filed into")[0].split("\n# ", 1)[-1]
            else:
                require((slug, target) in expected, f"Unfiled check target: {target}")
                text = section(docs[target], "What it is")
            require(quote.strip() and quote in plain(text), f"Unverified check: {slug} {location}")

    require(covered == units.keys(), f"Unchecked units: {sorted(units.keys() - covered)}")


def check_links(plan, docs, folder):
    current = edges(docs, folder)
    seen = set()
    for x, mode, verb, y, anchor, proof, why in plan["links"]:
        pair = frozenset((x, y))
        require(x != y and pair not in seen and pair <= docs.keys(), f"Invalid pair: {x}, {y}")
        seen.add(pair)
        if mode == "typed":
            inverse = plan["mirrors"][verb]
            require(plan["mirrors"][inverse] == verb and current[x, verb, y] == 1
                    and current[y, inverse, x] == 1, f"Missing or duplicate mirror: {x}, {y}")
        else:
            markup = f"[[{folder}/{y}|{anchor}]]"
            require(mode == "context" and section(docs[x], "What it is").count(markup) == 1,
                    f"Missing context link: {x}, {y}")


def wire(plan, before, docs, folder):
    """Build a change set in memory. Never write to the live wiki."""
    mirrors = plan["mirrors"]
    for verb, inverse in mirrors.items():
        require(verb.strip() and inverse and mirrors.get(inverse) == verb, f"Bad mirror: {verb}")
    _, _, routes = resolve(plan, docs)
    focus = {s for s, level in routes.values() if level not in ("source", "review")}
    known = edges(before, folder)
    require(edges(docs, folder) == known, "Keep typed edges unchanged until unified review")
    pairs = {frozenset((x, y)) for x, _, y in known}
    pairs.update(frozenset((x, y)) for x, s in docs.items()
                 for y in targets(section(s, "What it is"), folder))
    result = docs.copy()
    for x, mode, verb, y, anchor, proof, why in plan["links"]:
        pair = frozenset((x, y))
        require(x != y and pair <= docs.keys() and pair & focus and pair not in pairs,
                f"Invalid or duplicate pair: {x}, {y}")
        require(anchor.strip() and proof.strip() and why.strip() and anchor in docs[x]
                and proof in docs[y], f"Missing link evidence: {x}, {y}")
        pairs.add(pair)
        if mode == "context":
            text = result[x]
            require(not verb and text.count(anchor) == 1 and anchor in section(text, "What it is")
                    and not re.search(r"[\[\]|\r\n]", anchor), f"Unsafe or ambiguous anchor: {anchor}")
            pos = text.index(anchor)
            line = text[:pos].split("\n")[-1]
            fences = re.findall(r"^ {0,3}(?:`{3,}|~{3,})", text[:pos], re.M)
            require(len(fences) % 2 == 0 and "|" not in plain(line)
                    and not (line + anchor).lstrip().startswith(("#", ">", "`"))
                    and line.count("`") % 2 == 0 and line.rfind("[") <= line.rfind("]")
                    and line.rfind("](") <= line.rfind(")"),
                    f"Anchor inside markup: {anchor}")
            result[x] = text.replace(anchor, f"[[{folder}/{y}|{anchor}]]", 1)
            require(plain(result[x]) == plain(text), f"Changed visible text: {x}")
        else:
            require(mode == "typed" and verb in mirrors, f"Unregistered relation: {verb}")
            for a, v, b in [(x, verb, y), (y, mirrors[verb], x)]:
                text = result[a]
                require(text.count("\n## Relationships\n") == 1, f"Missing Relationships: {a}")
                head, rest = text.split("\n## Relationships\n")
                body, sep, tail = rest.partition("\n## ")
                prefix = v + " :: "
                row = prefix + f"[[{folder}/{b}]]"
                lines = body.rstrip().splitlines()
                for i, line in enumerate(lines):
                    if line.startswith(prefix):
                        lines[i] += ", " + row[len(prefix):]
                        break
                else:
                    lines.append(row)
                result[a] = head + "\n## Relationships\n" + "\n".join(lines) + "\n" + sep + tail
                known[a, v, b] += 1
    require(edges(result, folder) == known, "Unexpected typed edge changes")
    check_links(plan, result, folder)
    audit_review(plan, result, folder)
    return {k: v for k, v in result.items() if v != docs[k]}


def checkpoint(plan, drafts, sources):
    data = json.dumps([plan, drafts, sources], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()


def run_step(args, root, work, plan, active):
    folder = plan.get("concepts", "concepts").rstrip("/")
    source_dir = plan.get("source_dir", "sources").rstrip("/")
    require(folder != source_dir, "Concepts and sources need separate directories")
    before = pages(root, folder)
    if args.step == "catalog":
        output = catalog(plan, before, folder)
    else:
        drafts = pages(work, folder)
        docs = {**before, **drafts}
        sources = pages(work, source_dir)
        require(set(sources) == {s["id"] for s in plan["sources"]}, "Source drafts differ from plan")
        require(all(s in drafts for _, s, level, _ in plan["routes"]
                    if level not in ("source", "review")), "Missing concept draft")
        coverage(plan, docs, sources, folder, source_dir)
        if args.step == "candidates":
            output = candidates(plan, docs, folder)
            if args.packet_chars is not None:
                for packet in review_packets(output, args.packet_chars):
                    print(json.dumps(packet, ensure_ascii=False, separators=(",", ":")))
                return
        elif args.step == "wire":
            changes = wire(plan, before, docs, folder)
            for k in changes:
                path = inside(work, folder + "/" + k + ".md")
                require(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),
                        f"Linked draft: {path}")
            for k, text in changes.items():
                path = inside(work, folder + "/" + k + ".md")
                require(not path.is_symlink(), f"Linked draft: {path}")
                path.write_text(text, encoding="utf-8")
            output = {"wired": sorted(changes)}
        else:
            check_links(plan, docs, folder)
            audit_review(plan, docs, folder)
            if args.step == "verify":
                for name, staged in [(folder, drafts), (source_dir, sources)]:
                    live = pages(root, name)
                    require(all(live.get(k) == v for k, v in staged.items()), f"Published {name} differ")
            else:
                expected = edges(before, folder)
                for x, mode, verb, y, *_ in plan["links"]:
                    if mode == "typed":
                        expected[x, verb, y] += 1
                        expected[y, plan["mirrors"][verb], x] += 1
                require(edges(docs, folder) == expected, "Unplanned change to typed relationships")
                for x, draft in drafts.items():
                    prior = Counter(targets(section(before.get(x, ""), "Across sources"), source_dir))
                    current = Counter(targets(section(draft, "Across sources"), source_dir))
                    require(not prior - current, f"Lost provenance: {x}")
                originals = pages(root, source_dir)
                for x, draft in sources.items():
                    prior = set(targets(section(originals.get(x, ""), "Filed into"), folder))
                    current = set(targets(section(draft, "Filed into"), folder))
                    require(prior <= current, f"Lost earlier filing: {x}")
                    require(current - prior <= docs.keys(), f"Unknown filing: {x}")
            output = {"concepts": sorted(drafts), "sources": sorted(sources)}
    if active and args.step in ("check", "verify"):
        digest = checkpoint(plan, drafts, sources)
        if args.step == "check":
            active["checked"] = digest
        else:
            require(active.get("checked") == digest, "Run check on these exact drafts before publication")
    return output


def progress(state):
    if not state:
        return {"status": "idle"}
    index = state["verified"]
    count = len(state["queue"])
    active = state.get("active")
    result = {"status": "complete" if index == count else "active" if active else "ready",
              "verified": index, "total": count, "run": state["run"]}
    if active:
        result.update(state["queue"][index], plan=active["plan"], checked="checked" in active)
    return result


def dispatch(args, root, state):
    step = args.step
    if step in ("status", "resume"):
        return progress(state)
    if step == "abort":
        require(state and args.run == state["run"], "Supply current --run ID to abort")
        state.clear()
        return progress(state)
    if step == "next":
        require(state, "Run schedule first")
        require(not state.get("active"), "Source in progress. Use resume")
        index = state["verified"]
        if index < len(state["queue"]):
            work = Path(state["work"]) / state["run"] / str(index + 1)
            work.mkdir(mode=0o700, parents=True, exist_ok=True)
            state["active"] = {"plan": str(work / "plan.json")}
        return progress(state)

    path = args.plan.resolve()
    work = path.parent
    require(root != work and root not in work.parents and work not in root.parents,
            "Use a separate private work directory outside the wiki")
    plan = json.loads(path.read_text(encoding="utf-8"))
    if step == "schedule":
        queue = schedule(plan)
        if state and not args.restart and queue == state["queue"]:
            return progress(state)
        require(not state or state["verified"] == len(state["queue"]),
                "Unfinished schedule. Use resume")
        state.update(queue=queue, verified=0, work=str(work), run=uuid.uuid4().hex)
        return progress(state)

    active = state.get("active")
    if plan.get("mode") == "joint":
        require(not state or state["verified"] == len(state["queue"]),
                "Joint plan blocked by unfinished schedule")
    else:
        require(len(plan["sources"]) == 1, "Use schedule and verify one source at a time")
        require(active, "Run schedule and next first")
        current = state["queue"][state["verified"]]
        source = plan["sources"][0]
        require(source["id"] == current["id"] and source.get("parts") == current["parts"],
                "Plan must match the active source and all scheduled parts")
        require(str(path) == active["plan"], "Use the active plan path from resume")
    result = run_step(args, root, work, plan, active)
    if active and step == "verify":
        state["verified"] += 1
        del state["active"]
        result["progress"] = progress(state)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    controls = {"next", "status", "resume", "abort"}
    parser.add_argument("step", choices=sorted(controls | {"schedule", "catalog", "candidates",
                                                          "wire", "check", "verify"}))
    parser.add_argument("plan", type=Path, nargs="?")
    parser.add_argument("--run", help="Confirm the run ID for abort")
    parser.add_argument("--restart", action="store_true", help="Repeat a completed schedule")
    parser.add_argument("--packet-chars", type=int, help="Stream candidates as JSONL review packets")
    args = parser.parse_args()
    if (args.step in controls) != (args.plan is None):
        parser.error("Supply a JSON path only for schedule or a plan step")
    if args.restart and args.step != "schedule":
        parser.error("--restart requires schedule")
    if args.packet_chars is not None and (args.step != "candidates" or args.packet_chars < 1):
        parser.error("--packet-chars requires candidates and a positive size")
    root = Path.cwd().resolve()
    # A single transaction serializes competing clients, including different scratch paths.
    home = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    directory = home / "wiki-scaffold"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    key = hashlib.sha256(os.fsencode(root)).hexdigest()
    with closing(sqlite3.connect(str(directory / (key + ".sqlite3")), timeout=15)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS ingest (id INTEGER PRIMARY KEY, state TEXT)")
        row = db.execute("SELECT state FROM ingest WHERE id=1").fetchone()
        state = json.loads(row[0]) if row else {}
        output = dispatch(args, root, state)
        if args.step in ("schedule", "next", "check", "verify", "abort"):
            db.execute("INSERT OR REPLACE INTO ingest VALUES (1, ?)", (json.dumps(state),))
    if output is not None:
        print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error) as exc:
        sys.exit(f"Ingest: {exc}")
