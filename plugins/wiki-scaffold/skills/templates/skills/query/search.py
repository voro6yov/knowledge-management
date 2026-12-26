"""Offline page-first retrieval and pre-answer coverage checks. Python 3.8+."""
import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


def terms(value):
    stop = set("a an the to at in of this that on for what which how do is has it are and or with by as should from can does why be we".split())
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in re.findall(r"[\w]+", value.casefold()) if w not in stop]


def page(key):
    return key.rsplit("@", 1)[0]


def interleave(groups):
    seen = set()
    for i in range(max(map(len, groups), default=0)):
        for group in groups:
            if i < len(group) and group[i] not in seen:
                seen.add(group[i])
                yield group[i]


class Search:
    def __init__(self, blocks):
        self.blocks = blocks
        self.pages = defaultdict(list)
        self.index = defaultdict(dict)
        self.length = {}
        for key, text in blocks.items():
            self.pages[page(key)].append(key)
            words = terms(text)
            self.length[key] = len(words)
            for word, freq in Counter(words).items():
                self.index[word][key] = freq
        self.avg = sum(self.length.values()) / max(1, len(blocks)) or 1
        self.titles = {p: set(terms(blocks[ids[0]].splitlines()[0].split(" / ")[0]))
                       for p, ids in self.pages.items()}

    def rank(self, query, breadth=20):
        scores = Counter()
        weights = {}
        for word in sorted(set(terms(query))):
            hits = self.index.get(word, {})
            weights[word] = math.log((1 + len(self.blocks)) / (0.5 + len(hits)))
            for key, freq in hits.items():
                scores[key] += weights[word] * freq * 2.2 / (freq + .3 + .9 * self.length[key] / self.avg)
        pages = {}
        for p, ids in self.pages.items():
            best = sorted((scores[i] for i in ids if scores[i]), reverse=True)[:3]
            if best:
                bonus = sum(w for term, w in weights.items() if term in self.titles[p])
                pages[p] = best[0] + .16 * sum(best[1:]) + .55 * bonus
        chosen = sorted(pages, key=pages.get, reverse=True)[:breadth]
        keys = [z for p in chosen for z in self.pages[p] if scores[z]]
        keys.sort(key=lambda z: scores[z] + .28 * pages[page(z)], reverse=True)
        return chosen, keys

    def candidates(self, question, needs, baseline, links=None, limit=4800):
        if not needs or not question.strip() or limit <= 0:
            raise ValueError("Missing question, needs or screening budget")
        ranks = [self.rank(q) for q in list(needs) + [question]]
        groups = [r[1] for r in ranks]
        first = list(interleave(groups))
        original = list(baseline)
        combined = list(interleave([first[::2], original, first[1::2]]))
        linked = list(dict.fromkeys(y for x in combined[:24] for y in (links or {}).get(x, [])[:2]))
        order = interleave([combined[i::6] for i in range(6)] + [linked])
        pool = []
        room = limit
        for z in order:
            cost = 1 + len(self.blocks[z].split())
            if cost <= room:
                pool.append(z)
                room -= cost
            if room < 2:
                break
        return dict(pages=[r[0] for r in ranks], ranked=[g[:30] for g in groups],
                    pool=pool, linked=linked, words=limit-room)


def assemble(blocks, pool, reviews, budget=2400, baseline=()):
    """Prefer a whole minimum proof for each need. Record unresolved needs."""
    if not reviews or budget <= 0 or len(set(pool)) != len(pool):
        raise ValueError("Invalid review or budget")
    packet = {}
    remaining = budget
    gaps = []
    for idx, row in enumerate(reviews):
        keys, gap = row
        if (not isinstance(keys, list) or not isinstance(gap, str)
                or len(set(keys)) != len(keys) or not set(keys) <= set(pool)
                or (not keys and not gap.strip())):
            raise ValueError("Each need requires inspected evidence or a gap")
        cost = sum(1 + len(blocks[z].split()) for z in keys if z not in packet)
        if cost > remaining:
            gaps.append([idx, "Evidence group exceeds remaining budget"])
            continue
        if gap.strip():
            gaps.append([idx, gap])
        packet.update((z, blocks[z]) for z in keys)
        remaining -= cost
    selected = list(packet)
    for z in dict.fromkeys(list(baseline) + list(pool)):
        cost = 1 + len(blocks[z].split())
        if z in pool and z not in packet and cost <= remaining:
            packet[z] = blocks[z]
            remaining -= cost
    return dict(packet=packet, reviewed=selected, gaps=gaps, words=budget-remaining)


def prepare(question, blocks, needs, baseline=None, limit=4800, budget=2400):
    """Build a private review packet. Keep the full corpus outside the review."""
    if (not isinstance(needs, list) or not 2 <= len(needs) <= 5
            or any(not isinstance(n, str) or not n.strip() for n in needs)):
        raise ValueError("Expected 2–5 independent searches")
    if any(type(n) is not int or n <= 0 for n in (budget, limit)):
        raise ValueError("Expected positive word budgets")
    index = Search(blocks)
    if baseline is None:
        baseline = index.rank(question)[1]
    if not isinstance(baseline, list) or not set(baseline) <= blocks.keys():
        raise ValueError("Unknown baseline passages")
    pool = index.candidates(question, needs, baseline, limit=limit)["pool"]
    return dict(question=question, needs=needs, pool=pool,
                blocks={k: blocks[k] for k in pool}, budget=budget,
                baseline=[k for k in baseline if k in pool])


def handoff(question, blocks, needs, pool, reviews, budget=2400, baseline=()):
    """Expose only the original question and citable evidence to synthesis."""
    if not question.strip() or not 2 <= len(needs) <= 5 or len(reviews) != len(needs):
        raise ValueError("Expected the original question and one review per need")
    result = assemble(blocks, pool, reviews, budget, baseline)
    return dict(question=question, evidence=result["packet"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=["prepare", "handoff", "search", "assemble"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.file.read_text(encoding="utf-8"))
        if args.step == "search":
            fn = Search(spec.pop("blocks")).candidates
        else:
            fn = dict(prepare=prepare, handoff=handoff, assemble=assemble)[args.step]
        print(json.dumps(fn(**spec), ensure_ascii=False))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))
