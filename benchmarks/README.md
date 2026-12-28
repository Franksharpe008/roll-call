# Roll Call measurements

Measured December 28, 2026 on one Apple M1 Max with 64 GB of memory, macOS 27.2, Python 3.12.13 and Chrome 159.0.8154.113. Each cell is the median elapsed time of 15 runs after one warm-up for each size. Inputs are generated locally. Every batch replaces one expected ID with a second copy of another one. Both counts stay equal. Every timed run must identify the missing and duplicated IDs.

## Python from process launch to decoded report

| Rows per CSV | Before | After | Reduction in median time | Slowest after |
| ---: | ---: | ---: | ---: | ---: |
| 50 | 43.60 ms | 43.28 ms | 0.7% | 45.18 ms |
| 10,000 | 108.51 ms | 73.18 ms | 32.6% | 75.37 ms |
| 100,000 | 796.31 ms | 401.38 ms | 49.6% | 406.98 ms |

This measures launching a new process, parsing both CSVs, comparing IDs, printing JSON and decoding it in the caller. File generation and installation are excluded. At 50 rows the difference is small enough to treat as noise. The two builds ran sequentially on one machine. Real folders, workbooks, long IDs and many exceptions may take longer.

The optimized implementation validates special characters in one regex pass, uses compact entry objects, avoids building unused columns for single-key checks and walks the input order without sorting the whole key set. This changes the order of some findings. Compare by ID and category.

## Browser with two lists already loaded

| IDs per side | Median | Slowest |
| ---: | ---: | ---: |
| 50 | 0.3 ms | 0.5 ms |
| 10,000 | 8.2 ms | 10.0 ms |
| 100,000 | 86.2 ms | 159.9 ms |

The timer covers the click handler through constructing the results on the page. It excludes starting the browser, typing, opening files, screen painting and downloads. The two timing methods answer different questions. The numbers do not establish a language speed ranking.

## Reproduce

[Raw timings](measurements.json) · [Python runner](batch.py) · [Browser runner](browser.cjs) · [Original implementation as a reverse patch](baseline.patch)

Use a fresh clone. The following runs both Python implementations, reconstructing the earlier one in a separate temporary directory. It leaves the installed skill unchanged.

```sh
python3 benchmarks/batch.py --runs 15
baseline=$(mktemp -d)
mkdir -p "$baseline/skills/roll-call"
cp -R skills/roll-call/scripts "$baseline/skills/roll-call/"
patchfile="$PWD/benchmarks/baseline.patch"
(cd "$baseline" && patch -p1 < "$patchfile")
python3 benchmarks/batch.py --runs 15 --script "$baseline/skills/roll-call/scripts/roll_call.py"
```

Install Playwright as described in [Contributing](../CONTRIBUTING.md) and run the browser benchmark.

```sh
node benchmarks/browser.cjs
```

## Correctness checks

- Equal-count control. Row counting accepted two 50-row lists with one substitution. Roll Call found 48 clean pairs, one absent ID and one duplicate. A corrected input matched all 50. Reintroducing the original error restored the findings.
- Independent screening trial. A separate agent received eight paper assignments and nine decision rows. Four assignments matched once under the required revision and completion rules. The checker flagged one missing, one duplicate, one outdated, one blocked and one unassigned record. That trial led to expected and observed values being included directly in the report.
- The first full Python run had four failures out of 27 tests in the incomplete-evidence path. After fixing the reporting error and adding a regression for evidence details, 28 tests passed per supported test environment. The browser initially overflowed at 320 pixels. The retest passed at 320, 390 and 1200 pixels.
- [24 paired batches](../tests/parity.cjs) compare the actual Python report and the JSON downloaded from the browser for the same plain-text IDs. They check verdicts, counts, findings, locations and remaining work. The two implementations also have separate format tests.

These are synthetic checks with known answers. They measure behavior in those cases and do not establish an accuracy rate for arbitrary business data.
