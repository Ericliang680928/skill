#!/usr/bin/env python3
"""Second-brain vault helper (stdlib only).

  brain.py init  [--dir brain]              create missing folders/files, never overwrite
  brain.py check [--dir brain] [--stale 7]  validate notes, links, sources, index, due dates
  brain.py index [--dir brain]              regenerate the note table and link map in index.md
  brain.py tasks [--dir brain]              list open tasks/requests/commitments by due date
"""
import argparse
import datetime as dt
import re
import shutil
import sys
from pathlib import Path

FOLDERS = ["sources", "0-inbox", "1-projects", "2-areas", "3-resources", "4-archive"]
NOTE_FOLDERS = FOLDERS[1:]
TEMPLATES = ["rules.md", "profile.md", "index.md", "changelog.md"]

TYPES = {
    "observation", "claim", "question", "request", "task", "decision",
    "commitment", "preference", "goal", "person", "concept", "project",
}
ACTIONABLE = {"task", "request", "commitment"}
OPEN_STATUS = {"open", "doing", "waiting"}
CLOSED_STATUS = {"done", "dropped"}
ACTION_STATUS = OPEN_STATUS | CLOSED_STATUS
NOTE_STATUS = {"active", "archived"}
RELS = {
    "supports", "contradicts", "depends-on", "part-of", "follows-from",
    "about", "decided-by", "blocks", "related",
}
REQUIRED = ["id", "title", "type", "status", "created", "source"]
SOURCE_WORDS = {"user", "inferred", "unknown"}
NO_DUE = {"未定", "none", "tbd"}
SKIP_FILES = {"README.md"}

AUTO_BEGIN = "<!-- AUTO:BEGIN 由 brain.py index 產生，請勿手改 -->"
AUTO_END = "<!-- AUTO:END -->"
AUTO_RE = re.compile(r"<!-- AUTO:BEGIN.*?-->.*?<!-- AUTO:END -->", re.S)


class Note:
    def __init__(self, rel, fields, links):
        self.rel = rel
        self.fields = fields
        self.links = links
        self.id = fields.get("id", "")
        self.type = fields.get("type", "")
        self.status = fields.get("status", "")
        self.folder = rel.parts[0]

    def date(self, key):
        try:
            return dt.date.fromisoformat(self.fields.get(key, ""))
        except ValueError:
            return None

    @property
    def is_open_action(self):
        return self.type in ACTIONABLE and self.status in OPEN_STATUS


def unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def parse_note(path: Path):
    """Return (fields, links, error). Handles the flat front matter this skill writes."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError:
        return None, None, "not valid UTF-8"
    if not lines or lines[0].strip() != "---":
        return None, None, "missing front matter"
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return None, None, "front matter not closed"
    fields, links, cur, in_links = {}, [], None, False
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if not raw.startswith((" ", "\t", "-")):
            key, sep, val = raw.partition(":")
            if not sep:
                return None, None, f"front matter line without `:` — {raw.strip()!r}"
            key = key.strip()
            in_links = key == "links"
            cur = None
            if not in_links:
                fields[key] = unquote(val)
            continue
        if not in_links:
            continue
        item = raw.strip()
        if item.startswith("-"):
            cur = {}
            links.append(cur)
            item = item[1:].strip()
        if item and cur is not None:
            key, _, val = item.partition(":")
            cur[key.strip()] = unquote(val)
    return fields, links, None


def load_notes(root: Path):
    """Return (notes, errors). Notes that fail to parse are reported, not returned."""
    notes, errors = [], []
    for folder in NOTE_FOLDERS:
        base = root / folder
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.md")):
            if path.name in SKIP_FILES:
                continue
            rel = path.relative_to(root)
            fields, links, err = parse_note(path)
            if err:
                errors.append(f"{rel}: {err}")
            else:
                notes.append(Note(rel, fields, links))
    return notes, errors


def cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def build_index_block(notes) -> str:
    out = [AUTO_BEGIN, "", "| id | 標題 | type | 位置 | 狀態 | 期限 |", "|---|---|---|---|---|---|"]
    for n in sorted(notes, key=lambda n: (n.folder, n.id)):
        if not n.id:
            continue
        out.append("| {} | {} | {} | {} | {} | {} |".format(
            cell(n.id), cell(n.fields.get("title", "")), cell(n.type),
            cell(n.rel.parent.as_posix()), cell(n.status), cell(n.fields.get("due", "")),
        ))
    out += ["", "### 關聯", ""]
    rows = [
        "- `{}` —{}→ `{}`：{}".format(n.id, l.get("rel", "?"), l.get("to", "?"), l.get("why", ""))
        for n in sorted(notes, key=lambda n: n.id) for l in n.links
    ]
    out += rows or ["（尚無）"]
    out += ["", AUTO_END]
    return "\n".join(out)


def indexed_ids(index_text: str):
    """Ids listed in the first column of the index table (auto block if present)."""
    m = AUTO_RE.search(index_text)
    text = m.group(0) if m else index_text
    ids = set()
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        first = line.strip().strip("|").split("|")[0].strip()
        if first and first != "id" and not set(first) <= set("-: "):
            ids.add(first)
    return ids


def cmd_init(root: Path) -> int:
    tpl = Path(__file__).resolve().parent.parent / "templates"
    if root.exists() and not root.is_dir():
        print(f"ERROR {root} exists and is not a directory")
        return 1
    root.mkdir(parents=True, exist_ok=True)
    for name in FOLDERS:
        d = root / name
        if not d.exists():
            d.mkdir()
            (d / ".gitkeep").touch()
            print(f"created {d}/")
    for name in TEMPLATES:
        dst = root / name
        if dst.exists():
            print(f"kept    {dst} (already exists)")
        else:
            shutil.copyfile(tpl / name, dst)
            print(f"created {dst}")
    return 0


def cmd_index(root: Path) -> int:
    if not root.is_dir():
        print(f"ERROR {root} does not exist; run `brain.py init --dir {root}` first")
        return 1
    notes, errors = load_notes(root)
    for line in errors:
        print("WARN  skipped", line)
    path = root / "index.md"
    old = path.read_text(encoding="utf-8-sig") if path.exists() else "# 索引\n"
    block = build_index_block(notes)
    if AUTO_RE.search(old):
        new = AUTO_RE.sub(lambda _m: block, old, count=1)
    else:
        head, _, rest = old.partition("\n")
        new = f"{head}\n\n{block}\n{rest}"
        print("NOTE  index.md had no auto block; added one. Remove any older hand-made table.")
    if not new.endswith("\n"):
        new += "\n"
    if new == old:
        print(f"unchanged {path} ({len(notes)} notes)")
    else:
        path.write_text(new, encoding="utf-8")
        print(f"updated {path} ({len(notes)} notes)")
    return 0


def cmd_tasks(root: Path, today: dt.date) -> int:
    if not root.is_dir():
        print(f"ERROR {root} does not exist; run `brain.py init --dir {root}` first")
        return 1
    notes, _ = load_notes(root)
    items = [n for n in notes if n.is_open_action]
    items.sort(key=lambda n: (n.date("due") or dt.date.max, n.id))
    for n in items:
        due = n.date("due")
        label = n.fields.get("due") or "未定"
        if due and due < today:
            label += f" 逾期{(today - due).days}天"
        print(f"{label}\t{n.status}\t{n.type}\t{n.id}\t{n.fields.get('title', '')}\t{n.rel.as_posix()}")
    print(f"{len(items)} open items")
    return 0


def cmd_check(root: Path, stale_days: int, today: dt.date) -> int:
    if not root.is_dir():
        print(f"ERROR {root} does not exist; run `brain.py init --dir {root}` first")
        return 1
    errors, warnings = [], []
    for name in FOLDERS + TEMPLATES:
        if not (root / name).exists():
            errors.append(f"{name}: missing (run init)")
    notes, parse_errors = load_notes(root)
    errors += parse_errors

    by_id, used_sources = {}, set()
    root_resolved = root.resolve()
    for n in notes:
        rel, f = n.rel, n.fields
        for key in REQUIRED:
            if not f.get(key):
                errors.append(f"{rel}: missing `{key}`")
        if n.id:
            if n.id in by_id:
                errors.append(f"{rel}: duplicate id `{n.id}` (also {by_id[n.id].rel})")
            else:
                by_id[n.id] = n
            if n.id != rel.stem:
                warnings.append(f"{rel}: id `{n.id}` differs from file name")
        if n.type and n.type not in TYPES:
            errors.append(f"{rel}: unknown type `{n.type}`")
        elif n.type and n.status:
            allowed = ACTION_STATUS if n.type in ACTIONABLE else NOTE_STATUS | ACTION_STATUS
            if n.status not in allowed:
                errors.append(f"{rel}: status `{n.status}` not valid for type `{n.type}`")
        created = n.date("created")
        if f.get("created") and not created:
            errors.append(f"{rel}: `created` is not YYYY-MM-DD")
        elif created and created > today:
            warnings.append(f"{rel}: `created` is in the future")

        due_raw = f.get("due", "")
        if due_raw and due_raw.lower() not in NO_DUE and not n.date("due"):
            errors.append(f"{rel}: `due` must be YYYY-MM-DD or 未定")
        if n.type in ACTIONABLE and not due_raw:
            warnings.append(f"{rel}: {n.type} has no `due` (use a date or 未定)")
        if n.is_open_action and n.date("due") and n.date("due") < today:
            warnings.append(f"{rel}: overdue by {(today - n.date('due')).days} days")

        src = f.get("source", "")
        if src and src not in SOURCE_WORDS and not re.match(r"https?://", src):
            target = (root / src).resolve()
            if root_resolved not in target.parents:
                errors.append(f"{rel}: source `{src}` points outside the vault")
            elif not target.is_file():
                errors.append(f"{rel}: source `{src}` not found in vault")
            else:
                used_sources.add(target)
        if f.get("sensitive", "false").lower() not in ("true", "false"):
            errors.append(f"{rel}: `sensitive` must be true or false")

        if n.folder == "0-inbox" and created and (today - created).days > stale_days:
            warnings.append(f"{rel}: in inbox for {(today - created).days} days")
        if n.folder == "4-archive" and n.status in OPEN_STATUS | {"active"}:
            warnings.append(f"{rel}: in archive but status is `{n.status}`")

    for n in notes:
        for link in n.links:
            target = link.get("to")
            if not target:
                errors.append(f"{n.rel}: link without `to`")
            elif target not in by_id:
                errors.append(f"{n.rel}: link to unknown note `{target}`")
            elif target == n.id:
                warnings.append(f"{n.rel}: links to itself")
            if link.get("rel") not in RELS:
                errors.append(f"{n.rel}: link rel `{link.get('rel')}` not recognised")
            if not link.get("why"):
                warnings.append(f"{n.rel}: link to `{target}` has no `why`")

    index_path = root / "index.md"
    listed = indexed_ids(index_path.read_text(encoding="utf-8-sig")) if index_path.exists() else set()
    missing = sorted(set(by_id) - listed)
    stale = sorted(listed - set(by_id))
    if missing or stale:
        warnings.append(
            f"index.md out of date ({len(missing)} not listed, {len(stale)} stale rows); run `brain.py index`"
        )

    src_dir = root / "sources"
    if src_dir.is_dir():
        for path in sorted(src_dir.rglob("*")):
            if path.is_file() and path.name != ".gitkeep" and path.resolve() not in used_sources:
                warnings.append(f"{path.relative_to(root)}: source not referenced by any note")

    for line in errors:
        print("ERROR", line)
    for line in warnings:
        print("WARN ", line)
    print(f"{len(notes)} notes, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("init", "check", "index", "tasks"):
        p = sub.add_parser(name)
        p.add_argument("--dir", default="brain")
        if name == "check":
            p.add_argument("--stale", type=int, default=7, help="inbox age in days that triggers a warning")
        if name in ("check", "tasks"):
            p.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today(), help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    root = Path(args.dir)
    if args.cmd == "init":
        return cmd_init(root)
    if args.cmd == "index":
        return cmd_index(root)
    if args.cmd == "tasks":
        return cmd_tasks(root, args.today)
    return cmd_check(root, args.stale, args.today)


if __name__ == "__main__":
    sys.exit(main())
