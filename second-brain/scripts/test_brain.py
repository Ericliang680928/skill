#!/usr/bin/env python3
"""Tests for brain.py. Run: python3 test_brain.py"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brain  # noqa: E402

TODAY = "2026-12-01"


def note(nid, type_="observation", status="active", created="2026-11-20", source="user", extra=""):
    return (
        f"---\nid: {nid}\ntitle: 標題 {nid}\ntype: {type_}\nstatus: {status}\n"
        f"created: {created}\nsource: {source}\n{extra}---\n內文\n"
    )


class BrainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "brain"
        self.run_cmd("init")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cmd(self, cmd, *extra):
        argv = [cmd, "--dir", str(self.root), *extra]
        if cmd in ("check", "tasks"):
            argv += ["--today", TODAY]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = brain.main(argv)
        return code, buf.getvalue()

    def write(self, rel, text, encoding="utf-8"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding=encoding)
        return path

    def test_empty_vault_is_clean(self):
        code, out = self.run_cmd("check")
        self.assertEqual(code, 0)
        self.assertIn("0 notes, 0 errors, 0 warnings", out)

    def test_init_keeps_existing_files(self):
        self.write("rules.md", "mine")
        self.run_cmd("init")
        self.assertEqual((self.root / "rules.md").read_text(encoding="utf-8"), "mine")

    def test_valid_notes_and_index(self):
        self.write("sources/2026-11-20-a.md", "原文")
        self.write("1-projects/p/2026-11-20-a.md", note(
            "2026-11-20-a", source="sources/2026-11-20-a.md",
            extra="links:\n  - to: 2026-11-21-b\n    rel: supports\n    why: 測試\n"))
        self.write("2-areas/2026-11-21-b.md", note("2026-11-21-b", "task", "open", extra="due: 2026-12-05\n"))
        code, out = self.run_cmd("check")
        self.assertEqual(code, 0)
        self.assertIn("index.md out of date (2 not listed", out)
        code, out = self.run_cmd("index")
        self.assertIn("updated", out)
        text = (self.root / "index.md").read_text(encoding="utf-8")
        self.assertIn("| 2026-11-20-a |", text)
        self.assertIn("`2026-11-20-a` —supports→ `2026-11-21-b`：測試", text)
        self.assertIn("## 補充說明", text)
        code, out = self.run_cmd("check")
        self.assertIn("2 notes, 0 errors, 0 warnings", out)
        self.assertIn("unchanged", self.run_cmd("index")[1])

    def test_index_detects_stale_and_similar_ids(self):
        self.write("0-inbox/2026-11-30-good-2.md", note("2026-11-30-good-2"))
        self.run_cmd("index")
        (self.root / "0-inbox/2026-11-30-good-2.md").unlink()
        self.write("0-inbox/2026-11-30-good.md", note("2026-11-30-good"))
        _, out = self.run_cmd("check")
        self.assertIn("1 not listed, 1 stale rows", out)

    def test_index_without_markers_and_pipe_in_title(self):
        self.write("index.md", "# 索引\n\n手寫內容\n")
        self.write("3-resources/2026-11-30-x.md", note("2026-11-30-x").replace("標題 2026-11-30-x", "a | b"))
        self.run_cmd("index")
        text = (self.root / "index.md").read_text(encoding="utf-8")
        self.assertIn("手寫內容", text)
        self.assertIn("a \\| b", text)
        self.assertIn("0 errors, 0 warnings", self.run_cmd("check")[1])

    def test_errors(self):
        self.write("0-inbox/bad-type.md", note("bad-type", type_="thought"))
        self.write("0-inbox/bad-status.md", note("bad-status", "task", "active", extra="due: 未定\n"))
        self.write("0-inbox/bad-date.md", note("bad-date", created="20/11"))
        self.write("0-inbox/bad-src.md", note("bad-src", source="sources/nope.md"))
        self.write("0-inbox/escape.md", note("escape", source="../outside.md"))
        self.write("0-inbox/bad-due.md", note("bad-due", "task", "open", extra="due: soon\n"))
        self.write("0-inbox/bad-link.md", note("bad-link", extra="links:\n  - to: ghost\n    rel: likes\n"))
        self.write("0-inbox/dup.md", note("bad-type"))
        self.write("2-areas/plain.md", "no front matter")
        self.write("2-areas/latin.md", "---\nid: é\n---\n", encoding="latin-1")
        (self.root.parent / "outside.md").write_text("x")
        code, out = self.run_cmd("check")
        self.assertEqual(code, 1)
        for expected in (
            "unknown type `thought`", "status `active` not valid for type `task`",
            "`created` is not YYYY-MM-DD", "source `sources/nope.md` not found",
            "points outside the vault", "`due` must be YYYY-MM-DD or 未定",
            "link to unknown note `ghost`", "link rel `likes` not recognised",
            "duplicate id `bad-type`", "plain.md: missing front matter", "latin.md: not valid UTF-8",
        ):
            self.assertIn(expected, out)

    def test_warnings(self):
        self.write("0-inbox/old.md", note("old", created="2026-11-01"))
        self.write("0-inbox/late.md", note("late", "task", "open", created="2026-11-30", extra="due: 2026-11-28\n"))
        self.write("0-inbox/nodue.md", note("nodue", "request", "waiting", created="2026-11-30"))
        self.write("4-archive/live.md", note("live"))
        self.write("3-resources/future.md", note("future", created="2027-01-01"))
        self.write("sources/orphan.md", "x")
        code, out = self.run_cmd("check")
        self.assertEqual(code, 0)
        for expected in (
            "old.md: in inbox for 30 days", "late.md: overdue by 3 days", "nodue.md: request has no `due`",
            "live.md: in archive but status is `active`", "future.md: `created` is in the future",
            "sources/orphan.md: source not referenced",
        ):
            self.assertIn(expected, out)

    def test_bom_crlf_readme_and_quotes(self):
        self.write("1-projects/p/README.md", "專案說明，不是筆記")
        text = note("bom", extra='sensitive: True\n').replace("標題 bom", '"引號: 標題"').replace("\n", "\r\n")
        self.write("1-projects/p/bom.md", "﻿" + text)
        self.run_cmd("index")
        code, out = self.run_cmd("check")
        self.assertIn("1 notes, 0 errors, 0 warnings", out)
        self.assertIn("| bom | 引號: 標題 |", (self.root / "index.md").read_text(encoding="utf-8"))

    def test_tasks_sorted_by_due(self):
        self.write("0-inbox/a.md", note("a", "task", "open", extra="due: 未定\n"))
        self.write("0-inbox/b.md", note("b", "commitment", "doing", extra="due: 2026-12-10\n"))
        self.write("0-inbox/c.md", note("c", "task", "open", extra="due: 2026-11-25\n"))
        self.write("0-inbox/d.md", note("d", "task", "done", extra="due: 2026-11-25\n"))
        _, out = self.run_cmd("tasks")
        lines = out.splitlines()
        self.assertEqual([l.split("\t")[3] for l in lines[:3]], ["c", "b", "a"])
        self.assertIn("逾期6天", lines[0])
        self.assertEqual(lines[-1], "3 open items")

    def test_missing_vault(self):
        self.root = self.root.parent / "nope"
        for cmd in ("check", "index", "tasks"):
            self.assertEqual(self.run_cmd(cmd)[0], 1)


if __name__ == "__main__":
    unittest.main()
