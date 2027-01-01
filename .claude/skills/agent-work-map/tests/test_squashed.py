#!/usr/bin/env python3
"""Invented projects whose history was squashed, with a local folder playing the remote. Compares counts with what was put in.

  test_squashed.py WORKDIR        WORKDIR must be new or empty
"""
import json, os, subprocess, sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "collect.py"
W = Path(sys.argv[1]).resolve()
if W.exists() and any(W.iterdir()):
    sys.exit(f"{W} is not empty")
(W / "home").mkdir(parents=True)
(W / "home/.gitconfig").write_text("[user]\n\tname = Sam Sample\n\temail = sam@example.com\n[init]\n\tdefaultBranch = main\n[safe]\n\tdirectory = *\n")
env = dict(os.environ, HOME=str(W / "home"), USERPROFILE=str(W / "home"), GIT_CONFIG_NOSYSTEM="1", CLAUDE_CONFIG_DIR=str(W / "home/.claude"), CODEX_HOME=str(W / "home/.codex"))
SIGN = "\n\nCo-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"
tick = 0


def g(d, *a, **k):
    return subprocess.run(["git", *map(str, a)], cwd=d, env=dict(env, **k), check=True, capture_output=True, text=True).stdout.strip()


def commit(d, msg, files, lines=3, sign=True):
    global tick
    tick += 1
    import datetime as dt
    t = (dt.datetime.now().astimezone() - dt.timedelta(minutes=5000 - tick)).isoformat(timespec="seconds")
    for f in files:
        p = d / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("".join(f"{msg} {tick} {i}\n" for i in range(lines)))
    g(d, "add", "-A")
    g(d, "commit", "-q", "--allow-empty", "-m", msg + (SIGN if sign else ""), GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t)


def project(name):
    d = W / "work" / name
    d.mkdir(parents=True)
    g(d, "init", "-q")
    return d


def publish(d, pulls):
    """Push main and the pull request refs to a fake remote, then clone it the way a user would."""
    r = W / "remote" / f"{d.name}.git"
    g(W, "init", "-q", "--bare", r)
    g(d, "push", "-q", r, "main", *[f"{b}:refs/pull/{n}/head" for n, b in pulls.items()])
    g(W, "clone", "-q", r, W / "code" / d.name)


FILES = [f"src/{i}.txt" for i in range(20)]
# 1. thirty commits, then one squash for release; the originals live on in pull request 4
d = project("lost-and-found")
for i in range(30):
    commit(d, f"feat: part {i}", [FILES[i % 20]], 300)
g(d, "branch", "old")
g(d, "checkout", "-q", "--orphan", "clean")
commit(d, "Initial public release", [], sign=False)
g(d, "branch", "-M", "clean", "main")
for i in range(3):
    commit(d, f"fix: after release {i}", ["src/0.txt"])
publish(d, {4: "old"})
# 2. the same behind a small first commit, and the squash itself is signed
d = project("license-first")
for i in range(12):
    commit(d, f"feat: piece {i}", [FILES[i]], 500)
commit(d, "docs: license", ["LICENSE"])
g(d, "branch", "old")
g(d, "checkout", "-q", "--orphan", "clean")
g(d, "rm", "-rq", "--cached", ".")
g(d, "add", "LICENSE")
g(d, "commit", "-q", "-m", "Initial commit")
commit(d, "Import project", [])
g(d, "branch", "-M", "clean", "main")
publish(d, {2: "old"})
# 3. squashed, and nothing kept the originals
d = project("gone-for-good")
commit(d, "First public version", [f"lib/{i}.txt" for i in range(70)], 100)
commit(d, "fix: one more", ["lib/0.txt"])
publish(d, {})
# 4. an ordinary squash merge, and a pull request that was closed without merging
d = project("normal-squash")
commit(d, "feat: start", ["a.txt"])
g(d, "checkout", "-q", "-b", "topic")
for i in range(5):
    commit(d, f"wip {i}", [f"b{i}.txt"])
g(d, "checkout", "-q", "main")
g(d, "merge", "-q", "--squash", "topic")
commit(d, "feat: topic (#7)", [])
g(d, "checkout", "-q", "-b", "dropped")
commit(d, "try something", ["c.txt"])
g(d, "checkout", "-q", "main")
publish(d, {7: "topic", 8: "dropped"})


def run(*a):
    p = subprocess.run([sys.executable, str(SCRIPT), "--agent", "claude", "--root", str(W / "code"), "--out", str(W / "out"), *a], cwd=W, env=env, capture_output=True, text=True)
    print(p.stdout, p.stderr)
    f = json.loads((W / "out/facts.json").read_text(encoding="utf-8"))
    return f, {k: v["commits"] for k, v in f["projects"].items()}


state = lambda: {p.name: (g(p, "for-each-ref"), g(p, "count-objects", "-v"), (p / ".git/FETCH_HEAD").exists()) for p in sorted((W / "code").iterdir())}
before = state()
f1, n1 = run()
f2, n2 = run("--fetch-refs")
bad = 0


def check(what, got, want):
    global bad
    bad += got != want
    print("ok  " if got == want else "FAIL", what, "" if got == want else f"got {got}, want {want}")


check("without the refs", n1, {"lost-and-found": 3, "license-first": 1, "gone-for-good": 2, "normal-squash": 2})
check("squashes noticed", sorted(f1["squashed_history"]), ["gone-for-good", "license-first", "lost-and-found"])
check("with the refs", n2, {"lost-and-found": 33, "license-first": 13, "gone-for-good": 2, "normal-squash": 2})
check("originals restored", {k: v["commits"] for k, v in f2["restored_history"].items()}, {"lost-and-found": 30, "license-first": 13})
check("history that can't be found is named", {k: v["pull_requests_searched"] for k, v in f2["squashed_history"].items()}, {"gone-for-good": True})
check("closed pull request is mentioned, not counted", "#8" in " ".join(f2["look_again"].get("normal-squash", [])) and "#7" not in " ".join(f2["look_again"]["normal-squash"]), True)
check("pull requests merged and opened", (f1["totals"]["prs"], f1["totals"]["prs_opened"], f2["totals"]["prs"], f2["totals"]["prs_opened"]), (1, None, 1, 4))
check("the user's clones are unchanged", state(), before)
sys.exit(1 if bad else 0)
