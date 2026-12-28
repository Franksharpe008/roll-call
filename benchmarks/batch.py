"""Wall time of complete CLI runs. Use independent generated inputs in a temporary directory."""

import argparse, json, time, tempfile, subprocess, sys, statistics, math
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--runs", type=int, default=11)
parser.add_argument(
    "--script",
    type=Path,
    default=Path(__file__).resolve().parents[1]
    / "skills/roll-call/scripts/roll_call.py",
)
opts = parser.parse_args()
with tempfile.TemporaryDirectory() as root:
    a, b = Path(root) / "tickets.csv", Path(root) / "completed.csv"
    for size in [50, 10000, 100000]:
        ids = [f"CASE-{i:08d}" for i in range(size)]
        a.write_text("id\n" + "\n".join(ids) + "\n", encoding="utf-8")
        ids[16] = ids[31]
        b.write_text("id\n" + "\n".join(ids) + "\n", encoding="utf-8")
        elapsed = []
        for run in range(opts.runs + 1):
            first = time.perf_counter_ns()
            p = subprocess.run(
                [sys.executable, str(opts.script), "check", str(a), str(b), "--json"],
                capture_output=True,
            )
            result = json.loads(p.stdout)
            ms = (time.perf_counter_ns() - first) / 1e6
            assert p.returncode == 1 and result["matched"] == size - 2
            assert {(r["id"], r["kind"]) for r in result["issues"]} == {
                ("CASE-00000016", "missing"),
                ("CASE-00000031", "duplicate"),
            }
            if run:
                elapsed.append(ms)
        print(
            json.dumps(
                dict(
                    items=size,
                    runs=opts.runs,
                    median_ms=round(statistics.median(elapsed), 3),
                    p95_ms=round(
                        sorted(elapsed)[math.ceil(0.95 * len(elapsed)) - 1], 3
                    ),
                    times_ms=[round(i, 3) for i in elapsed],
                )
            ),
            flush=True,
        )
