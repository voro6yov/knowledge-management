"""Propose cross-passage reading links within a source. Never asserts entailment."""
import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

PAIRS = (
    ("definition/use", r"\b(?:defines?|means|accepts|parameters?|denotes|signature|takes)\b",
     r"\b(?:calls?|example|appl\w+|uses?|invokes?|listing)\b|\w+\("),
    ("method/measurement", r"\b(?:method|approach|procedure|algorithm|strategy|estim\w+|retriev\w+|model)\b",
     r"\b(?:measured|reported|sample|results?|experiment|evaluat\w+|scored?|precision|recall)\b|\d+%"),
    ("rule/exception", r"\b(?:requires?|must|default|should|rule|can|when|always)\b",
     r"\b(?:unless|except\w*|only|but|however|cannot|limitation\w*|instead|fails?|without)\b")
)


def companions(blocks, sources, limit=3):
    if type(limit) is not int or limit < 1:
        raise ValueError("Expected positive link limit")
    groups = defaultdict(list)
    roles, terms = {}, {}
    for key, names in sources.items():
        if key not in blocks or not isinstance(names, list) or not names:
            raise ValueError("Each passage needs a known source")
        for name in names:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Invalid source")
            groups[name].append(key)
        body = blocks[key].split("\n", 1)[-1].lower()
        roles[key] = [(bool(re.search(l, body)), bool(re.search(r, body))) for _, l, r in PAIRS]
        terms[key] = set(re.findall(r"\b[^\W\d][\w-]{3,}\b", body))
    df = Counter(t for words in terms.values() for t in words)
    proposals = defaultdict(dict)
    for source, keys in groups.items():
        index = defaultdict(list)
        for key in keys:
            for term in sorted(terms[key]):
                if df[term] <= max(3, len(terms) * .06):
                    index[term].append(key)
        for key in keys:
            scores = Counter()
            for term in sorted(terms[key]):
                for other in index.get(term, ()):
                    if other != key:
                        scores[other] += math.log(1 + len(terms)/df[term]) * (3 if "_" in term else 1)
            for other, score in scores.items():
                shared = terms[key] & terms[other]
                if len(shared) < 2 and not any("_" in word for word in shared):
                    continue
                matches = [name for (name, _, _), (a, b), (x, y) in
                           zip(PAIRS, roles[key], roles[other]) if (a and y) or (b and x)]
                if matches:
                    weight = score / math.sqrt(max(1, len(terms[other])))
                    proposals[key][other] = (weight, matches, source)
    return {key: [dict(target=z, roles=items[z][1], source=items[z][2])
                  for z in sorted(items, key=lambda item: (-items[item][0], item))[:limit]]
            for key, items in proposals.items()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimental-f", action="store_true", required=True,
                        help="Explicitly enable experimental companion proposals for this run")
    parser.add_argument("input", type=Path)
    print(json.dumps(companions(**json.loads(parser.parse_args().input.read_text(encoding="utf-8"))),
                     ensure_ascii=False))
