"""Command line: see `sfca-bible --help`."""

import argparse
import sys
from datetime import date
from pathlib import Path

from . import LANGS, ics, pdf, plan, site


def write_ics(args: argparse.Namespace) -> int:
    out = args.out / str(args.year)
    out.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        plans = {
            "reading": plan.reading(args.year),
            "study": plan.study(args.year, lang),
        }
        for kind, days in plans.items():
            path = out / f"bible-{kind}-{lang}.ics"
            path.unlink(missing_ok=True)
            if days:
                path.write_bytes(
                    ics.calendar(ics.TITLES[kind][lang], {kind: days}, lang)
                )
                print(f"{path}: {len(days)} events")
            else:
                print(f"{path}: skipped, no {kind} plan for {args.year}")
    return 0


def write_pdf(args: argparse.Namespace) -> int:
    for lang in LANGS:
        path = args.out / f"{args.year}-{lang}.pdf"
        pdf.write_calendar(path, args.year, lang)
        print(path)
        if plan.study(args.year, lang):
            path = args.out / f"{args.year}-bible-study-{lang}.pdf"
            pdf.write_study(path, args.year, lang)
            print(path)
    return 0


def check(args: argparse.Namespace) -> int:
    """Loading a plan already checks that every passage in it exists."""
    problems = 0
    print(f"reading: {len(plan.reading(args.year))} days")
    for lang in LANGS:
        days = plan.study(args.year, lang)
        if not days:
            print(f"study {lang}: no plan")
            problems += 1
            continue
        last = days[-1][0]
        print(f"study {lang}: {len(days)} weeks, {days[0][0]} to {last}")
        if last.year > args.year:
            print(f"study {lang}: runs into {last.year}")
            problems += 1
    return 1 if problems else 0


def write_site(args: argparse.Namespace) -> int:
    site.build(args.out, args.year, args.url)
    print(f"{args.out}: {args.year} to {args.year + site.AHEAD}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="sfca-bible", description=__doc__)
    commands = parser.add_subparsers(required=True)

    command = commands.add_parser("ics", help="write a year's calendar files")
    command.add_argument("year", type=int)
    command.add_argument("--out", type=Path, default=Path("build/ics"))
    command.set_defaults(run=write_ics)

    command = commands.add_parser(
        "pdf", help="write a year's calendar and study plan to print"
    )
    command.add_argument("year", type=int)
    command.add_argument("--out", type=Path, default=Path("build/pdf"))
    command.set_defaults(run=write_pdf)

    command = commands.add_parser("check", help="validate a year's plans")
    command.add_argument("year", type=int)
    command.set_defaults(run=check)

    command = commands.add_parser("site", help="write the web page and its feeds")
    command.add_argument("--year", type=int, default=date.today().year)
    command.add_argument("--out", type=Path, default=Path("build/site"))
    command.add_argument("--url", default="https://reading.sf-ca.org")
    command.set_defaults(run=write_site)

    args = parser.parse_args()
    try:
        return args.run(args)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
