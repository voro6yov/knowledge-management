"""Inspect existing wikis without writes, or finish a fresh shared scaffold."""
import argparse
import json
import os
from pathlib import Path

IMPORT = "@AGENTS.md"
REQUIRED = {"conventions", "ingest", "query"}
OPTIONAL = {"lint", "unify", "evaluate"}


def inspect(root):
    agents, claude = root / "AGENTS.md", root / "CLAUDE.md"
    if agents.is_symlink() or claude.is_symlink():
        raise ValueError("Resolve linked schema files manually")
    if agents.is_file():
        if claude.exists() and claude.read_text().strip() != IMPORT:
            raise ValueError("Two independent instruction files. Confirm the schema manually")
        schema, skills = agents, ".agents/skills"
    elif claude.is_file() and claude.read_text().strip() != IMPORT:
        schema, skills = claude, ".claude/skills"
    else:
        raise ValueError("Missing schema or dangling import")
    if not schema.read_text().strip():
        raise ValueError("Empty schema")
    return {"schema": schema.name, "skills": skills}


def link(root):
    """Only create new entries. Never replace or migrate an existing layout."""
    schema = root / "CLAUDE.md"
    skills = root / ".agents/skills"
    folder = root / ".claude/skills"
    if os.path.lexists(schema) or os.path.lexists(folder):
        raise ValueError("Claude instructions or skills already exist")
    if any(p.is_symlink() for p in (root / ".agents", skills, folder.parent)):
        raise ValueError("Refusing linked output directories")
    inspect(root)
    names = REQUIRED | {n for n in OPTIONAL if os.path.lexists(skills / n)}
    for name in names:
        path = skills / name
        entry = path / "SKILL.md"
        if path.is_symlink() or entry.is_symlink() or not entry.is_file():
            raise ValueError(f"Missing or linked skill: {name}")
    folder.mkdir(parents=True)
    created = []
    try:
        for name in sorted(names):
            dest = folder / name
            dest.symlink_to(Path("../../.agents/skills") / name, target_is_directory=True)
            created.append(dest)
        with schema.open("x") as stream:
            created.append(schema)
            stream.write(IMPORT + "\n")
    except OSError:
        for path in reversed(created):
            path.unlink()
        folder.rmdir()
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["inspect", "link"])
    parser.add_argument("wiki", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "link":
            link(args.wiki)
        print(json.dumps(inspect(args.wiki)))
    except (OSError, ValueError) as error:
        parser.error(str(error))
