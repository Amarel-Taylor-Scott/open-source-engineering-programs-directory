"""Open-Source Engineering & Developer Programs Directory CLI.

Search, filter, and export the curated registry of open-source data engines,
scientific computing, visualization, GIS, publishing, container, and developer
programs, and regenerate README.md from data.py.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import asdict
from pathlib import Path

from __version__ import __version__
from data import TOOLS, Category, Tool


def _matches(t: Tool, query: str) -> bool:
    q = query.lower()
    hay = " ".join(
        [t.name, t.org, t.category.value, t.category.label, t.license, t.note, " ".join(t.tags)]
    ).lower()
    return q in hay


def _to_dict(t: Tool) -> dict:
    out = asdict(t)
    out["category"] = t.category.value
    out["tags"] = list(t.tags)
    return out


def _source_tag(t: Tool) -> str:
    if t.open_source:
        return "[OSS]"
    if t.license != "Proprietary":
        return "[SRC]"
    return "[PROP]"


def _print_table(tools: list[Tool]) -> None:
    if not tools:
        print("No entries matched.")
        return
    name_width = max(len(t.name) for t in tools)
    org_width = max(len(t.org) for t in tools)
    for t in sorted(tools, key=lambda item: (item.category.value, item.name.lower())):
        print(
            f"{_source_tag(t)} {t.name.ljust(name_width)}  "
            f"{t.org.ljust(org_width)}  [{t.category.label}] ({t.license})"
        )


def cmd_list(args: argparse.Namespace) -> int:
    tools = list(TOOLS)
    if args.category:
        tools = [t for t in tools if t.category.value == args.category]
    if args.open_source:
        tools = [t for t in tools if t.open_source]
    if args.proprietary:
        tools = [t for t in tools if not t.open_source]
    _print_table(tools)
    print(f"\n{len(tools)} entry(ies).")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    tools = [t for t in TOOLS if _matches(t, args.query)]
    _print_table(tools)
    print(f"\n{len(tools)} match(es) for {args.query!r}.")
    return 0


def cmd_categories(_: argparse.Namespace) -> int:
    counts: dict[str, int] = {}
    for t in TOOLS:
        counts[t.category.label] = counts.get(t.category.label, 0) + 1
    width = max(len(k) for k in counts)
    for label in sorted(counts):
        print(f"{label.ljust(width)}  {counts[label]}")
    print(f"\n{len(counts)} categories, {len(TOOLS)} entries.")
    return 0


def cmd_stats(_: argparse.Namespace) -> int:
    oss = sum(1 for t in TOOLS if t.open_source)
    print(f"entries:       {len(TOOLS)}")
    print(f"open_source:   {oss}")
    print(f"proprietary:   {len(TOOLS) - oss}")
    print(f"categories:    {len({t.category for t in TOOLS})}")
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    rows = [_to_dict(t) for t in TOOLS]
    if args.format == "json":
        print(json.dumps(rows, indent=2))
    else:
        cols = ["name", "org", "category", "open_source", "license", "url", "note"]
        w = csv.writer(sys.stdout)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])
    return 0


def cmd_generate(_: argparse.Namespace) -> int:
    from report import generate

    readme = Path(__file__).parent / "README.md"
    readme.write_text(generate() + "\n", encoding="utf-8")
    print(f"Wrote {readme} ({len(TOOLS)} entries).")
    return 0


def cmd_version(_: argparse.Namespace) -> int:
    print(f"open-source-engineering-programs-directory {__version__}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="oss-eng-dir",
        description="Open-Source Engineering & Developer Programs Directory CLI",
    )
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command")

    pl = sub.add_parser("list", help="List entries")
    pl.add_argument("--category", choices=[c.value for c in Category])
    pl.add_argument("--open-source", action="store_true", help="Only open-source entries")
    pl.add_argument("--proprietary", action="store_true", help="Only proprietary entries")
    pl.set_defaults(func=cmd_list)

    ps = sub.add_parser("search", help="Search name, maintainer, license, note, and tags")
    ps.add_argument("query")
    ps.set_defaults(func=cmd_search)

    sub.add_parser("categories", help="List categories and counts").set_defaults(func=cmd_categories)
    sub.add_parser("stats", help="Registry statistics").set_defaults(func=cmd_stats)

    pe = sub.add_parser("export", help="Export the registry")
    pe.add_argument("--format", choices=["json", "csv"], default="json")
    pe.set_defaults(func=cmd_export)

    sub.add_parser("generate", help="Regenerate README.md").set_defaults(func=cmd_generate)
    sub.add_parser("version", help="Print version").set_defaults(func=cmd_version)
    return p


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if not getattr(args, "command", None):
        parser.print_help()
        sys.exit(0)
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
