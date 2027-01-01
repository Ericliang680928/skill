#!/usr/bin/env python3
"""Make the interactive 3D page: one HTML file that opens in any browser, offline, with everything inside.

  draw3d.py DIR [--online] [--draft]

Needs facts.json, map.json (collect.py, build.py) and progress.json (references/progress.md). Writes DIR/<agent>-work-map-3d.html.
--online asks the remotes and GitHub about links that git can't confirm. --draft goes on without records for unfinished topics.
"""
import argparse, collections as C, datetime as dt, json, math, random, re, subprocess, sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect import git
from draw import TXT, hand_over, layout, model_bars
from unfinished import remote_branches

ASSETS = Path(__file__).resolve().parent.parent / "assets" / "map3d"
STATES = ("unmerged", "wip", "blocked", "ongoing", "retired", "done", "unknown")
FIELDS = {"state", "far", "block", "next", "next_src", "steps_left", "src", "links", "replaced_by", "read_first", "branch", "stale"}
LONG = dict(zh=dict(far=70, block=50, next=60, replaced_by=40, label=20), en=dict(far=180, block=130, next=150, replaced_by=90, label=45))
DEPTH = 975                                           # from the first day (back) to the last (front)


class Repo:
    """What one project's remote is known to have, and the addresses of it."""

    def __init__(self, p, prs, online):
        self.dirs, self.refs, self.online, self.known = p.get("dirs") or [], p.get("refs"), online, set(prs)
        self.url = "https://" + p["url"] if p.get("url") and p["kind"] != "folder" else None
        host = (p.get("url") or "").split("/")[0]
        self.kind = "github" if host == "github.com" else "gitlab" if "gitlab" in host else None
        self.site = dict(github="GitHub", gitlab="GitLab").get(self.kind, host)
        self.branches, self.main = remote_branches(self.dirs, self.refs)
        self.pushed = set()
        for d in [self.refs] * bool(self.refs) + self.dirs:
            self.pushed |= {x[:12] for x in (git(d, "rev-list", "--all" if d == self.refs else "--remotes") or "").split()}
        for line in (git(self.refs, "for-each-ref", "--format=%(refname)", "refs/pull") or "").split() if self.refs else []:
            self.known.add(int(re.search(r"(\d+)/head$", line)[1]))
        self.live = None
        if online and self.dirs and self.url:
            got = git(self.dirs[0], "ls-remote", "--heads", "origin", timeout=60)
            self.live = None if got is None else {x.split("refs/heads/", 1)[1] for x in got.splitlines() if "refs/heads/" in x}

    def has_branch(self, b):
        return b in self.live if self.live is not None else b in self.branches

    def link(self, kind, v):
        """The address, or None with the reason why it can't be confirmed."""
        if not self.url or not self.kind:
            return None, "no GitHub or GitLab remote"
        mid = "" if self.kind == "github" else "/-"
        if kind in ("pr", "issue"):
            try:
                v = int(v)
            except (TypeError, ValueError):
                return None, "not a number"
            path = f"/{'pull' if kind == 'pr' else 'issues'}/{v}" if self.kind == "github" else f"/-/{'merge_requests' if kind == 'pr' else 'issues'}/{v}"
            if kind == "pr" and v in self.known:
                return self.url + path, None
            if self.online and self.kind == "github":
                try:
                    r = subprocess.run(["gh", "api", f"repos/{self.url.split('/', 3)[3]}/{'pulls' if kind == 'pr' else 'issues'}/{v}", "--jq", ".number"], capture_output=True, text=True, timeout=30)
                    if r.stdout.strip() == str(v):
                        return self.url + path, None
                except (OSError, subprocess.TimeoutExpired):
                    pass
                return None, "GitHub doesn't confirm it"
            return None, "git doesn't know the number, try --online"
        v = str(v)
        if kind == "commit":
            full = v if v[:12] in self.pushed else next((x for x in self.pushed if len(v) >= 7 and x.startswith(v[:12])), None)
            return (f"{self.url}{mid}/commit/{full}", None) if full else (None, "not on the remote")
        if kind == "branch":
            return (f"{self.url}{mid}/tree/{quote(v)}", None) if self.has_branch(v) else (None, "no such branch on the remote")
        if kind == "file" and ":" in v:
            b, f = v.split(":", 1)
            if not self.has_branch(b):
                return None, "no such branch on the remote"
            d, ref = self.branches.get(b, (None, None))
            return (f"{self.url}{mid}/blob/{quote(b)}/{quote(f)}", None) if d and (git(d, "ls-tree", ref, "--", f) or "").strip() else (None, "no such file on that branch")
        return None, "unknown kind of link"


def check(k, name, r, lang):
    """What is wrong with one record of progress.json."""
    bad, say = [], lambda m: bad.append(f"{k} / {name}: {m}")
    if set(r) - FIELDS:
        say(f"unknown field {', '.join(sorted(set(r) - FIELDS))}")
    st = r.get("state")
    if st not in STATES:
        say(f"state is {st!r}. It takes {', '.join(STATES)}")
    if st == "done":
        say("is done after all. Set done to true in topics.json with that evidence, then run build.py and draw.py again")
    if not str(r.get("far") or "").strip():
        say('needs "far", how far it got')
    if st == "blocked" and not r.get("block"):
        say('is blocked, so it needs "block"')
    if r.get("next") and r.get("next_src") not in ("doc", "inferred"):
        say("next_src takes doc or inferred")
    if r.get("steps_left") not in (None, 1, 2, 3):
        say("steps_left takes 1, 2, 3 or null")
    for f, n in LONG[lang].items():
        if f != "label" and len(str(r.get(f) or "")) > n:
            say(f"{f} has {len(r[f])} characters, the page has room for {n}")
    return bad


def pack(R, rs, front):
    """Balls inside a sphere of radius R. The unfinished ones sit on the near side."""
    n = len(rs)
    o, Q = list(range(n)), []
    random.shuffle(o)
    for i, r in enumerate(rs):
        lim, a, u = max(0, R - r - R * .05), o[i] * 2.399963, 1 - 2 * (o[i] + .5) / n
        if front[i]:
            u = random.uniform(-.75, .75)
        q, rho = math.sqrt(max(0, 1 - u * u)), lim * (.92 if front[i] else .45 + .5 * random.random())
        z = q * math.sin(a)
        Q.append([rho * q * math.cos(a), rho * u, rho * (abs(z) * .9 + .1 if front[i] else z), r])
    mv = 0
    for _ in range(400 if n < 90 else 160):
        mv = 0
        for i, A in enumerate(Q):
            for B in Q[i + 1:]:
                dx, dy, dz, m = B[0] - A[0], B[1] - A[1], B[2] - A[2], A[3] + B[3] + R * .012
                if abs(dx) < m and abs(dy) < m and abs(dz) < m:
                    d = math.sqrt(dx * dx + dy * dy + dz * dz) or .01
                    if d < m:
                        s, w = (m - d) / d, B[3] ** 2 / (A[3] ** 2 + B[3] ** 2)
                        for j, e in enumerate((dx, dy, dz)):
                            A[j] -= e * s * w
                            B[j] += e * s * (1 - w)
                        mv = max(mv, m - d)
        for i, A in enumerate(Q):
            if front[i] and A[2] < R * .12:
                A[2] += (R * .2 - A[2]) * .3
            d, lim = math.sqrt(A[0] ** 2 + A[1] ** 2 + A[2] ** 2), max(0, R * .965 - A[3])
            if d > lim and d > 0:
                mv = max(mv, d - lim)
                for j in range(3):
                    A[j] *= lim / d
        if mv < R * .004:
            break
    return Q, mv


def marks(d0, d1, lang):
    """Lines on the floor: months, or weeks for a short period."""
    days = (d1 - d0).days
    if days < 62:
        return [[i, f"{x.month}/{x.day}"] for i in range(0, days + 1, 7) for x in [d0 + dt.timedelta(days=i)]]
    out, x = [], d0.replace(day=1)
    step = 1 if days < 430 else 3 if days < 1200 else 12
    while x <= d1:
        if x >= d0 and (x.month - 1) % step == 0:
            year = f"{x.year} " if d0.year != d1.year and (x.month == 1 or not out) else ""
            out.append([(x - d0).days, year + (f"{x.month} 月" if lang == "zh" else f"{x:%b}")])
        x = (x + dt.timedelta(days=32)).replace(day=1)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--online", action="store_true")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    D = Path(a.dir).resolve()
    F, M = (json.loads((D / f).read_text(encoding="utf-8")) for f in ("facts.json", "map.json"))
    lang, size = M["lang"], M["size_by"]
    try:
        G = json.loads((D / "progress.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        if not a.draft:
            sys.exit(f"{D / 'progress.json'} is missing. Read the unfinished topics again first: unfinished.py, references/progress.md")
        G = {}
    except ValueError as e:
        sys.exit(f"progress.json is not valid JSON: {e}")
    d0, d1 = dt.date.fromisoformat(M["since"]), dt.date.fromisoformat(M["until"])
    end = max(1, (d1 - d0).days)
    dn = lambda s: min(end, max(0, (dt.date.fromisoformat(s) - d0).days))
    try:
        checked = str(dt.date.fromisoformat(G.get("checked") or str(dt.date.today())))
    except (TypeError, ValueError):
        sys.exit('fix: "checked" in progress.json is a date like 2026-11-30')
    rec, err, dropped, draft = G.get("projects", {}), [], [], 0
    shown = {n["id"]: n for n in M["nodes"]}
    for k, v in rec.items():
        if k not in shown:
            err.append(f"{k}: no such project on the map")
            continue
        names = {t["name"]: t for t in shown[k]["topics"]}
        for t, r in v.items():
            if t not in names:
                err.append(f"{k} / {t}: no such topic in topics.json")
            elif names[t]["done"]:
                dropped.append(f"{k} / {t}: already done in topics.json, its record isn't used")
            else:
                err += check(k, t, r, lang)
    for n in M["nodes"]:
        for t in n["topics"]:
            if not t["done"] and not n["hidden"] and t["name"] not in rec.get(n["id"], {}):
                draft += 1
                if not a.draft:
                    err.append(f"{n['id']} / {t['name']}: unfinished, and progress.json has no record of it")
    if err:
        print("\n".join("fix: " + e for e in err))
        sys.exit(1)

    # x and y as on the square picture, depth is the last day worked on
    random.seed(7)
    N = [dict(n, w=max(1, n[size])) for n in M["nodes"]]
    I, dots, _ = layout(N, M, (52, 1500, 284, 1650) if M["subagents"] else None)
    random.seed(2026)
    zs, X, Y = DEPTH / end, lambda x: round(x - 930, 1), lambda y: round(975 - y, 1)
    commits = {(c["project"], c["sha"]): c for c in F["commits"]}
    P, T, at, links = [], [], {}, C.Counter()
    for n in sorted(N, key=lambda n: -n["r"]):
        k, q, hid = len(P), F["projects"][n["id"]], n["hidden"]
        at[n["id"]] = k
        prs = {c["pr"] for c in F["commits"] if c["project"] == n["id"] and c.get("pr")}
        R = Repo(dict(q, url=None) if hid else q, prs, a.online)
        days = sorted(x for t in n["topics"] for x in (t["first"], t["last"]) if x) or [M["until"]]
        first, last = min(q["first"] or days[0], days[0]), max(q["last"] or days[-1], days[-1])
        name = n["name"].replace("|", "")
        P.append(dict(id=f"p{k + 1}" if hid else n["id"], n=name, o=n["own"].replace("|", ""), d="" if hid or name == q["name"] or n["own"] else q["name"], u=R.url if R.kind else None, h=R.site,
                      x=X(n["x"]), y=Y(n["y"]), z=round(-(end - dn(last)) * zs, 1), r=round(n["r"], 1), c=q["commits"], pr=q["prs"], s=q["sessions"], sub=q["subagents"], f=dn(first), l=dn(last), hid=int(hid)))
        ts, one = n["topics"], len(n["topics"]) == 1
        ws = [max(1, t[size]) for t in ts]
        if one:
            Q = [[0, 0, 0, n["r"]]]
        else:
            unit = n["r"] / math.sqrt(max(n["w"], sum(ws) * .75)) * .92
            rs, state = [max(n["r"] * .035, unit * math.sqrt(w)) for w in ws], random.getstate()
            front = [not t["done"] and rec.get(n["id"], {}).get(t["name"], {}).get("state") != "retired" for t in ts]
            while True:
                random.setstate(state)
                Q, mv = pack(n["r"], rs, front)
                if mv < n["r"] * .02 or max(rs) < n["r"] * .08:
                    break
                rs = [x * .94 for x in rs]
        for j, (t, b) in enumerate(zip(ts, Q)):
            r = {} if t["done"] or hid else rec.get(n["id"], {}).get(t["name"], {})
            L, seen = [], set()

            def add(kind, v, label, ask=True):
                u, why = R.link(kind, v)
                links["confirmed" if u else "left out"] += ask
                if not u:
                    if ask:
                        dropped.append(f"{n['id']} / {t['name']}: link {kind} {v} left out ({why})")
                elif u not in seen and len(L) < 3:
                    seen.add(u)
                    L.append([label, u])
            for x in r.get("links") or []:
                lab, v = str(x.get("label") or "")[:LONG[lang]["label"]], x.get("v")
                if x.get("t") in ("pr", "issue") and str(v) not in lab:
                    lab = f"{'PR' if x['t'] == 'pr' else 'issue'} #{v} {lab}".strip()
                add(x.get("t"), v, lab or str(v))
            cs = [commits[n["id"], x] for x in t["shas"] if (n["id"], x) in commits]
            if t["done"] and not hid:
                for x, _ in C.Counter(c["pr"] for c in cs if c.get("pr")).most_common(2):
                    add("pr", x, f"PR #{x}", False)
            if cs and not hid and not any("/commit/" in x[1] for x in L):
                add("commit", cs[-1]["sha"], "最後一筆 commit" if lang == "zh" else "Last commit", False)
            f, l = dn(t["first"] or first), dn(t["last"] or last)
            it = dict(p=k, id=f"{k + 1}-{j + 1}", n=("未公開的工作" if lang == "zh" else "Private work") + f" {j + 1}" if hid else t["name"], c=t["commits"], s=t["sessions"], f=f, l=l, d=int(t["done"]),
                      x=round(b[0], 1), y=round(b[1], 1), z=round(b[2], 1), r=round(b[3], 2), ev=None if hid else t["evidence"], L=L)
            if not t["done"]:
                it.update(st=r.get("state", "unknown"), far=r.get("far"), bl=r.get("block"), nx=r.get("next"), ns=r.get("next_src") if r.get("next") else None, lf=r.get("steps_left"), rb=r.get("replaced_by"),
                          br=r.get("branch"), rf=(r.get("read_first") or [])[:3], old=int(bool(r.get("stale"))), raw=int(not r and not hid))
            T.append({x: y for x, y in it.items() if y not in (None, [], "") and not (x in ("old", "raw", "s") and not y)})
    bars = [dict(n=m, c=sum(c.values()), to=[[at[p], v] for p, v in c.items() if p in at]) for m, c in model_bars(M, N, TXT[lang])]
    rel = lambda t: [[at[r["a"]], at[r["b"]], r["n"]] for r in M["relations"] if r["type"] == t]
    spots = []
    for x, y, _, ps in dots:
        z = sum(P[at[p]]["z"] for p in ps) / len(ps) if ps else -random.random() * DEPTH
        spots.append([round(x - 930), round(975 - y), round(z), len(ps)])
    data = dict(lang=lang, title=M["title"].strip(), agent=M["label"], since=str(d0), end=end, zs=round(zs, 4), size=size, checked=checked, asof=M["asof"], note=M["note"], marks=marks(d0, d1, lang), projects=P, items=T,
                models=bars, ties=rel("session"), mentions=rel("mention"), dots=spots, subagents=M["subagents"], sessions=len(M["sessions"]))
    done = sum(x["d"] for x in T)
    want = {p["key"]: p["n"] for p in M["pairs"]}
    if (len(P), len(T), done) != (want["projects"], want["topics"], want.get("done", 0)):
        sys.exit(f"The page would show other numbers than the picture: {(len(P), len(T), done)} against {want}")

    read = lambda f: (ASSETS / f).read_text(encoding="utf-8")
    parts = dict(TITLE=("我的 AI 工作 3D 全景：" if lang == "zh" else "My AI work in 3D: ") + M["label"], LANG="zh-Hant-TW" if lang == "zh" else "en", STYLE=read("style.css"), DATA=json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
                 THREE=read("three.bundle.js"), SCENE=read("scene.js"), UI=read("ui.js"))
    page = re.sub(r"%%([A-Z]+)%%", lambda m: parts[m[1]], read("index.html"))
    out = D / f"{M['label'].lower().replace(' ', '-')}-work-map-3d.html"
    out.write_text(page, encoding="utf-8")
    st = C.Counter(x["st"] for x in T if not x["d"])
    print(f"wrote {out} ({out.stat().st_size // 1024} KB, opens by double-click, needs no network)")
    print(f"{len(P)} projects, {len(T)} topics, {done} done. The other {len(T) - done}: " + (", ".join(f"{k} {v}" for k, v in st.most_common()) or "none"))
    print(f"links from progress.json: {links['confirmed']} confirmed, {links['left out']} left out")
    if draft:
        print(f"DRAFT: {draft} unfinished topics have not been read again")
    for x in dropped:
        print("note:", x)
    bare = [p["n"] for p in P if not p["u"] and not p["hid"]]
    if bare:
        print("no link, because there is no GitHub or GitLab remote: " + ", ".join(bare))
    print("PRIVATE: unlike the picture, this page holds topic names, blockers, next steps, branch names and links of every project that isn't hidden. Tell the user before they share it.")
    near, stuck = sum(x.get("lf") == 1 for x in T), st["blocked"]
    print(f"open: {sum(st.values()) - st['retired']}, blocked: {stuck}, one step from done: {near}, replaced: {st['retired']}, waiting for the user's word: {st['unknown']}")
    pic = D / f"{M['label'].lower().replace(' ', '-')}-work-map.png"
    hand_over(D, pic if pic.exists() else pic.with_suffix(".svg"), out)


if __name__ == "__main__":
    main()
