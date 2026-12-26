"""Read a frozen evaluation bundle and report verdicts separately from evidence audits."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

STAGES = ("raw", "wiki", "retrieved", "answer")
FAILURES = ("source", "ingest", "retrieval", "generation")


def require(value, message):
    if not value:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def unique(items):
    result = {}
    for key, value in items:
        require(key not in result, f"Duplicate key {key}")
        result[key] = value
    return result


def trace(steps, docs):
    """Validate the reviewer's evidence. No semantic verdict from string matching."""
    require(isinstance(steps, dict) and steps and set(steps) <= set(STAGES), "Bad stage names")
    states = []
    for stage in STAGES:
        row = steps.get(stage, {"state": "unknown"})
        state = row["state"]
        require(state in ("yes", "no", "unknown"), f"Invalid state for {stage}")
        if state == "yes":
            key, quote = row["ref"], row["quote"]
            require(text(quote) and text(key) and quote in docs.get(stage, {}).get(key, ""),
                    f"Quote absent from {stage}: {key}")
        if state == "no":
            require(docs.get(stage) and text(row.get("reason")), f"Missing negative review for {stage}")
        states.append(state)
    first = next((i for i, state in enumerate(states) if state != "yes"), None)
    loss = ("supported" if first is None else
            "unknown" if states[first] == "unknown" else FAILURES[first])
    return loss, states[-1] == "yes" and loss in FAILURES[:-1]


def evidence_location(grade, docs, loss):
    """Locate annotated sets independently of correctness or the first-loss trace."""
    options = grade.get("evidence_sets")
    if options is None:
        return {"ingest": "source_only", "source": "source_gap"}.get(loss, "unknown")
    require(isinstance(options, list) and options, "Expected evidence alternatives")
    positions = grade.get("positions", {})
    require(isinstance(positions, dict), "Invalid positions")
    for key, pos in positions.items():
        require(key in docs["wiki"] or key in docs["retrieved"], "Unknown passage position")
        require(isinstance(pos, list) and len(pos) == 3 and text(pos[0])
                and isinstance(pos[1], str) and type(pos[2]) is int and pos[2] >= 0,
                "Expected page, section and ordinal")
    levels = ("present", "nearby", "same_section", "same_page", "other_page", "unknown")
    retrieved = docs["retrieved"]

    def distance(key):
        if key in retrieved and docs["wiki"][key] in retrieved[key]:
            return 0
        if not retrieved or key not in positions or not retrieved.keys() <= positions.keys():
            return 5
        page, heading, number = positions[key]
        same = [positions[r] for r in retrieved if positions[r][0] == page]
        if not same:
            return 4
        if any(abs(i - number) <= 3 for _, _, i in same):
            return 1
        return 2 if heading and any(h == heading for _, h, _ in same) else 3

    scores = []
    for group in options:
        require(isinstance(group, list) and group and all(text(k) for k in group)
                and set(group) <= docs["wiki"].keys(), "Unknown wiki evidence")
        scores.append(max(map(distance, group)))
    return levels[min(scores)]


def dimensions(grade):
    review = grade.get("dimensions")
    if review is None:
        return []
    fields = {
        "basis": ("source", "reviewer", "inference", "mixed", "unknown"),
        "accuracy": ("consistent", "contradicted", "unknown"),
        "coverage": ("full", "partial", "absent"),
        "attribution": ("clear", "confused", "unknown"),
    }
    require(isinstance(review, dict) and set(review) == set(fields), "Missing diagnostic dimension")
    for key, allowed in fields.items():
        require(review[key] in allowed, f"Invalid dimension {key}")
    return [key + "=" + review[key] for key in fields]


def summarize(data):
    cases = data["cases"]
    require(isinstance(cases, dict) and cases and data["runs"], "Empty suite")
    for key, spec in cases.items():
        criteria = spec["criteria"]
        require(text(key) and text(spec["question"]) and isinstance(criteria, list) and criteria
                and all(text(c) for c in criteria) and len(set(criteria)) == len(criteria),
                f"Invalid criteria: {key}")
    fingerprint = hashlib.sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest()
    result = {"suite_sha256": fingerprint, "runs": {}, "disagreements": []}
    for name, run in data["runs"].items():
        require(text(name) and set(run["cases"]) == set(cases), f"Case mismatch: {name}")
        counts, details = Counter(), {}
        locations = Counter()
        diagnostics = Counter()
        scores = []
        citations = {}
        for key, spec in cases.items():
            row = run["cases"][key]
            grades = row["grades"]
            require(isinstance(grades, list) and len(grades) == len(spec["criteria"]),
                    f"Grade count mismatch: {name}/{key}")
            require(text(row["answer"]) and isinstance(row["retrieved"], dict), "Missing response")
            docs = {s: row.get(s, {}) for s in STAGES[:-1]}
            docs["answer"] = {"answer": row["answer"]}
            for stage, entries in docs.items():
                require(isinstance(entries, dict) and all(text(k) and text(v) for k, v in entries.items()),
                        f"Invalid {stage} evidence")
            if "citations" in row:
                refs = row["citations"]
                require(isinstance(refs, list) and all(text(ref) for ref in refs), "Invalid citation IDs")
                citations[key] = {"total": len(refs), "unresolved": [x for x in refs if x not in docs["retrieved"]]}
            details[key] = []
            for criterion, grade in zip(spec["criteria"], grades):
                score = grade["score"]
                require((score is None or type(score) is int and score in (0, 1))
                        and text(grade["reason"]), "Invalid judge verdict")
                scores.append(score)
                loss, rescued = "unchecked", False
                if "trace" in grade:
                    loss, rescued = trace(grade["trace"], docs)
                location = evidence_location(grade, docs, loss)
                locations[location] += 1
                unit = grade.get("unit_text")
                echo = bool(text(unit) and grade.get("trace", {}).get("wiki", {}).get("quote") == unit)
                flags = dimensions(grade)
                diagnostics.update(flags)
                flag = ("accuracy=contradicted" in flags or "attribution=confused" in flags
                        or ("coverage=full" in flags and score == 0) or echo or rescued or (loss == "supported" and score == 0)
                        or (score == 1 and loss in FAILURES) or bool(grade.get("dispute")))
                counts[loss] += 1
                counts["rescued"] += int(rescued)
                counts["review"] += int(flag)
                details[key].append(dict(grade, criterion=criterion, first_loss=loss,
                                         evidence_location=location, verbatim_unit=echo,
                                         rescued=rescued, review=flag))
        result["runs"][name] = dict(points=scores.count(1), judged=len(scores)-scores.count(None),
                                    total=len(scores), counts=dict(counts), details=details, citations=citations,
                                    locations=dict(locations), diagnostics=dict(diagnostics), usage=run.get("usage"), config=run.get("config"))
    for key, spec in cases.items():
        for i, criterion in enumerate(spec["criteria"]):
            marks = {v: r["details"][key][i]["score"] for v, r in result["runs"].items()}
            if {0, 1} <= set(marks.values()):
                result["disagreements"].append(dict(case=key, criterion=criterion, scores=marks))
    return result


def markdown(report):
    def cell(x):
        return " ".join(str(x).split()).replace("|", "&#124;").replace("<", "&lt;")
    lines = ["# Wiki evaluation", "", "Suite SHA-256 `"+report["suite_sha256"]+"`", "",
             "|Run|Points|Judged|Total|Source|Ingest|Retrieval|Generation|Supported|Unknown|Unchecked|Rescued|Review|",
             "|"+"---|"*13]
    for name, run in report["runs"].items():
        cols = [name, run["points"], run["judged"], run["total"]]
        cols += [run["counts"].get(k, 0) for k in (*FAILURES, "supported", "unknown", "unchecked", "rescued", "review")]
        lines.append("|"+"|".join(map(cell, cols))+"|")
    lines += ["", "### Location of annotated evidence sets", ""]
    for name, run in report["runs"].items():
        lines.append("- " + cell(name) + " — " + ", ".join(
            key + " " + str(count) for key, count in sorted(run["locations"].items())))
    lines += ["", "Rescued and Review overlap the other columns. Unchecked means no trace was supplied.",
              "", "## Differences between runs"]
    for d in report["disagreements"]:
        lines.append(f"- {cell(d['case'])} · {cell(d['criterion'])} · {cell(d['scores'])}")
    for name, run in report["runs"].items():
        lines += ["", "## "+cell(name), "", "Usage · "+cell(run["usage"]), ""]
        if run.get("diagnostics"):
            lines += ["Diagnostic dimensions · " + cell(run["diagnostics"]), ""]
        if run["citations"]:
            refs = run["citations"]
            total = sum(r["total"] for r in refs.values())
            missing = [(k, x) for k, r in refs.items() for x in r["unresolved"]]
            lines += [f"Citation IDs present in retrieval · {total-len(missing)}/{total} "
                      f"across {len(refs)} cases. This checks identifiers only.", ""]
            for k, x in missing:
                lines.append(f"- Missing citation · {cell(k)} / {cell(x)}")
        for key, rows in run["details"].items():
            for i, r in enumerate(rows, 1):
                if r["score"] == 1 and not r["review"] and r["first_loss"] in ("supported","unchecked"):
                    continue
                lines.append(f"- {cell(key)}.{i} · {cell(r['criterion'])} · {r['first_loss']} · {cell(r['reason'])}")
                if r["evidence_location"] != "unknown":
                    lines.append("  - Evidence location · " + r["evidence_location"])
                if r["verbatim_unit"]:
                    lines.append("  - Review · Wiki quote repeats the extraction unit verbatim")
                if r.get("dimensions"):
                    lines.append("  - Dimensions · " + cell(r["dimensions"]))
                if r.get("dispute"):
                    lines.append("  - Review · "+cell(r["dispute"]))
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    try:
        report = summarize(json.loads(args.bundle.read_text(encoding="utf-8"), object_pairs_hook=unique))
        print(markdown(report) if args.markdown else json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.error(str(error))
