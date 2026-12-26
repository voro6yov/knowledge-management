"""Apply reviewed passage replacements to a fixed-budget packet (Python 3.8+)."""
import argparse
import json
from pathlib import Path


def refine(original, candidates, budget, protected, swaps):
    """Count the passage ID and heading as part of each passage's cost."""
    def check(ok, message):
        if not ok:
            raise ValueError(message)

    check(type(budget) is int and budget > 0, "Expected positive word budget")
    check(isinstance(original, dict) and isinstance(candidates, dict), "Expected passage maps")
    check(not original.keys() & candidates.keys(), "Ambiguous passage ID")
    docs = {**original, **candidates}
    check(all(isinstance(k, str) and len(k.split()) == 1 and isinstance(v, str)
              and v.strip() for k, v in docs.items()), "Invalid passage")
    check(isinstance(protected, list) and set(protected) <= original.keys(), "Unknown protected ID")
    check(isinstance(swaps, list), "Expected ordered swaps")

    def cost(keys):
        return sum(1 + len(docs[k].split()) for k in keys)

    kept = original.copy()
    added, displaced = [], []
    check(cost(kept) <= budget, "Initial packet exceeds budget")
    for swap in swaps:
        need, add, drop = swap["gap"], swap["add"], swap["drop"]
        check(isinstance(need, str) and need.strip(), "Missing evidence gap")
        check(isinstance(add, list) and add and isinstance(drop, list), "Invalid replacement")
        check(len(add) == len(set(add)) and set(add) <= candidates.keys() - kept.keys(),
              "Unknown or repeated addition")
        check(len(drop) == len(set(drop)) and set(drop) <= original.keys() & kept.keys(),
              "Unknown or repeated displacement")
        check(not set(drop).intersection(protected), "Cannot evict protected evidence")
        check(cost(added + add) <= budget // 4, "Expansion exceeds quarter budget")
        check(cost(kept) - cost(drop) + cost(add) <= budget, "Replacement exceeds budget")
        for key in drop:
            del kept[key]
        kept.update((key, docs[key]) for key in add)
        added.extend(add)
        displaced.extend(drop)
    return dict(packet=kept, words=cost(kept), added=added, displaced=displaced, swaps=swaps)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    try:
        print(json.dumps(refine(**json.loads(parser.parse_args().input.read_text(encoding="utf-8"))),
                         ensure_ascii=False))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(str(exc))
