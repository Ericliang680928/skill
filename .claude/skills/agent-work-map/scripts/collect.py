#!/usr/bin/env python3
"""Collect what one coding agent did for the user, from records already on this computer.

  collect.py --detect                              which agent is running, which have records
  collect.py --agent codex [--since 2026-01-01] [--until 2026-12-31] [--out DIR]
             [--root DIR ...] [--email me@example.com ...] [--github] [--fetch-refs [NAME ...]]

Reads session records and git history, never changes them. Writes only inside --out:
  facts.json          every count, with how complete it is
  work/<project>.md   the commits and sessions of each project, for sorting into topics
  refs/<name>.git     only with --fetch-refs: branches and pull request refs from the project's remote
Python 3.9+, standard library and git only.
"""
import argparse, collections as C, datetime as dt, glob, json, os, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AGENTS = json.loads((HERE.parent / "assets" / "agents.json").read_text(encoding="utf-8"))
HOME = Path.home()
COMMIT_LINE = re.compile(r"^\[(?:[^\]\n]*?) ([0-9a-f]{7,40})\] (.*)$", re.M)
GIT_ENV = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
HELPERS = re.compile(r"^agent-a?(compact|prompt_suggestion|side_question)")
SKIP_DIRS = {"node_modules", "Library", "Applications", ".Trash", "venv", ".venv", "vendor", "Pods"}


# ---------- small helpers ----------
def git(path, *args, timeout=300):
    try:
        p = subprocess.run(["git", "-C", str(path), "-c", "log.showSignature=false", *args], capture_output=True, timeout=timeout, env=GIT_ENV)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None


def when(v):
    """Any timestamp in the records -> aware local datetime."""
    try:
        if isinstance(v, (int, float)):
            return dt.datetime.fromtimestamp(v / 1000 if v > 1e11 else v).astimezone()
        v = v.replace("Z", "+00:00")
        v = re.sub(r"\.(\d+)", lambda m: "." + (m.group(1) + "000000")[:6], v)
        return dt.datetime.fromisoformat(v).astimezone()
    except (ValueError, TypeError, AttributeError, OSError, OverflowError):
        return None


def model_name(s):
    """'claude-opus-4-5-20251101' or 'Claude Opus 4.5 (1M context)' -> 'Opus 4.5'; 'gpt-5.3-codex' -> 'GPT-5.3 Codex'."""
    if not s or s.startswith("<"):
        return None
    s = s.split("<")[0]
    s = re.sub(r"\[.*?\]|\(.*?\)", "", s).strip().lower()
    s = re.sub(r"[-@]?(20\d{6})(-v\d.*)?$", "", s.split("/")[-1])
    m = re.search(r"(opus|sonnet|haiku|fable|mythos)[ -](\d+)(?:[.-](\d{1,2}))?(?!\d)", s)
    if m:
        return f"{m.group(1).title()} {m.group(2)}" + (f".{m.group(3)}" if m.group(3) else "")
    m = re.search(r"claude[ -](\d+)(?:[.-](\d))?[ -](opus|sonnet|haiku)", s)
    if m:
        return f"{m.group(3).title()} {m.group(1)}" + (f".{m.group(2)}" if m.group(2) else "")
    m = re.search(r"gpt-?(\d[\w.]*)((?:[ -][a-z]+)*)", s)
    if m:
        return f"GPT-{m.group(1)}" + "".join(" " + w.title() for w in re.split(r"[ -]", m.group(2)) if w)
    m = re.search(r"\b(o\d)(-[a-z]+)?\b", s)
    if m:
        return m.group(0)
    m = re.search(r"gemini[ -](\d[\d.]*)[ -]?([a-z]+)?", s)
    if m:
        return f"Gemini {m.group(1)}" + (f" {m.group(2).title()}" if m.group(2) else "")
    return None


def new_session(sid, src):
    return dict(id=sid, src=src, start=None, end=None, cwds=C.Counter(), urls=set(), models=C.Counter(),
                prompts=0, first="", scripted=False, sub=set(), sub_extra=0, commits=[], tries=[])


def touch(s, t):
    s["start"] = min(s["start"] or t, t)
    s["end"] = max(s["end"] or t, t)


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and isinstance(x.get("text"), str))
    return ""


def prompt_line(t):
    t = t.strip()
    return "" if not t or t[0] == "<" or t.startswith("# AGENTS.md") or t.startswith("Caveat:") else re.sub(r"\s+", " ", t)[:120]


def commits_in(call, out, t0, t1, s):
    """A `git commit` the agent ran: read the '[branch sha] subject' line git prints."""
    if "commit" not in call["text"] or "git" not in call["text"]:
        return
    hits = COMMIT_LINE.findall(out or "")
    for sha, subj in hits:
        s["commits"].append(dict(sha=sha, subject=subj, t=t1, cwd=call["cwd"], model=call["model"]))
    if not hits and re.search(r"\bgit\b[^\n|;&]*\bcommit\b", call["text"]):
        s["tries"].append(dict(t0=t0, t1=t1, cwd=call["cwd"], model=call["model"]))


# ---------- Claude Code ----------
def claude_homes():
    if os.environ.get("CLAUDE_CONFIG_DIR"):
        return [Path(p) for p in os.environ["CLAUDE_CONFIG_DIR"].split(",")]
    return [HOME / ".claude", HOME / ".config" / "claude"]


def read_claude(homes, lo, hi, warn):
    S, seen_msg = {}, set()
    for home in homes:
        for f in sorted(glob.glob(str(home / "projects" / "*" / "**" / "*.jsonl"), recursive=True)):
            p = Path(f)
            rel = p.relative_to(home / "projects").parts
            is_sub = "subagents" in rel
            if is_sub and (not p.name.startswith("agent-") or HELPERS.match(p.name)):
                continue
            if not is_sub and len(rel) != 2:
                continue
            sid = rel[1] if is_sub else p.stem
            calls, active, agent_calls, legacy = {}, False, set(), set()
            s = S.get(sid) or new_session(sid, "local")
            try:
                fh = open(f, encoding="utf-8", errors="replace")
            except OSError:
                warn["unreadable Claude files"] += 1
                continue
            with fh:
                for line in fh:
                    if '"user"' not in line and '"assistant"' not in line:
                        continue
                    try:
                        r = json.loads(line)
                    except ValueError:
                        continue
                    if not isinstance(r, dict) or r.get("type") not in ("user", "assistant") or not isinstance(r.get("message"), dict):
                        continue
                    t = when(r.get("timestamp"))
                    if not t or not lo <= t <= hi or r.get("isMeta"):
                        continue
                    uid = r.get("uuid")
                    if uid and uid in seen_msg:      # resumed sessions can repeat earlier lines
                        continue
                    seen_msg.add(uid)
                    msg, content = r["message"], r["message"].get("content")
                    side = is_sub or r.get("isSidechain")
                    active = True
                    touch(s, t)
                    if r.get("cwd"):
                        s["cwds"][r["cwd"]] += 1
                    if str(r.get("entrypoint", "")).startswith("sdk"):
                        s["scripted"] = True
                    if r["type"] == "assistant":
                        m = model_name(msg.get("model"))
                        if m and msg.get("id") not in seen_msg:
                            seen_msg.add(msg.get("id"))
                            s["models"][m] += 1
                        for b in content if isinstance(content, list) else []:
                            if isinstance(b, dict) and b.get("type") == "tool_use":
                                if b.get("name") in ("Task", "Agent"):
                                    agent_calls.add(b.get("id"))
                                calls[b.get("id")] = dict(text=json.dumps(b.get("input"), ensure_ascii=False), cwd=r.get("cwd"), model=m, t=t)
                    else:
                        results = [b for b in content if isinstance(b, dict) and b.get("type") == "tool_result"] if isinstance(content, list) else []
                        for b in results:
                            c = calls.get(b.get("tool_use_id"))
                            if b.get("is_error"):
                                agent_calls.discard(b.get("tool_use_id"))
                            elif c:
                                commits_in(c, text_of(b.get("content")), c["t"], t, s)
                        if not results and side and not is_sub and r.get("parentUuid") is None:
                            legacy.add(uid)          # old versions kept subagents inside the main file
                        if not results and not side:
                            q = prompt_line(text_of(content))
                            if q:
                                s["prompts"] += 1
                                s["first"] = s["first"] or q
            if not active:
                continue
            S[sid] = s
            s.setdefault("agent_calls", set()).update(agent_calls)
            s.setdefault("files", {})
            if is_sub:
                try:
                    meta = json.loads(p.with_suffix(".meta.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    meta = {}
                s["files"][p.stem] = meta.get("toolUseId")
            elif legacy:
                s["files"].update({x: None for x in legacy})
    for s in S.values():
        # A call and its transcript are one dispatch. Old transcripts don't name their call, so pair them by number.
        named = {v for v in s["files"].values() if v}
        loose = sum(1 for v in s["files"].values() if not v)
        calls = s["agent_calls"]
        s["sub"] = calls | named
        s["sub_extra"] = max(0, loose - len(calls - named))
    first = min((s["start"] for s in S.values()), default=None)
    typed = 0
    for home in homes:                               # typed prompts are kept longer than transcripts
        for r in jsonl(home / "history.jsonl"):
            t, sid = when(r.get("timestamp")), r.get("sessionId")
            if t and sid and lo <= t <= hi and (sid not in S or S[sid]["src"] == "history"):
                s = S.setdefault(sid, new_session(sid, "history"))
                touch(s, t)
                s["prompts"] += 1
                s["cwds"][r.get("project") or ""] += 1
                s["first"] = s["first"] or prompt_line(str(r.get("display", "")))
    typed = sum(1 for s in S.values() if s["src"] == "history")
    keep = 30
    for home in homes:
        try:
            keep = int(json.loads((home / "settings.json").read_text(encoding="utf-8")).get("cleanupPeriodDays", keep))
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return S, dict(first=first, keep_days=keep, from_history=typed)


def jsonl(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    yield r
    except OSError:
        return


# ---------- Codex ----------
def codex_homes():
    return [Path(os.environ["CODEX_HOME"])] if os.environ.get("CODEX_HOME") else [HOME / ".codex"]


def open_rollout(f):
    if not f.endswith(".zst"):
        return open(f, encoding="utf-8", errors="replace")
    if shutil.which("zstd"):
        p = subprocess.run(["zstd", "-dcq", f], capture_output=True)
        if p.returncode == 0:
            return p.stdout.decode("utf-8", "replace").splitlines()
    raise OSError("cannot decompress")


def read_codex(homes, lo, hi, warn):
    S, spawned, done_ids = {}, {}, set()
    for home in homes:
        files = [f for d in ("sessions", "archived_sessions") for e in ("*.jsonl", "*.jsonl.zst")
                 for f in glob.glob(str(home / d / "**" / e), recursive=True)]
        for f in sorted(files):
            try:
                fh = open_rollout(f)
            except OSError:
                warn["Codex files that could not be read (compressed: install zstd)"] += 1
                continue
            meta, s, model, calls, seen = None, None, None, {}, set()
            for line in fh:
                if '"type":"event_msg"' in line[:200]:   # repeats what the other lines say
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                p = r.get("payload") if isinstance(r, dict) else None
                if not isinstance(p, dict):
                    continue
                t = when(r.get("timestamp"))
                kind = p.get("type")
                if r.get("type") == "session_meta":
                    if meta:                          # a copied parent header inside a fork or subagent
                        continue
                    meta = p
                    src = p.get("source")
                    sid = p.get("id") or Path(f).stem
                    if sid in done_ids:               # same session in sessions/ and archived_sessions/
                        break
                    done_ids.add(sid)
                    if isinstance(src, dict):
                        sp = src.get("subagent")
                        sp = sp.get("thread_spawn") if isinstance(sp, dict) else None
                        if not sp:
                            break                     # review, compaction and other built-in helpers
                        parent = sp.get("parent_thread_id")
                        s = new_session(sid, "sub")
                        s["parent"] = parent
                    else:
                        s = new_session(sid, "local")
                        s["scripted"] = src == "exec"
                    S[sid] = s
                    g = p.get("git") or {}
                    if g.get("repository_url"):
                        s["urls"].add(g["repository_url"])
                    if p.get("cwd"):
                        s["cwds"][p["cwd"]] += 1
                    continue
                if s is None or not t or not lo <= t <= hi:
                    continue
                if r.get("type") == "turn_context":
                    touch(s, t)
                    model = model_name(p.get("model")) or model
                    if model:
                        s["models"][model] += 1
                    if p.get("cwd"):
                        s["cwds"][p["cwd"]] += 1
                elif kind in ("function_call", "custom_tool_call", "local_shell_call"):
                    touch(s, t)
                    text = p.get("arguments") or p.get("input") or json.dumps(p.get("action") or "")
                    m = re.search(r'"(?:workdir|cwd)"\s*:\s*"([^"]+)"', text)
                    calls[p.get("call_id")] = dict(text=text, cwd=m.group(1) if m else next(reversed(s["cwds"]), None), model=model, t=t, name=p.get("name"))
                elif kind in ("function_call_output", "custom_tool_call_output"):
                    c, out = calls.get(p.get("call_id")), p.get("output")
                    out = out if isinstance(out, str) else out.get("content", "") if isinstance(out, dict) else text_of(out)
                    if c:
                        out = str(out)
                        if out.startswith('{"output"'):   # older versions wrap the text in JSON
                            try:
                                out = json.loads(out)["output"]
                            except (ValueError, KeyError, TypeError):
                                pass
                        commits_in(c, out, c["t"], t, s)
                        if c.get("name") == "spawn_agent":
                            m = re.search(r'"agent_id"\s*:\s*"([^"]+)"', out)
                            if m:
                                spawned[m.group(1)] = (s["id"], t)
                elif kind == "message" and p.get("role") == "user":
                    q = prompt_line(text_of(p.get("content")))
                    if q:
                        touch(s, t)
                        s["prompts"] += 1
                        s["first"] = s["first"] or q
    S = {k: v for k, v in S.items() if v["start"]}
    root = lambda i: root(S[i]["parent"]) if i in S and S[i]["src"] == "sub" and S[i].get("parent") != i else i
    for sid, (parent, t) in spawned.items():
        if sid not in S and root(parent) in S:
            S[root(parent)]["sub"].add(sid)
    for sid in [k for k, v in S.items() if v["src"] == "sub"]:
        s, r = S[sid], root(sid)
        if r not in S or r == sid:                    # parent transcript is gone: keep the dispatch
            S.setdefault("orphans", new_session("orphans", "orphan"))
            r = "orphans"
            touch(S[r], s["start"])
        S[r]["sub"].add(sid)
        S[r]["models"].update(s["models"])
        S[r]["commits"] += s["commits"]
        S[r]["tries"] += s["tries"]
        S[r]["cwds"].update(s["cwds"])
    S = {k: v for k, v in S.items() if v["src"] != "sub"}
    first = min((s["start"] for s in S.values()), default=None)
    typed = 0
    for home in homes:
        for r in jsonl(home / "history.jsonl"):
            t, sid = when(r.get("ts")), r.get("session_id")
            if t and sid and lo <= t <= hi and sid not in done_ids:
                s = S.setdefault(sid, new_session(sid, "history"))
                touch(s, t)
                s["prompts"] += 1
                s["first"] = s["first"] or prompt_line(str(r.get("text", "")))
    typed = sum(1 for s in S.values() if s["src"] == "history")
    return S, dict(first=first, keep_days=None, from_history=typed)


READERS = {"claude": (claude_homes, read_claude), "codex": (codex_homes, read_codex)}


# ---------- git ----------
def url_key(u):
    u = re.sub(r"\.git/?$", "", (u or "").strip())
    m = re.match(r"(?:[a-z+]+://)?(?:[^@/]+@)?([^/:]+)(?::\d+)?[:/](.+)$", u)
    return f"{m.group(1)}/{m.group(2)}".lower() if m else None


class Repos:
    def __init__(self):
        self.by_key, self.cache = {}, {}

    def at(self, cwd):
        """Repository key for a folder, or None. Deleted worktrees resolve through their parent folder."""
        if not cwd:
            return None
        cwd = str(cwd).replace("file://", "")
        if cwd in self.cache:
            return self.cache[cwd]
        p, key = Path(cwd), None
        while not p.is_dir() and p != p.parent and p != HOME:
            p = p.parent
        if p.is_dir() and not (p != Path(cwd) and p in (HOME, Path("/"))):
            key = self.add(p)
        self.cache[cwd] = key
        return key

    def of(self, cwd, urls=()):
        """Like at(), and for a folder that has moved or gone: the repository of the same name, or the one the session names."""
        key = self.at(cwd)
        if key or not cwd or Path(str(cwd).replace("file://", "")).is_dir():
            return key
        names = C.defaultdict(set)
        for k, r in self.by_key.items():
            for n in {r["name"]} | {Path(d).parent.name if Path(d).name == ".git" else re.sub(r"\.git$", "", Path(d).name) for d in r["dirs"]}:
                names[n.lower()].add(k)
        for part in reversed(re.split(r"[/\\]", str(cwd))):
            if len(names.get(part.lower(), ())) == 1:
                return next(iter(names[part.lower()]))
        here = {r["url"]: k for k, r in self.by_key.items() if r["url"]}
        return next((here[url_key(u)] for u in urls if url_key(u) in here), None)

    def add(self, path):
        out = git(path, "rev-parse", "--git-common-dir")
        if not out:
            return None
        common = os.path.realpath(os.path.join(str(path), out.strip()))
        url = (git(path, "config", "--get", "remote.origin.url") or "").strip()
        key = url_key(url) or common
        r = self.by_key.setdefault(key, dict(key=key, dirs=[], url=url_key(url), name=(url_key(url) or str(Path(common).parent)).split("/")[-1]))
        if common not in r["dirs"]:
            r["dirs"].append(common)
        if url:                                       # keep the owner's capitals
            path = re.split(r"[/:]", re.sub(r"\.git/?$", "", url))
            r["name"], r["owner"] = path[-1], path[-2] if len(path) > 1 else ""
        return key

    def scan(self, root, depth=4):
        root = Path(root).expanduser()
        stack = [(root, 0)]
        while stack:
            d, n = stack.pop()
            if (d / ".git").exists() or (d / "HEAD").is_file() and (d / "objects").is_dir():
                self.add(d)
                continue
            if n >= depth:
                continue
            try:
                kids = [x for x in d.iterdir() if x.is_dir() and not x.is_symlink() and not x.name.startswith(".") and x.name not in SKIP_DIRS]
            except OSError:
                continue
            stack += [(k, n + 1) for k in kids]


def calls_itself(d):
    """What a project calls itself: titles in its README, site and package files, for whoever names the circles."""
    files = [x for x in (git(d, "ls-tree", "-r", "--name-only", "HEAD") or "").splitlines() if x.count("/") <= 2 and not re.search(r"(^|/)(node_modules|vendor|dist|build|tests?|examples?|fixtures)/", x)]
    want, out = r"(readme[^/]*\.(md|markdown|txt|rst)|readme|package\.json|app\.json|manifest\.json|[^/]*\.webmanifest|index\.html|pyproject\.toml)", []
    for x in sorted((x for x in files if re.fullmatch(want, x.split("/")[-1], re.I)), key=lambda x: (x.count("/"), "readme" not in x.lower(), x))[:10]:
        t, base = (git(d, "show", f"HEAD:{x}") or "")[:200000], x.split("/")[-1].lower()
        got = []
        if base.startswith("readme"):
            t = re.sub(r"```.*?```|<!--.*?-->|!\[[^\]]*\]\([^)]*\)", "", t, flags=re.S)
            t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
            m = re.search(r"^#\s+(.+)$|<h1[^>]*>(.*?)</h1>|^(.+)\n=+$", t, re.M | re.S if "<h1" in t and not re.search(r"^# ", t, re.M) else re.M)
            got.append(next(g for g in m.groups() if g) if m else "")
            got.append(next((y for y in t[m.end() if m else 0:].splitlines() if re.search(r"\w{2}", re.sub(r"<[^>]*>", "", y)) and not re.match(r"\s*(#|\||```)", y)), ""))
        elif base.endswith(".html"):
            got += re.findall(r"<title[^>]*>(.*?)</title>", t, re.S | re.I)[:1]
        elif base.endswith(".toml"):
            got += re.findall(r'^description\s*=\s*"(.+)"', t, re.M)[:1]
        else:
            try:
                j = json.loads(t)
                j = j.get("expo", j) if isinstance(j.get("expo", j), dict) else j
                got += [j.get(k) for k in ("displayName", "productName", "short_name", "name", "description")]
            except (ValueError, AttributeError):
                pass
        got = list(dict.fromkeys(re.sub(r"\s+", " ", re.sub(r"<[^>]*>|[*`]", "", y)).strip()[:120] for y in got if isinstance(y, str)))
        if any(got):
            out.append(f"{x}: " + " | ".join(y for y in got if y))
    return out


def signers(subject, body, name, email):
    """Which agents a commit says wrote it, and the model if the signature names one."""
    found, model = {}, None
    trailers = re.findall(r"^\s*co-authored-by:\s*(.+)$", body, re.I | re.M)
    for a, d in AGENTS.items():
        hit = [t for t in trailers if any(re.search(x, t, re.I) for x in d["trailer"])]
        if hit or any(re.search(x, body, re.I | re.M) for x in d["body"]) or any(re.search(x, v, re.I) for x in d["author"] for v in (email, name)):
            found[a] = next((m for m in map(model_name, hit) if m), None)
    return found


def read_log(repo, lo, dirs=None, refs=("--exclude=refs/stash", "--all")):
    out = {}
    fmt = "%x1e%H%x1f%P%x1f%aI%x1f%cI%x1f%ae%x1f%an%x1f%s%x1f%b%x1f%T%x1f"
    for d in dirs or repo["dirs"]:
        txt = git(d, "log", *refs, f"--since={(lo - dt.timedelta(days=2)).isoformat()}", "--name-only", "--no-renames", "--no-ext-diff", f"--format={fmt}", timeout=900)
        if txt is None:
            repo["error"] = True
            continue
        for rec in txt.split("\x1e")[1:]:
            v = rec.split("\x1f")
            if len(v) < 10:
                continue
            out.setdefault(v[0], dict(sha=v[0], parents=v[1].split(), at=when(v[2]), ct=when(v[3]), email=v[4].lower(), author=v[5], subject=v[6], body=v[7], tree=v[8],
                                      files=[x for x in v[9].strip().split("\n") if x][:400], dir=d))
    return out


def fetch_refs(repo, dest):
    """Branches and pull request refs of the remote, in a scratch repository beside the results.

    The user's clone is not touched. The scratch repository borrows its objects, so little is downloaded."""
    src = repo["dirs"][0]
    url = (git(src, "config", "--get", "remote.origin.url") or "").strip()
    if not url:
        return None
    if not (dest / "HEAD").exists():
        subprocess.run(["git", "init", "-q", "--bare", str(dest)], capture_output=True, env=GIT_ENV)
        (dest / "objects" / "info").mkdir(parents=True, exist_ok=True)
        (dest / "objects" / "info" / "alternates").write_text(os.path.join(src, "objects") + "\n", encoding="utf-8")
    ok = git(dest, "fetch", "-q", "--no-tags", "--no-write-fetch-head", url, "+refs/heads/*:refs/remotes/origin/*", "+refs/pull/*/head:refs/pull/*/head", "+refs/merge-requests/*/head:refs/pull/*/head", timeout=600)
    return None if ok is None else str(dest)


def find_originals(repo, log, lo):
    """Commits that only pull request refs still hold.

    When a project is squashed for release, its real commits can survive in an old pull request. They count when a commit of
    that pull request has exactly the same files as a commit in today's history and the two share no ancestor. An ordinary
    squash merge shares its base with the main branch, so it never matches and is not counted twice."""
    d = repo["refs"]
    only = {k: c for k, c in read_log(repo, lo, [d], ("--glob=refs/pull/*",)).items() if k not in log}
    trees, back, drop, used = C.defaultdict(list), {}, set(), set()
    for c in log.values():
        trees[c["tree"]].append(c["sha"])
    for c in only.values():
        for t in trees.get(c["tree"], []):
            if not c["parents"] or git(d, "merge-base", c["sha"], t) is not None:
                continue
            stack = [c["sha"]]
            while stack:
                x = stack.pop()
                if x in only and x not in back:
                    back[x] = only[x]
                    stack += only[x]["parents"]
            drop.add(t)
            used.add(c["sha"][:8])
    # a one-commit copy of the squash can sit in a pull request too
    drop |= {k for k, c in only.items() if c["tree"] in {log[t]["tree"] for t in drop} and not c["parents"]}
    merged = {int(n) for c in log.values() for n in re.findall(r"\(#(\d+)\)$|^Merge pull request #(\d+)", c["subject"]) for n in n if n}
    loose, repo["tips"] = {}, {}
    for line in (git(d, "for-each-ref", "--format=%(objectname) %(refname)", "refs/pull") or "").splitlines():
        sha, ref = line.split(" ", 1)
        n = int(re.search(r"(\d+)/head$", ref).group(1))
        repo["tips"][n] = only.get(sha) or log.get(sha)
        if sha in only and sha not in back and n not in merged:
            loose[n] = sha
    return back, drop, used, loose


def big_start(repo, log, emails, lo, hi):
    """A first commit (or the one right after an empty start) that holds a finished project."""
    for c in log.values():
        if not c["at"] or not lo <= c["at"] <= hi or c["email"] not in emails:
            continue
        if not c["parents"] or (len(c["parents"]) == 1 and c["parents"][0] in log and not log[c["parents"][0]]["parents"]):
            n = sum(int(x.split("\t")[0]) for x in (git(c["dir"], "show", "--numstat", "--no-renames", "--format=", c["sha"]) or "").splitlines() if x[:1].isdigit())
            if n >= 5000 or len(c["files"]) >= 60:
                return c["sha"], len(c["files"]), n
    return None


def gh_prs(repo, agent, lo, hi, login, by_sha):
    """The user's pull requests by the agent, merged and opened, through the GitHub API (reads only)."""
    got, opened, page = set(), set(), 1
    m = re.match(r"github\.com/([^/]+/[^/]+)$", repo["url"] or "")
    while m and page <= 30:
        p = subprocess.run(["gh", "api", f"repos/{m.group(1)}/pulls?state=all&per_page=100&page={page}"], capture_output=True, text=True)
        try:
            rows = json.loads(p.stdout) if p.returncode == 0 else None
        except ValueError:
            rows = None
        if rows is None:
            return None
        for r in rows:
            t, t0 = when(r.get("merged_at")), when(r.get("created_at"))
            here = [bool(x) and lo <= x <= hi for x in (t, t0)]
            if not any(here) or (r.get("user") or {}).get("login") != login:
                continue
            c = by_sha.get(r.get("merge_commit_sha") or "")
            if (c and c["mine"]) or any(re.search(x, r.get("body") or "", re.I | re.M) for x in AGENTS[agent]["body"]) or any(re.search(x, r["head"]["ref"]) for x in AGENTS[agent]["branch"]):
                got.update([r["number"]] if here[0] else [])
                opened.add(r["number"])
        if len(rows) < 100:
            break
        page += 1
    return got, opened


# ---------- main ----------
def detect():
    running = [a for a, d in AGENTS.items() if any(os.environ.get(e) for e in d["env"])]
    have = {}
    for a, (homes, _) in READERS.items():
        pats = {"claude": ["projects/*/*.jsonl"], "codex": ["sessions/**/rollout-*", "archived_sessions/**/rollout-*"]}[a]
        have[a] = sum(len(glob.glob(str(h / p), recursive=True)) for h in homes() for p in pats)
    return running, have


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    today = dt.date.today()
    ap.add_argument("--agent", default="auto", help="auto, " + ", ".join(AGENTS))
    ap.add_argument("--detect", action="store_true")
    ap.add_argument("--since", default=f"{today.year}-01-01")
    ap.add_argument("--until", default=str(today))
    ap.add_argument("--out")
    ap.add_argument("--root", action="append", default=[], help="folder that holds more git repositories")
    ap.add_argument("--email", action="append", default=[], help="another commit address of the user")
    ap.add_argument("--fetch-refs", nargs="*", metavar="NAME", help="fetch branches and pull request refs from the remotes (all projects, or the named ones) into --out")
    ap.add_argument("--github", action="store_true", help="also count pull requests, merged and opened, with gh")
    a = ap.parse_args()
    running, have = detect()
    if a.detect:
        print(json.dumps(dict(running=running, session_files=have, choices=list(AGENTS)), indent=1))
        return
    agent = a.agent.lower()
    if agent == "auto":
        if len(running) != 1:
            sys.exit(f"Cannot tell which agent to use. Running: {running or 'unknown'}; session files: {have}. Pass --agent.")
        agent = running[0]
    if agent not in AGENTS:
        sys.exit(f"Unknown agent {agent}. Known: {', '.join(AGENTS)}. Add it to assets/agents.json.")
    try:
        d0, d1 = dt.date.fromisoformat(a.since), min(dt.date.fromisoformat(a.until), today)
    except ValueError:
        sys.exit("--since and --until are dates like 2026-01-31")
    if d0 > d1:
        sys.exit("--since is after --until")
    lo = dt.datetime.combine(d0, dt.time.min).astimezone()
    hi = dt.datetime.combine(d1, dt.time.max).astimezone()
    out = Path(a.out or f"agent-work-map-{agent}-{d1.year}")
    (out / "work").mkdir(parents=True, exist_ok=True)
    warn, notes = C.Counter(), []

    S, info = {}, None
    if agent in READERS:
        homes, reader = READERS[agent]
        S, info = reader(homes(), lo, hi, warn)
    # repositories: where sessions ran, plus --root folders
    R = Repos()
    for s in S.values():
        for c in s["cwds"]:
            R.at(c)
    for r in a.root:
        R.scan(r)
    if not a.root:
        R.at(os.getcwd())
    emails = {e.lower() for e in a.email}
    names = set()
    for scope in [Path.cwd()] + [Path(r["dirs"][0]) for r in R.by_key.values()]:
        e, n = git(scope, "config", "--get", "user.email"), git(scope, "config", "--get", "user.name")
        emails |= {e.strip().lower()} if e and e.strip() else set()
        names |= {n.strip().casefold()} if n and n.strip() else set()

    # commits
    logs, by_sha, kept, others, side = {}, {}, {}, C.Counter(), C.defaultdict(C.Counter)
    twins, bots, copies, signed_by, unsigned = {}, C.Counter(), 0, C.Counter(), 0
    restored, loose_prs, replaced, wanted, scratch = {}, {}, set(), {x.lower() for x in a.fetch_refs or []}, set()
    for key, r in sorted(R.by_key.items()):
        log = logs[key] = read_log(r, lo)
        if a.fetch_refs is not None and (not wanted or r["name"].lower() in wanted):
            name = re.sub(r"[^\w.-]+", "-", r["name"])
            while name.lower() in scratch:
                name += "-2"
            scratch.add(name.lower())
            r["refs"] = fetch_refs(r, (out / "refs" / f"{name}.git").resolve())
            if r["refs"]:
                for k, c in read_log(r, lo, [r["refs"]], ("--glob=refs/remotes/*",)).items():
                    log.setdefault(k, c)              # branches this clone didn't have yet
                back, drop, used, loose = find_originals(r, log, lo)
                if back:
                    log.update(back)
                    replaced |= drop
                    restored[key] = dict(commits=set(back), found_at=sorted(used), instead_of=sorted(x[:8] for x in drop))
                if loose:
                    loose_prs[key] = loose
            else:
                notes.append(f"Branches and pull requests of {r['name']} could not be fetched (no remote, no access or no network).")
        humans = {c["email"] for c in log.values() if c["email"] not in emails and not any(re.search(x, v, re.I) for d in AGENTS.values() for x in d["author"] for v in (c["email"], c["author"]))}
        for c in log.values():
            c.update(p=key, mine=False)
            by_sha.setdefault(c["sha"], c)
            if not c["at"] or not lo <= c["at"] <= hi:
                continue
            c["sign"] = signers(c["subject"], c["body"], c["author"], c["email"])
            is_bot = any(re.search(x, v, re.I) for d in AGENTS.values() for x in d["author"] for v in (c["email"], c["author"]))
            if c["email"] not in emails and not is_bot:
                if c["author"].casefold() in names:
                    others[(c["author"], c["email"])] += 1
                    side[key]["same_name_other_address"] += 1
                continue
            if c["sha"] in kept or c["sha"] in replaced:   # the same commit in a clone, mirror or fork; a squash whose originals count
                continue
            c["bot_only"] = is_bot and c["email"] not in emails and bool(humans)
            kept[c["sha"]] = c
    # sessions -> commits
    short, titled, placed = C.defaultdict(list), C.defaultdict(list), C.defaultdict(list)
    for sha, c in kept.items():
        short[sha[:7]].append(sha)
        titled[c["subject"]].append(c)
        placed[c["p"]].append(c)
    for s in S.values():
        home = {k for k in (R.of(c, s["urls"]) for c in s["cwds"]) if k}
        for ev in s["commits"]:
            hit = next((x for x in short.get(ev["sha"][:7], []) if x.startswith(ev["sha"])), None)
            if not hit:                               # amended or rebased later: same subject, author date kept
                near = [c for c in titled.get(ev["subject"], []) if abs((c["at"] - ev["t"]).total_seconds()) < 180]
                hit = near[0]["sha"] if near else None
            if hit:
                kept[hit].setdefault("session", s["id"])
                kept[hit].setdefault("smodel", ev["model"])
                kept[hit]["bot_only"] = False
        for ev in s["tries"]:                         # `git commit -q` prints nothing: use the moment it ran
            near = [c for k in {R.of(ev["cwd"], s["urls"])} | home for c in placed.get(k, []) if c["ct"] and -2 <= (c["ct"] - ev["t0"]).total_seconds() and (c["ct"] - ev["t1"]).total_seconds() <= 2]
            if len(near) == 1:
                near[0].setdefault("session", s["id"])
                near[0].setdefault("smodel", ev["model"])
                near[0]["bot_only"] = False
    commits = []
    for c in sorted(kept.values(), key=lambda c: (c["at"], c["sha"])):
        mine = agent in c["sign"] or ("session" in c and not c["sign"])
        if c["bot_only"]:
            if mine:
                bots[c["p"]] += 1
            continue
        if not mine:
            if c["sign"]:
                signed_by.update(c["sign"].keys())
                side[c["p"]]["signed_by_other_agents"] += 1
            else:
                unsigned += 1
                side[c["p"]]["no_agent_evidence"] += 1
            continue
        t = (c["at"].isoformat(), c["email"], c["subject"])
        if t in twins:                                # rebased or cherry-picked copy
            copies += 1
            side[c["p"]]["repeated_copies"] += 1
            by_sha[c["sha"]]["mine"] = True
            continue
        twins[t] = c
        c["mine"] = by_sha[c["sha"]]["mine"] = True
        c["model"] = c["sign"].get(agent) or c.get("smodel")
        if not c["model"] and c.get("session"):
            m = S[c["session"]]["models"]
            c["model"] = next(iter(m)) if len(m) == 1 else None
        commits.append(c)
    # sessions that ran elsewhere but signed a commit here
    for c in commits:
        m = re.search(r"^Claude-Session:\s*\S*?(session_\w+|[0-9a-f-]{36})\s*$", c["body"], re.M) if agent == "claude" else None
        if m and "session" not in c:
            s = S.setdefault(m.group(1), new_session(m.group(1), "signature"))
            touch(s, c["at"])
            c["session"] = s["id"]

    # projects
    used, P = set(), {}

    def pid(name):
        base = re.sub(r"[^\w.-]+", "-", name).strip("-.") or "project"
        i, n = base, 2
        while i.lower() in used:
            i, n = f"{base}-{n}", n + 1
        used.add(i.lower())
        return i

    ids = {}
    order = C.Counter(c["p"] for c in commits)
    for s in S.values():
        w = C.Counter()
        for c, n in s["cwds"].items():
            k = R.of(c, s["urls"])
            if not k:
                u = next(iter(s["urls"]), None)
                k = url_key(u) if u else ("dir:" + c if c and Path(c) not in (HOME, Path("/"), Path("/tmp")) else None)
            if k:
                w[k] += n
        s["at"] = w
    for c in commits:
        if c.get("session"):
            S[c["session"]]["at"][c["p"]] += 1 if "at" in S[c["session"]] else 0
    for s in S.values():
        if s["src"] != "orphan":
            order.update({k: 0 for k in s["at"]})
    plain = lambda k: R.by_key[k]["name"] if k in R.by_key else k.split("/")[-1]
    same = C.Counter(plain(k).lower() for k in order)
    for k in sorted(order, key=lambda k: (-order[k], k)):
        r = R.by_key.get(k)
        ids[k] = pid(plain(k))
        owner = (r or {}).get("owner") or (k.split("/")[-2] if k.count("/") > 1 else "")
        # the name on the circle: as the repository spells it, with its owner when two projects share it
        P[ids[k]] = dict(name=f"{owner}/{plain(k)}" if same[plain(k).lower()] > 1 and owner else plain(k), kind="repo" if r else "folder" if k.startswith("dir:") else "remote", url=(r or {}).get("url") or (None if k.startswith("dir:") else k),
                         commits=0, sessions=0, subagents=0, models=C.Counter(), first=None, last=None, prs=0)
    sess = []
    for s in S.values():
        n_sub = len(s["sub"]) + s["sub_extra"]
        ps = [ids[k] for k, _ in s["at"].most_common() if k in ids]
        if ps and n_sub:
            P[ps[0]]["subagents"] += n_sub
        if s["src"] == "orphan":
            sess.append(dict(id="orphans", src="orphan", projects=[], models={}, subagents=n_sub, prompts=0, scripted=False, start=None, first=""))
            continue
        for p in ps:
            P[p]["sessions"] += 1
        sess.append(dict(id=s["id"], src=s["src"], start=s["start"].isoformat(timespec="minutes"), projects=ps, models=dict(s["models"]),
                         subagents=n_sub, prompts=s["prompts"], scripted=s["scripted"], first=s["first"]))
    rows = []
    for c in commits:
        q = P[ids[c["p"]]]
        q["commits"] += 1
        q["models"][c["model"] or ""] += 1
        day = str(c["at"].date())
        q["first"], q["last"] = min(q["first"] or day, day), max(q["last"] or day, day)
        rows.append(dict(sha=c["sha"][:12], project=ids[c["p"]], day=day, subject=c["subject"], model=c["model"], session=c.get("session"),
                         evidence="signature" if agent in c["sign"] else "session", files=c["files"][:40]))

    # pull requests: merge commits and "(#12)" squashes that carry the agent's commits
    pr_of = {}                                        # commit -> the merged pull request it came in with
    prs, opened, asked, gh_state = C.defaultdict(set), C.defaultdict(set), set(), "off"
    for key, log in logs.items():
        for c in log.values():
            if not c["at"] or not lo <= c["ct"] <= hi:
                continue
            m = re.match(r"Merge pull request #(\d+) from ", c["subject"])
            g = re.search(r"^See merge request \S*!(\d+)\s*$", c["body"], re.M)
            if len(c["parents"]) == 2 and (m or g):
                inside = (git(c["dir"], "rev-list", f"{c['parents'][0]}..{c['parents'][1]}", "--") or "").split()
                if any(by_sha.get(x, {}).get("mine") for x in inside):
                    prs[key].add(int((m or g).group(1)))
                    for x in inside:
                        pr_of.setdefault(x[:12], int((m or g).group(1)))
            m = re.search(r"\(#(\d+)\)$", c["subject"])
            if m and by_sha[c["sha"]]["mine"]:
                prs[key].add(int(m.group(1)))
                pr_of[c["sha"][:12]] = int(m.group(1))
    if a.github:
        gh_state = "failed"
        u = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True) if shutil.which("gh") else None
        if u and u.returncode == 0 and u.stdout.strip():
            gh_state = "ok"
            for key, r in R.by_key.items():
                got = gh_prs(r, agent, lo, hi, u.stdout.strip(), by_sha)
                if got is None:
                    notes.append(f"GitHub did not answer for {r['name']}; its pull requests come from local history only.")
                else:
                    prs[key] |= got[0]
                    opened[key] |= got[1]
                    asked.add(key)
    for key, r in R.by_key.items():                   # opened, merged or not: the last commit of the pull request is the agent's
        if r.get("refs"):
            asked.add(key)
            opened[key] |= {n for n, c in r["tips"].items() if c and c["at"] and lo <= c["at"] <= hi and (c.get("mine") or c["email"] in emails and agent in signers(c["subject"], c["body"], c["author"], c["email"]))}
        opened[key] |= prs[key]
    # only a number when every project with a remote could be asked
    all_asked = asked and all(k in asked or not r["url"] for k, r in R.by_key.items() if ids.get(k) and P[ids[k]]["commits"])
    for key, v in prs.items():
        if ids.get(key):
            P[ids[key]]["prs"] = len(v)

    for r in rows:
        r["pr"] = pr_of.get(r["sha"][:12])
    for k, r in R.by_key.items():                     # where unfinished.py and draw3d.py look things up
        if k in ids:
            P[ids[k]].update(dirs=r["dirs"], refs=r.get("refs"))

    # links between projects
    rel = C.Counter()
    for s in sess:
        ps = sorted(s["projects"])
        rel.update((x, y, "session") for i, x in enumerate(ps) for y in ps[i + 1:])
    slugs = {("/".join(r["url"].split("/")[1:])): ids[k] for k, r in R.by_key.items() if r["url"] and k in ids and r["url"].count("/") >= 2}
    if len(slugs) > 1:
        pat = re.compile(r"(?<![\w./-])(?:[\w.-]+\.[a-z]+[/:])?(" + "|".join(re.escape(x) for x in sorted(slugs, key=len, reverse=True)) + r")(?![\w-])", re.I)
        for k, r in R.by_key.items():
            if k not in ids:
                continue
            txt = [c["subject"] + "\n" + c["body"] for c in commits if c["p"] == k]
            args = [x for u in slugs for x in ("-e", u)]
            txt.append(git(r["dirs"][0], "grep", "-I", "-h", "-i", "-F", *args, "HEAD", "--", "*.md", "package.json", ".gitmodules") or "")
            hit = {slugs[m.group(1).lower()] for t in txt for m in pat.finditer(t)} - {ids[k]}
            rel.update((min(ids[k], y), max(ids[k], y), "mention") for y in hit)

    # how complete each number is
    days = sorted({r["day"] for r in rows})
    models = sorted({m for r in rows for m in [r["model"]] if m} | {m for s in sess for m in s["models"]})
    real = [s for s in sess if s["src"] != "orphan"]
    totals = dict(commits=len(rows), prs=sum(len(v) for k, v in prs.items() if k in ids), prs_opened=sum(len(v) for k, v in opened.items() if k in ids) if all_asked else None,
                  commits_signed=sum(r["evidence"] == "signature" for r in rows), sessions=len(real) if agent in READERS else None,
                  subagents=sum(s["subagents"] for s in sess) if agent in READERS else None, models=models or None, active_days=len(days))
    cover = {}
    if info:
        gone = info["first"] and info["keep_days"] and (dt.datetime.now().astimezone() - lo).days > info["keep_days"]
        cover = dict(records_from=str(info["first"].date()) if info["first"] else None, records_deleted_after_days=info["keep_days"],
                     partial=["sessions", "subagents"] if gone else [], sessions_from_prompt_history=info["from_history"],
                     sessions_from_commit_signatures=sum(s["src"] == "signature" for s in real))
        if gone:
            notes.append(f"{AGENTS[agent]['label']} deletes session records after {info['keep_days']} days, so sessions and subagents before {cover['records_from']} are missing or incomplete.")
        if not info["first"]:
            notes.append("No session records were found on this computer for the period.")
    else:
        notes.append(f"Sessions and subagents are left out: this skill has no reader for {AGENTS[agent]['label']}'s own records, only for its commit signatures.")
    if others:
        notes.append("Same name, other address, not counted (pass --email if they are the user's): " + "; ".join(f"{n} <{e}> {k}" for (n, e), k in others.most_common(8)))
    if bots:
        notes.append("Commits authored by the agent itself in repositories shared with other people, not counted: " + ", ".join(f"{R.by_key[k]['name']} {n}" for k, n in bots.items()))
    notes += [f"{n} {k}" for k, n in warn.items()]
    bad = [r["name"] for r in R.by_key.values() if r.get("error")]
    if bad:
        notes.append("Git history could not be read: " + ", ".join(bad))
    lost = sum(p["kind"] == "remote" for p in P.values())
    if lost:
        notes.append(f"{lost} repositories were used in sessions but are not on this computer, so their commits are missing.")
    # projects whose number may be too small, and a brief for someone to count them again without seeing ours
    look, squashed, found = {}, {}, {}
    for k, r in R.by_key.items():
        name, why = ids.get(k, r["name"]), []
        start = big_start(r, logs[k], emails, lo, hi)
        if k in restored:
            n = sum(1 for c in commits if c["p"] == k and c["sha"] in restored[k]["commits"])
            found[name] = dict(commits=n, found_at=restored[k]["found_at"], instead_of=restored[k]["instead_of"])
        elif start:
            searched = bool(r.get("refs"))
            squashed[name] = dict(first_commit=start[0][:8], files=start[1], lines=start[2], pull_requests_searched=searched)
            why.append(f"one early commit holds {start[1]} files and {start[2]:,} lines, so the history before it may be squashed" + ("; its pull requests don't have the originals" if searched else f"; search its pull requests with --fetch-refs {r['name']}"))
        if k in loose_prs:
            v = loose_prs[k]
            why.append("pull requests whose commits are in no branch and that no merge mentions: " + ", ".join(f"#{n}" for n in sorted(v)[:12]))
        if k not in ids:
            if why:
                look[name] = why
            continue
        q, w = P[ids[k]], side[k]
        q["not_counted"] = dict(w)
        if w["no_agent_evidence"] > q["commits"]:
            why.append(f"{w['no_agent_evidence']} of the user's commits show no agent")
        if w["same_name_other_address"]:
            why.append(f"{w['same_name_other_address']} commits by the same name with another address")
        if q["sessions"] >= 5 and q["commits"] * 2 < q["sessions"]:
            why.append(f"{q['sessions']} sessions but few commits")
        if w["repeated_copies"] * 4 > q["commits"] > 0:
            why.append(f"{w['repeated_copies']} commits left out as copies")
        if why:
            look[ids[k]] = why
    B = ["# Count these again", "", f"Agent: {AGENTS[agent]['label']}. Period: {d0} to {d1}, by author date, local time.", "The user's commit addresses: " + ", ".join(sorted(emails)), "",
         "Follow references/recount.md of the skill. Don't open facts.json, map.json, copy.txt or work/ before you have your own numbers.", ""]
    for k, r in sorted(R.by_key.items(), key=lambda x: ids.get(x[0], "~")):
        if k in ids:
            B.append(f"- {ids[k]}: " + ", ".join(r["dirs"] + ([r["refs"] + " (branches and pull request refs of the remote)"] if r.get("refs") else [])))
    rest = [f"- {r['name']}: " + ", ".join(r["dirs"] + ([r["refs"]] if r.get("refs") else [])) for k, r in sorted(R.by_key.items()) if k not in ids]
    B += ["", "Seen on this computer, but nothing by the agent was found in them:", ""] + rest if rest else []
    (out / "recount-brief.md").write_text("\n".join(B) + "\n", encoding="utf-8")
    facts = dict(agent=agent, label=AGENTS[agent]["label"], since=str(d0), until=str(d1), totals=totals, coverage=cover, notes=notes, look_again=look, squashed_history=squashed, restored_history=found,
                 not_counted=dict(signed_by_other_agents=dict(signed_by), user_commits_without_agent_evidence=unsigned, repeated_copies=copies), pr_source=dict(local_history=True, github=gh_state),
                 projects={k: dict(v, models=dict(v["models"])) for k, v in P.items()}, commits=rows, sessions=sess,
                 relations=[dict(a=x, b=y, type=t, n=n) for (x, y, t), n in sorted(rel.items())])
    (out / "facts.json").write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in (out / "work").glob("*.md"):
        f.unlink()
    for k, v in P.items():
        L = [f"# {k}", f"{v['kind']} · {v['commits']} commits · {v['sessions']} sessions · {v['subagents']} subagents · {v['prs']} merged PRs", ""]
        r = next((R.by_key[q] for q, i in ids.items() if i == k and q in R.by_key), None)
        own = calls_itself(r["dirs"][0]) if r else []
        if own:
            L += ["## What it calls itself (file: title | description)"] + own + [""]
        cs = [r for r in rows if r["project"] == k]
        if cs:
            L += ["## Commits (day, sha, subject, top folders)"]
            for r in cs:
                tops = list(dict.fromkeys("/".join(x.split("/")[:2]) for x in r["files"]))[:4]
                L.append(f"{r['day']} {r['sha'][:8]} {r['subject'][:140]}" + (f"  [{', '.join(tops)}]" if tops else ""))
        ss = [s for s in real if s["projects"][:1] == [k] and s["first"]]
        if ss:
            L += ["", "## Sessions (day, id, first request)"] + [f"{s['start'][:10]} {s['id']} {s['first']}" for s in ss]
        (out / "work" / f"{k}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    t = totals
    print(f"{facts['label']} {d0} to {d1} -> {out}")
    print(f"projects seen {len(P)} · commits {t['commits']} · merged PRs {t['prs']}" + (f" of {t['prs_opened']} opened" if t["prs_opened"] is not None else "") + f" · sessions {t['sessions']} · subagents {t['subagents']} · models {len(models)}")
    print("not counted:", json.dumps(facts["not_counted"], ensure_ascii=False))
    for n in notes:
        print("note:", n)
    for k, v in found.items():
        print(f"restored: {k}: {v['commits']} original commits found in a pull request ({', '.join(v['found_at'])}), counted instead of the squash {', '.join(v['instead_of'])}")
    for k, why in sorted(look.items(), key=lambda x: (x[0] not in squashed, -P.get(x[0], dict(commits=0))["commits"]))[:15]:
        print(f"look again: {k}: " + "; ".join(why))


if __name__ == "__main__":
    main()
