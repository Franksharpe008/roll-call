# Roll Call

[![Did anything slip through? Fifty tickets expected and fifty results returned. One ID is missing and one is duplicated. Check your own batch.](docs/cover.svg)](https://franksharpe008.github.io/roll-call/)

**[Check your own batch →](https://franksharpe008.github.io/roll-call/)** &nbsp; · &nbsp; [Install the skill](#install-the-skill) &nbsp; · &nbsp; [Download](https://github.com/Franksharpe008/roll-call/releases/latest) &nbsp; · &nbsp; [Timing and tests](benchmarks/README.md)

Compare the original list with the work that came back. Roll Call finds **missing, duplicate, unexpected, outdated and unfinished items**. It shows the IDs and rows to review, even when both lists have the same length.

[![Tests](https://github.com/Franksharpe008/roll-call/actions/workflows/test.yml/badge.svg)](https://github.com/Franksharpe008/roll-call/actions/workflows/test.yml)
[![Agent Skill](https://img.shields.io/badge/Agent_Skill-Codex_%C2%B7_Claude_Code-194cce)](skills/roll-call/SKILL.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-102346)](skills/roll-call/scripts/roll_call.py)
[![MIT license](https://img.shields.io/badge/License-MIT-006747)](LICENSE)

## Check your files in a browser

1. **[Open Roll Call](https://franksharpe008.github.io/roll-call/)**. Paste an original list, open a CSV, TSV or TXT file, or choose a folder.
2. Add the results on the other side. For a table, pick the ID column. You can also require a particular status or compare revision columns.
3. Choose **Check coverage**. Download the exceptions as CSV or the full report as JSON. Correct the source, select the revised list and check again.

The checker runs on your device. No account, AI subscription or upload is required. [Download the single HTML file for offline use](https://github.com/Franksharpe008/roll-call/releases/latest/download/Roll-Call.html). For Excel, paste one column without the header or use the Python skill for direct XLSX support.

## Where it helps

| Batch | Compare | Catch |
| --- | --- | --- |
| Support tickets | Original queue and closed cases | A ticket closed twice while another disappeared |
| Research papers | Assigned papers and screening decisions | A review completed against an older revision |
| File processing | Source folder and processing log | A skipped subfolder after an interruption |
| Applications | Intake roster and exported records | An unexpected ID or a repeated application |
| Agent work | Task list and returned status records | Items marked blocked that were counted as finished |

Each expected ID must have **exactly one** matching result. If a task legitimately produces several results, choose an identifier for each unit of work. A row confirms presence. Verifying the content or quality of the work is a separate step.

## Equal totals can hide two problems

The test suite starts with 50 support tickets and 50 returned rows.

| ID | Expected | Results | Action |
| --- | --- | --- | --- |
| CASE-017 | Row 18 | Missing | Find the omitted ticket |
| CASE-032 | Row 33 | Rows 18 and 33 | Review both entries before correcting either |

**48 of 50 matched once.** Fix the wrong row and all 50 match. Reintroduce it and Roll Call catches it again.

[If Roll Call helped you catch something, star the project on GitHub.](https://github.com/Franksharpe008/roll-call)

## Install the skill

With [the skills CLI](https://github.com/vercel-labs/skills) and Python 3.10 or newer, run the following from your project and choose your agent.

```sh
npx skills add Franksharpe008/roll-call --skill roll-call
```

Start a fresh agent session. Provide an independent roster and the actual results. Specify which status counts as done. For example, ask for a comparison of the assigned papers against the completed screening decisions using paper ID and revision. Ask for the unmatched rows and a private report.

[Skill instructions](skills/roll-call/SKILL.md) · [All file formats and revision options](skills/roll-call/references/usage.md)

## Run without an agent

Python handles folders, TXT, CSV, TSV, JSON and JSONL with its standard library. These commands use your own paths and exact headers.

```sh
git clone https://github.com/Franksharpe008/roll-call.git
cd roll-call/skills/roll-call
python3 scripts/roll_call.py check /path/to/expected.txt /path/to/returned.txt
```

Compare a folder with a processing log that records each relative path and state.

```sh
python3 scripts/roll_call.py check /path/to/papers /path/to/log.csv \
  --actual-key filename --status-key state --done reviewed \
  --save /path/to/new-report --json
```

For Excel workbooks, install the optional readers in a virtual environment.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/roll_call.py check /path/to/queue.csv /path/to/results.xlsx \
  --expected-key ticket --actual-key Case --actual-sheet Closed
```

| Exit | Meaning |
| ---: | --- |
| 0 | Every expected ID matched once under the selected rules |
| 1 | Confirmed discrepancy |
| 2 | Incomplete evidence or invalid input. Check any known findings as well. |

The optional report folder contains **report.json**, **exceptions.csv** and **remaining.json**. Use a new folder outside the inputs. The remaining list is for review. Resolve duplicates and uncertain matches separately before repeating work.

## Speed and consistency

On one M1 Max Mac, a fresh Python process checked two 100,000-row CSVs and returned a decoded report in a median **401 ms**, down from **796 ms** before tuning. That is **49.6% less time** on this workload. The browser took a median **86 ms** to check two already-loaded lists of that size. File loading and painting are excluded from the browser time.

[See the raw measurements and reproduce the tests](benchmarks/README.md). The suite includes [28 Python tests](tests/test_roll_call.py), a [browser workflow](tests/browser.cjs) and [24 shared cases](tests/parity.cjs) checked across both languages.

## Privacy and limits

- Each list supports up to 100,000 items. Local table files are limited to 32 MiB. Use exact, stable IDs. Case and leading zeros matter. Repeated expected IDs or uncertain fields need review.
- The browser compares the relative paths your browser provides. It reads file names in folder mode. The skill also supports file fingerprints, saved inventories, JSON records and Excel worksheets. Neither checker can prove that someone read every file.
- The checker leaves input files unchanged. The offline page makes no network calls. Your own AI agent may share context with its provider. Keep private data and exported reports out of issues and commits.

[Report a problem using fictional data](https://github.com/Franksharpe008/roll-call/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [MIT license](LICENSE)

Built by [Frank Sharpe](https://github.com/Franksharpe008) with AI assistance. [Explore my work](https://frank-sharpe-portfolio.vercel.app/) · [Discuss a custom workflow](https://www.linkedin.com/in/therelentlessconnoisseur/)

For checking whether an approved change reached specific fields across documents, see [Scratch That](https://github.com/Franksharpe008/scratch-that).
