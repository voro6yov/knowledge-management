"""Render the schema-dependent part of AGENTS.md from a JSON spec on stdin."""
import json
import sys


DEFAULT_MATURITY = ["seedling", "growing", "evergreen"]


def label(value):
    if (not isinstance(value, str) or not value.strip() or value != value.strip()
            or any(c in value for c in "\r\n`") or "::" in value):
        raise ValueError(f"invalid schema label: {value!r}")
    return value


def names(values, field):
    if not isinstance(values, list):
        raise ValueError(f"{field} must be a list")
    result = [label(value) for value in values]
    if len(set(result)) != len(result):
        raise ValueError(f"duplicate value in {field}")
    return result


def quoted(values):
    return ", ".join(f"`{value}`" for value in values) or "none"


def mirrors(relationships):
    if not isinstance(relationships, list) or not relationships:
        raise ValueError("expected at least one relationship")
    result = {}
    for row in relationships:
        if not isinstance(row, dict):
            raise ValueError("expected a relationship object")
        verb = label(row.get("verb"))
        if set(row) == {"verb", "symmetric"} and row["symmetric"] is True:
            inverse = verb
        elif set(row) == {"verb", "inverse"} and row["inverse"] != verb:
            inverse = label(row["inverse"])
        else:
            raise ValueError(f"invalid mirror declaration for {verb}")
        if verb in result or inverse in result:
            raise ValueError(f"overlapping relationship: {verb} / {inverse}")
        result[verb] = inverse
        result[inverse] = verb
    return result


def render(spec):
    if not isinstance(spec, dict):
        raise ValueError("expected a spec object")
    fields = spec.get("frontmatter")
    if not isinstance(fields, dict) or not {"concept", "source"} <= fields.keys():
        raise ValueError("missing concept or source frontmatter")
    lines = ["## Frontmatter", "", "Use the declared keys for each page type."]
    for page, keys in fields.items():
        keys = names(keys, page)
        if page == "concept" and not {"kind", "maturity"} <= set(keys):
            raise ValueError("concept requires kind and maturity")
        lines.append(f"- `{label(page)}`: {quoted(keys)}")

    states = names(spec.get("maturity_scheme", DEFAULT_MATURITY), "maturity_scheme")
    if not states:
        raise ValueError("empty maturity scheme")
    lines += ["", "## Maturity", "", f"- Allowed: {quoted(states)}",
              f"- Initial: `{states[0]}`"]
    if states == DEFAULT_MATURITY:
        lines += ["- Start thin pages as `seedling`. Move a `seedling` to `growing` on a second "
                  "source or richer relationships. A substantial single-source page "
                  "can also qualify after review. Reserve `evergreen` for editorial approval.",
                  "- Lint: flag stalled seedlings and suggest review for developed "
                  "single-source pages. Source count alone cannot justify demotion."]
    else:
        lines.append("- Change state only on explicit evidence or approval. "
                     "Never infer a transition from list order or source count.")
    operations = names(spec.get("operations"), "operations")
    if "unify" in operations:
        if states != DEFAULT_MATURITY and "unify_maturities" not in spec:
            lines.append("- Unify: confirm eligible states with the user before selection.")
        else:
            eligible = names(spec.get("unify_maturities", states[1:]), "unify_maturities")
            if not eligible or not set(eligible) <= set(states):
                raise ValueError("unify_maturities must be a nonempty subset of maturity_scheme")
            lines.append(f"- Unify: {quoted(eligible)}")
    elif "unify_maturities" in spec:
        raise ValueError("unify_maturities requires unify")

    lines += ["", "## Relationships", "", "Allowed Dataview verb → mirror:"]
    for verb, inverse in mirrors(spec.get("relationships")).items():
        lines.append(f"- `{verb}` → `{inverse}`")
    return "\n".join(lines)


if __name__ == "__main__":
    try:
        print(render(json.load(sys.stdin)))
    except ValueError as exc:
        sys.exit(f"ERROR: {exc}")
