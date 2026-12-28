"""Black-box tests through the exact command shipped in the skill."""

import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/roll-call/scripts/roll_call.py"


class Checks(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.left = self.write("a.txt", "a\nb\n")
        self.right = self.write("b.txt", "b\na\n")

    def write(self, name, data):
        path = self.root / name
        path.write_text(data, encoding="utf-8")
        return path

    def cli(self, code, *args):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), *map(str, args)],
            capture_output=True,
            cwd=self.root,
            text=True,
        )
        self.assertEqual(p.returncode, code, (p.stderr, p.stdout))
        self.assertNotIn("Traceback", p.stderr)
        return p.stdout

    def check(self, code, a=None, b=None, *opts):
        r = json.loads(
            self.cli(code, "check", a or self.left, b or self.right, "--json", *opts)
        )
        self.assertEqual(r["exit_code"], code)
        return r

    def test_clean(self):
        self.assertEqual(self.check(0)["matched"], 2)

    def test_human(self):
        self.assertIn("2 of 2", self.cli(0, "check", self.left, self.right))

    def test_same_count_and_recheck(self):
        original = [f"CASE-{i:03}" for i in range(1, 51)]
        a = self.write("queue.csv", "ticket\n" + "\n".join(original))
        b = self.write(
            "result.csv",
            "case\n" + "\n".join([*original[:16], original[31], *original[17:]]),
        )
        before = (a.read_bytes(), b.read_bytes())
        opts = ["--actual-key", "case", "--expected-key", "ticket"]
        r = self.check(1, a, b, *opts)
        self.assertEqual(r["matched"], 48)
        self.assertEqual(
            [(i["kind"], i["id"]) for i in r["issues"]],
            [("missing", "CASE-017"), ("duplicate", "CASE-032")],
        )
        self.assertEqual(r["issues"][1]["actual"], ["row 18", "row 33"])
        self.assertEqual(before, (a.read_bytes(), b.read_bytes()))
        self.write("result.csv", "case\n" + "\n".join(original))
        self.assertEqual(self.check(0, a, b, *opts)["matched"], 50)
        b.write_bytes(before[1])
        self.assertEqual(r, self.check(1, a, b, *opts))

    def test_ambiguous(self):
        r = self.check(2, self.write("d.txt", "a\na\nb"))
        self.assertEqual(r["counts"], {"ambiguous_expected": 1})
        self.assertFalse(r["remaining"])

    def test_extra_repeated(self):
        r = self.check(1, None, self.write("d.txt", "b\na\nx\nx"))
        self.assertEqual(r["counts"], {"extra": 1, "duplicate": 1})

    def test_empty_results(self):
        self.assertEqual(
            len(self.check(1, None, self.write("empty.txt", ""))["remaining"]), 2
        )

    def test_empty_expected(self):
        self.assertEqual(
            self.check(2, self.write("empty.txt", ""))["verdict"], "invalid"
        )

    def test_missing(self):
        self.assertEqual(self.check(2, self.root / "missing.txt")["verdict"], "invalid")

    def test_same_input(self):
        self.check(2, self.left, self.left)

    def test_wrong_header(self):
        a = self.write("a.csv", "abc\na\nb")
        self.check(2, a)
        self.check(0, a, None, "--expected-key", "abc")

    def test_duplicates_headers_width_quoting(self):
        for content in ("id,id\na,b", "id\na,b", 'id\n"unfinished', "id,\na,b"):
            self.check(2, self.write("a.csv", content))

    def test_bom_commas_newlines(self):
        a = self.write("a.csv", '\ufeffid,memo\r\n"a,b","one\ntwo"\r\nb,ok')
        b = self.write("b.tsv", "id\nb\na,b")
        self.check(0, a, b)

    def test_keep_leading_zero_and_case(self):
        a = self.write("a.csv", "id\n001\nA")
        b = self.write("b.csv", "id\n1\na")
        self.assertEqual(self.check(1, a, b)["counts"], {"missing": 2, "extra": 2})

    def test_missing_fields(self):
        b = self.write("b.csv", "id,n\na,1\n,2\n b ,3")
        r = self.check(2, None, b)
        self.assertEqual(r["counts"], {"unverified_actual": 2, "missing": 1})

    def test_json_invalid(self):
        for content in ('[{"id":"a","id":"b"}]', "{}", "[NaN]", "bad"):
            self.check(2, self.write("a.json", content))

    def test_json_numeric_and_text(self):
        self.check(
            0,
            self.write("a.json", '[{"id":123},{"id":"002"}]'),
            self.write("b.txt", "123\n002"),
        )
        self.check(2, self.write("a.json", '[{"id":true},{"id":9007199254740993}]'))

    def test_interruption(self):
        a = self.write("a.tsv", "k\tv\na\t1\nb\t2\nc\t3\nd\t4")
        b = self.write(
            "b.jsonl",
            '{"id":"a","state":"ok","rev":"1"}\n{"id":"b","state":"ok","rev":"1"}\n{"id":"c","state":"skip","rev":"3"}',
        )
        r = self.check(
            1,
            a,
            b,
            "--expected-key",
            "k",
            "--expected-revision",
            "v",
            "--actual-revision",
            "rev",
            "--status-key",
            "state",
            "--done",
            "ok",
        )
        self.assertEqual(r["counts"], {"changed": 1, "missing": 1, "unfinished": 1})
        self.assertEqual([x["id"] for x in r["remaining"]], ["b", "c", "d"])

    def test_report_evidence(self):
        a = self.write("papers.tsv", "id\trev\nK-091\t3\nK-118\t4")
        b = self.write("log.csv", "id,rev,review\nK-091,2,done\nK-118,4,blocked")
        r = self.check(
            1,
            a,
            b,
            "--expected-revision",
            "rev",
            "--actual-revision",
            "rev",
            "--status-key",
            "review",
            "--done",
            "done",
            "--save",
            self.root / "review",
        )
        self.assertIn("expected revision '3', found '2'", r["issues"][0]["detail"])
        self.assertIn("blocked", (self.root / "review/exceptions.csv").read_text())

    def test_bad_options(self):
        for opts in (
            ["--status-key", "abc"],
            ["--done", "d"],
            ["--actual-revision", "r"],
            ["--expected-key", "id"],
            ["--expected-sheet", "s"],
        ):
            self.check(2, None, None, *opts)

    def test_nested_folder_snapshot(self):
        d = self.root / "docs"
        (d / "folder").mkdir(parents=True)
        self.write("docs/folder/a.md", "version one")
        self.write("docs/a.md", "unrelated")
        snap = self.write("seen.json", self.cli(0, "snapshot", d))
        self.check(0, d, snap, "--actual-revision", "sha256")
        self.write("docs/folder/a.md", "version two")
        r = self.check(1, d, snap, "--actual-revision", "sha256")
        self.assertEqual(
            [(i["kind"], i["id"]) for i in r["issues"]], [("changed", "folder/a.md")]
        )
        self.write("docs/.hidden", "new")
        self.assertEqual(self.check(1, d, snap)["counts"], {"missing": 1})

    @unittest.skipIf(os.name == "nt", "requires symlinks")
    def test_symlink(self):
        d = self.root / "dir"
        d.mkdir()
        (d / "link").symlink_to(self.left)
        (d / "other").symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.check(2, d)["counts"]["unverified_expected"], 2)
        self.assertFalse(self.cli(2, "snapshot", d))

    def test_corrupt_encoding(self):
        self.left.write_bytes(b"\xff\xfe")
        self.check(2)

    def test_protect_inputs(self):
        d = self.root / "docs"
        d.mkdir()
        self.write("docs/file.txt", "hello")
        self.check(2, d, None, "--save", d / "out")
        self.assertFalse((d / "out").exists())

    def test_safe_export(self):
        folder = self.root / "report"
        a = self.write("id.txt", "=abc\n+foo\n@x\n-z")
        r = self.check(1, a, None, "--save", folder)
        self.assertEqual(json.loads((folder / "report.json").read_text()), r)
        self.assertEqual(
            json.loads((folder / "remaining.json").read_text()), r["remaining"]
        )
        with (folder / "exceptions.csv").open(encoding="utf-8-sig") as f:
            ids = [e["id"] for e in csv.DictReader(f)]
        self.assertIn("'=abc", ids)
        self.assertIn("'+foo", ids)
        self.check(2, None, None, "--save", folder)
        self.assertEqual(json.loads((folder / "report.json").read_text()), r)

    def test_workbook(self):
        import openpyxl

        w = openpyxl.Workbook()
        sheet = w.active
        sheet.append(["id", "extra"])
        sheet.append(["a"])
        sheet.append(["b", "=1+1"])
        w.create_sheet("Second")
        f = self.root / "log.xlsx"
        w.save(f)
        self.check(2, None, f)
        self.check(0, None, f, "--actual-sheet", sheet.title)
        for val in ('="a"', 1):
            sheet["A2"] = val
            sheet["A2"].number_format = "000"
            w.save(f)
            self.assertEqual(
                self.check(2, None, f, "--actual-sheet", sheet.title)["counts"][
                    "unverified_actual"
                ],
                1,
            )

    def test_corrupt_workbook(self):
        self.check(2, self.write("a.xlsx", "not a workbook"))

    def test_status(self):
        b = self.write("s.csv", "id,status\na,done\nb,Done")
        self.assertEqual(
            self.check(1, None, b, "--status-key", "status", "--done", "done")[
                "matched"
            ],
            1,
        )

    def test_limit(self):
        self.check(2, self.write("huge.txt", "a\n" * 100001))


if __name__ == "__main__":
    unittest.main()
