# Local input and recovery guide

Supply expected items first and actual results second. A check reads the selected sources and prints a report. Add `--json` for one structured report or `--save /private/new-folder` to export all findings. Use a new directory outside the input folders. For large batches use saved reports and inspect the relevant exceptions locally.

## Sources

| Input | Identifier |
| --- | --- |
| Folder | File path relative to the root, with forward slashes, subfolders and extension. Includes hidden files. Empty folders contribute no entries. Links and unreadable entries require review. |
| UTF-8 TXT | One ID per line without a header. Empty lines are ignored. |
| UTF-8 CSV or TSV | Unique headers in row one. Select the column by its exact name. Quoted fields supported. |
| UTF-8 JSON or JSONL | Array of objects or one object per line. Flat field names. |
| XLSX | Plain text or simple integer IDs. Row one holds the headers. Specify a sheet when multiple worksheets exist. Formulas, display-formatted numbers and dates in key fields require review. |

Table keys default to `id`. Use `--expected-key` and `--actual-key` independently. Use text for identifiers, especially leading zeros. Case, punctuation and spelling must match exactly. Surrounding whitespace, control characters, blanks and IDs longer than 1,024 characters require review. A row location counts records including the header. The checker rejects empty expectations, invalid tables, over 100,000 entries per side or a table larger than 32 MiB. A folder check reads the first byte to test accessibility. It does not parse arbitrary files.

For Excel, install the optional dependencies in a virtual environment from the skill folder.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/roll_call.py check papers/ screening.xlsx --actual-sheet Decisions --actual-key Filename --status-key Stage --done Reviewed
```

## Interrupted runs

If the source files may change, capture a snapshot **before** processing. Write to a new private path outside the input folder. Snapshot mode reads file contents to compute SHA-256. Each result must carry the relative ID and the corresponding revision from when the work was done. Never assign today's revision to old results without evidence.

```sh
python3 scripts/roll_call.py snapshot papers/ > /private/new-inventory.json
python3 scripts/roll_call.py check papers/ results.jsonl --actual-revision sha256 --status-key state --done done --save /private/new-review
```

The second command reads the current files again. To compare two tables, use both `--expected-revision` and `--actual-revision`. For a roster frozen at the start, use the saved inventory as the expected table with `--expected-revision sha256`. Compare the current folder with that inventory separately to identify additions, removals and changes.

## Reading a report

- `report.json` gives exact IDs, both sets of locations, exceptions, selected status and whether revisions were compared. `matched` counts clean one-to-one pairs.
- `exceptions.csv` lists problems for human review. Formula-like leading characters receive a protective apostrophe. Use JSON when exact strings matter.
- `remaining.json` lists unique expected IDs with missing, changed or unfinished results. A revision mismatch takes precedence over an unfinished status. Resolve duplicate, ambiguous, extra or unreadable records separately. An empty queue alone never proves coverage. An unreadable result could account for a missing item.

Use consistent, saved inputs. A changing directory is not an atomic snapshot. Do not reuse past matches for different work, even if IDs are unchanged.
