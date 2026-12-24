"""Portable, offline helpers for the wiki's staged ingest. Python 3.8+."""
import argparse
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


def kir(plan):
    units, checks = {}, {}
    require(plan["sources"], "No admitted sources")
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
    units, _, routes = resolve(plan, docs)
    ranker = Ranker(docs)
    relations = edges(docs, folder)
    focus = {s for s, level in routes.values() if level not in ("source", "review")}
    selected = {}
    pairs = []
    for left, verb, right, evidence in plan["relations"]:
        (x, lx), (y, ly) = routes[left], routes[right]
        if {lx, ly} & {"source", "review"}:
            state = "unresolved"
        else:
            state = "internal" if x == y else "review"
        pairs.append([left, x, verb, right, y, state, evidence])
    for k in sorted(focus):
        contributions = [text for uid, (_, text) in units.items()
                         if routes[uid][0] == k and routes[uid][1] not in ("source", "review")]
        query = words(k + " " + ranker.rows[k][1] + " " + " ".join(contributions))
        ranked = ranker.rank(query, docs.keys() - focus)
        adjacent = {y for x, _, y in relations if x == k} | {x for x, _, y in relations if y == k}
        for x in ranked[:2] + [x for x in ranked if x in adjacent][:1]:
            sentences = re.split(r"(?<=[.!?。])\s+|\n+", section(docs[x], "What it is"))
            best = max(sentences, key=lambda s: ranker.score(query, words(s)))
            selected[x] = ranker.rows[x] + [best[:240]]
    scope = focus | selected.keys()
    return dict(filed={x: ranker.rows[x] for x in sorted(focus)}, candidates=selected,
                relations=pairs, existing=sorted(e for e in relations if set(e[::2]) <= scope))


def coverage(plan, docs, sources, folder, source_dir):
    units, checks, routes = resolve(plan, docs)
    for item in plan["sources"]:
        slug = item["id"]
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
    return {k: v for k, v in result.items() if v != docs[k]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["catalog", "candidates", "wire", "check", "verify"])
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    work = args.plan.resolve().parent
    require(root != work and root not in work.parents and work not in root.parents,
            "Use a separate private work directory outside the wiki")
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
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
    print(json.dumps(output, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, KeyError, OSError) as exc:
        sys.exit(f"Ingest: {exc}")
