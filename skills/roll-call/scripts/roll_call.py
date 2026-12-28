"""Roll Call checks one-to-one coverage between two local collections."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import chain
from pathlib import Path

from inputs import Invalid, field, load


def index(items):
    grouped = defaultdict(list)
    for item in items:
        if item.key:
            grouped[item.key].append(item)
    return grouped


def compare(expected, actual, done=None, versioned=False):
    if not expected:
        raise Invalid("empty expected list. Confirm the intended scope")
    left, right = index(expected), index(actual)
    issues, pending = [], []
    matched = 0

    def flag(kind, key, before=(), after=(), detail=""):
        issues.append(
            {
                "kind": kind,
                "id": key,
                "expected": [r.where for r in before],
                "actual": [r.where for r in after],
                "detail": detail,
            }
        )

    for side, rows in [("expected", expected), ("actual", actual)]:
        for item in rows:
            if item.problem:
                flag(
                    "unverified_" + side,
                    item.key,
                    [item] if side == "expected" else [],
                    [item] if side == "actual" else [],
                    detail=item.problem,
                )
    for key in chain(left, (k for k in right if k not in left)):
        a, b = left.get(key, []), right.get(key, [])
        if len(a) > 1:
            flag("ambiguous_expected", key, a, b)
        if len(b) > 1:
            flag("duplicate", key, a, b)
        if not a:
            flag("extra", key, a, b)
        if len(a) != 1 or len(b) > 1 or a[0].problem or (b and b[0].problem):
            continue
        reason = ""
        if not b:
            flag("missing", key, a)
            reason = "missing"
        elif versioned and a[0].revision != b[0].revision:
            flag(
                "changed",
                key,
                a,
                b,
                f"expected revision {a[0].revision!r}, found {b[0].revision!r}",
            )
            reason = "changed"
        elif done is not None and b[0].status != done:
            flag(
                "unfinished",
                key,
                a,
                b,
                f"expected status {done!r}, found {b[0].status!r}",
            )
            reason = "unfinished"
        else:
            matched += 1
        if reason:
            pending.append({"id": key, "reason": reason, "revision": a[0].revision})

    counts = Counter(x["kind"] for x in issues)
    uncertain = any(
        k in counts
        for k in ("ambiguous_expected", "unverified_expected", "unverified_actual")
    )
    code = 2 if uncertain else int(bool(issues))
    return {
        "version": 1,
        "verdict": ["covered", "gaps", "incomplete"][code],
        "exit_code": code,
        "expected": len(expected),
        "actual": len(actual),
        "matched": matched,
        "counts": dict(sorted(counts.items())),
        "issues": issues,
        "remaining": pending,
        "scope": {
            "match": "exact, one result per ID",
            "revision": versioned,
            "required_status": done,
        },
    }


def safe_cell(s):
    # Keep the JSON report lossless. Prevent formula evaluation in spreadsheet exports.
    return (
        "'" + s
        if s.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠"))
        else s
    )


def export(report, dest):
    dest.mkdir(mode=0o700, exist_ok=False)
    (dest / "report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (dest / "remaining.json").write_text(
        json.dumps(report["remaining"], indent=2) + "\n", encoding="utf-8"
    )
    with (dest / "exceptions.csv").open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            ("issue", "id", "expected_location", "actual_location", "detail")
        )
        for r in report["issues"]:
            writer.writerow(
                [
                    safe_cell(v)
                    for v in (
                        r["kind"],
                        r["id"],
                        " | ".join(r["expected"]),
                        " | ".join(r["actual"]),
                        r["detail"],
                    )
                ]
            )


def parse_args():
    cli = argparse.ArgumentParser(
        description=__doc__,
        epilog="Exit 0 covered, 1 discrepancies, 2 incomplete or invalid.",
    )
    sub = cli.add_subparsers(required=True, dest="mode")
    snap = sub.add_parser(
        "snapshot", help="write a folder inventory with file revisions to stdout"
    )
    snap.add_argument("folder", type=Path)
    check = sub.add_parser("check", help="compare expected and actual entries")
    check.add_argument("expected", type=Path)
    check.add_argument("actual", type=Path)
    for side in ("expected", "actual"):
        check.add_argument(
            "--" + side + "-key", help="exact ID column name (default id)"
        )
        check.add_argument("--" + side + "-sheet", help="XLSX worksheet name")
        check.add_argument(
            "--" + side + "-revision",
            help="version column in table (folders use file hashes)",
        )
    check.add_argument("--status-key", help="actual results status column")
    check.add_argument("--done", help="exact completed state for --status-key")
    check.add_argument(
        "--json", action="store_true", help="return machine-readable results"
    )
    check.add_argument(
        "--save",
        type=Path,
        metavar="NEW_DIR",
        help="export JSON, exceptions CSV and review queue",
    )
    return cli.parse_args()


def run(opts):
    if opts.mode == "snapshot":
        if not opts.folder.is_dir():
            raise Invalid("snapshot requires a folder")
        rows = load(opts.folder, digest=True)
        if not rows or any(r.problem for r in rows):
            raise Invalid("empty folder or unreadable item. No snapshot produced")
        print(json.dumps([{"id": r.key, "sha256": r.revision} for r in rows], indent=2))
        return 0
    if opts.expected.samefile(opts.actual):
        raise Invalid("choose independent inputs")
    if (opts.status_key is None) != (opts.done is None):
        raise Invalid("use --status-key and --done together")
    for k in (
        "expected_key",
        "actual_key",
        "expected_sheet",
        "actual_sheet",
        "expected_revision",
        "actual_revision",
        "status_key",
        "done",
    ):
        if getattr(opts, k) is not None:
            field(getattr(opts, k))
    versions = bool(opts.expected_revision or opts.actual_revision)
    for path, column in (
        (opts.expected, opts.expected_revision),
        (opts.actual, opts.actual_revision),
    ):
        if versions and not path.is_dir() and not column:
            raise Invalid("choose a revision column for each table")
        if (
            opts.save
            and path.is_dir()
            and opts.save.resolve().is_relative_to(path.resolve())
        ):
            raise Invalid("save reports outside both input folders")
    a = load(
        opts.expected,
        opts.expected_key,
        opts.expected_revision,
        sheet=opts.expected_sheet,
        digest=versions,
    )
    b = load(
        opts.actual,
        opts.actual_key,
        opts.actual_revision,
        opts.status_key,
        opts.actual_sheet,
        versions,
    )
    report = compare(a, b, opts.done, versions)
    if opts.save:
        export(report, opts.save)
    if opts.json:
        print(json.dumps(report))
    else:
        print(
            f"{report['verdict'].upper()}   {report['matched']} of {len(a)} expected items matched once  |  {len(b)} result entries"
        )
        for r in report["issues"][:20]:
            print(
                f"{r['kind']:20} {r['id']!a}   expected {r['expected']!a}   results {r['actual']!a} {r['detail']}"
            )
        if len(report["issues"]) > 20:
            print(
                "Only the first 20 issues shown. Use --save or --json for all issues."
            )
        print(
            "Coverage only. Check content separately. Review exceptions before retrying work."
        )
    return report["exit_code"]


def main():
    opts = parse_args()
    try:
        return run(opts)
    except (ValueError, OSError, csv.Error, RecursionError, OverflowError) as err:
        error = str(err)
        if isinstance(err, FileExistsError):
            error = "report directory already exists. Choose a new directory"
        elif isinstance(err, OSError):
            error = "file or folder unavailable. Check the paths and permissions"
        if getattr(opts, "json", False):
            print(json.dumps({"exit_code": 2, "verdict": "invalid", "error": error}))
        else:
            print("Cannot verify", ascii(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
