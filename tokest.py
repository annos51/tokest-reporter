"""Command line entry point for the tokest reporter."""

import argparse
import json
import sys
from typing import Optional, Sequence, Tuple

import estimator
import report as report_mod


def parse_extensions(raw: Optional[str]) -> Tuple[str, ...]:
    if not raw:
        return report_mod.DEFAULT_EXTENSIONS
    items = []
    for chunk in raw.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        items.append(chunk if chunk.startswith(".") else "." + chunk)
    return tuple(items)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tokest", description="Estimate token counts per file."
    )
    parser.add_argument("paths", nargs="+", help="files or directories to scan")
    parser.add_argument(
        "--model",
        default=estimator.DEFAULT_MODEL,
        choices=estimator.model_names(),
        help="heuristic to apply",
    )
    parser.add_argument(
        "--json", action="store_true", help="emit JSON instead of a table"
    )
    parser.add_argument(
        "--top", type=int, default=None, help="show only the N largest files"
    )
    parser.add_argument(
        "--ext", default=None, help="comma separated extension allow list"
    )
    parser.add_argument(
        "--all", action="store_true", help="do not filter by extension"
    )
    parser.add_argument("--min-tokens", type=int, default=0)
    return parser


def run(args: argparse.Namespace) -> int:
    if args.top is not None and args.top < 0:
        print("tokest: --top must be zero or positive", file=sys.stderr)
        return 2
    if args.min_tokens < 0:
        print("tokest: --min-tokens must be zero or positive", file=sys.stderr)
        return 2
    rep = report_mod.build_report(
        args.paths,
        model=args.model,
        extensions=parse_extensions(args.ext),
        include_all=args.all,
    )
    rep.rows = [row for row in rep.rows if row.estimate.tokens >= args.min_tokens]
    if not rep.rows:
        print("tokest: no matching files", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(rep.as_dict(), indent=2, sort_keys=True))
    else:
        print(report_mod.format_table(rep, top=args.top))
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
