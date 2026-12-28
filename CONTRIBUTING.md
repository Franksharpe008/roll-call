# Contributing

Please use small, fictional inputs. Keep private paths, identifiers and logs out of reports. Include the expected result and what you saw.

Python 3.10 or newer runs the skill. From the repository root, install the optional workbook readers in a virtual environment and run the tests.

```sh
python3 -m pip install -r skills/roll-call/requirements.txt
python3 -m unittest discover -s tests -v
```

The browser checker is a single HTML file with no runtime dependencies. To test it, install Node.js and run these commands from the repository root.

```sh
npm install --no-save --ignore-scripts playwright@1.62.1
npx playwright install chromium
node tests/browser.cjs
node tests/parity.cjs
```

For a new rule, add a failing case and a corrected version. Preserve read-only inputs, exact identifiers and separate incomplete verdicts. Shared behavior needs checks on both paths. Include machine details and raw measurements with performance claims. See [benchmarks](benchmarks/README.md).

Before releasing, verify a fresh input, a failure, the corrected batch, a new installation and a report download through the published entry point. Check small screens and confirm the checker makes no data requests.
