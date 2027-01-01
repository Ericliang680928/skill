#!/usr/bin/env python3
"""Check topics.json against facts.json, then write map.json (for draw.py) and copy.txt (text to post).

  build.py DIR [--lang zh|en] [--size-by commits|sessions]

DIR is the folder collect.py wrote. The format of DIR/topics.json is in references/topics.md.
"""
import argparse, collections as C, datetime as dt, fnmatch, json, re, sys
from pathlib import Path

ZH = dict(title="{y} 年，我使用 ", title_from="{a} 起，我使用 ", projects="個專案", topics="個主題", done="個主題完成", models="種模型", sub="次子代理派工", ses="個 session",
          com="個 commit", prs="個合併的 PR", asof="截止 {y} 年 {m} 月 {d} 日", hidden="未公開專案")
EN = dict(title="{y}, built with ", title_from="Since {a}, built with ", projects="projects", topics="topics", done="topics done", models="models", sub="subagent runs", ses="sessions",
          com="commits", prs="merged PRs", asof="As of {y}-{m:02d}-{d:02d}", hidden="Private project")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--lang", choices=["zh", "en"], default="zh")
    ap.add_argument("--size-by", choices=["commits", "sessions"])
    a = ap.parse_args()
    D = Path(a.dir)
    F = json.loads((D / "facts.json").read_text(encoding="utf-8"))
    try:
        T = json.loads((D / "topics.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"{D/'topics.json'} is missing. Write it first: references/topics.md")
    except ValueError as e:
        sys.exit(f"topics.json is not valid JSON: {e}")
    W = ZH if a.lang == "zh" else EN
    err, tell = [], []
    P, TP, skipped = F["projects"], T.get("projects", {}), T.get("skip", {})
    mode, ways = T.get("names", "product"), ("product", "repo", "both")
    if set(T) - {"names", "projects", "skip"}:
        err.append(f"unknown setting {', '.join(sorted(set(T) - {'names', 'projects', 'skip'}))} at the top. It takes names, projects and skip.")
    for k in list(TP) + list(skipped):
        if k not in P:
            err.append(f"{k}: no such project in facts.json")
    for k, p in P.items():
        if k not in TP and k not in skipped and (p["commits"] or p["kind"] == "repo"):
            err.append(f"{k}: {p['commits']} commits and {p['sessions']} sessions but no topics. Add topics, or put it under \"skip\" with the reason.")
    by, sby = C.defaultdict(list), C.defaultdict(list)
    for c in F["commits"]:
        by[c["project"]].append(c)
    for s in F["sessions"]:
        for k in s["projects"]:
            sby[k].append(s)
    nodes, loose, n_topics, n_done, sess_ids = [], {}, 0, 0, {}
    for k, t in TP.items():
        if k not in P:
            continue
        rows, taken, topics = by[k], {}, []
        known = {s["id"] for s in sby[k]}
        for i, q in enumerate(t.get("topics", [])):
            name = q.get("name", "").strip()
            if not name or not isinstance(q.get("done"), bool):
                err.append(f"{k}: topic {i + 1} needs a name and done true or false")
                continue
            if not str(q.get("evidence", "")).strip():
                err.append(f"{k} / {name}: say in \"evidence\" what shows it is done or not done")
            try:
                pats = [re.compile(x, re.I) for x in q.get("match", [])]
            except re.error as e:
                err.append(f"{k} / {name}: bad pattern in match: {e}")
                continue
            hit = []
            for x in q.get("shas", []):
                if not any(c["sha"].startswith(x[:12]) for c in rows):
                    err.append(f"{k} / {name}: commit {x} is not in this project's list")
            for c in rows:
                if c["sha"] in taken:
                    continue
                if any(c["sha"].startswith(x[:12]) for x in q.get("shas", [])) or any(p.search(c["subject"]) for p in pats) or any(fnmatch.fnmatch(f, g) for g in q.get("paths", []) for f in c["files"]):
                    taken[c["sha"]] = name
                    hit.append(c)
            ss = [x for x in q.get("sessions", []) if x in known]
            for x in set(q.get("sessions", [])) - known:
                err.append(f"{k} / {name}: session {x} is not in this project's list")
            if not hit and not ss:
                err.append(f"{k} / {name}: matches no commit and no session")
            days = sorted([c["day"] for c in hit] + [s["start"][:10] for s in sby[k] if s["id"] in ss and s["start"]])
            topics.append(dict(name=name, done=q["done"], commits=len(hit), sessions=len(ss), evidence=str(q.get("evidence", "")).strip(), first=days[0] if days else None, last=days[-1] if days else None, shas=[c["sha"] for c in hit]))
        names = C.Counter(x["name"] for x in topics)
        err += [f"{k}: two topics are called {n}" for n, c in names.items() if c > 1]
        if not topics:
            err.append(f"{k}: no topics")
        if len(rows) > len(taken):
            loose[k] = len(rows) - len(taken)
        n_topics += len(topics)
        n_done += sum(x["done"] for x in topics)
        takes = ("name", "name_from", "names", "group", "topics", "hide", "alias")
        if set(t) - set(takes):
            err.append(f"{k}: unknown setting {', '.join(sorted(set(t) - set(takes)))}. A project takes {', '.join(takes)}.")
        repo, product, way = P[k]["name"], str(t.get("name") or "").strip(), t.get("names", mode)
        if way not in ways:
            err.append(f"{k}: names is {way!r}. It takes {', '.join(ways)}.")
        if t.get("hide"):
            name, own, way = t.get("alias") or W["hidden"], "", "hidden"
        else:
            if way in ("product", "both") and not product:
                err.append(f"{k}: needs \"name\", what the project or product is called")
            if product and not str(t.get("name_from") or "").strip():
                err.append(f"{k}: say in \"name_from\" where the name {product} stands, or \"description\" if you wrote it yourself")
            name = product if way == "product" else repo
            own = product if way == "both" and product.casefold() != repo.casefold() else ""
        nodes.append(dict(id=k, name=name, own=own, way=way, hidden=bool(t.get("hide")), source=t.get("name_from") or "", group=t.get("group") or "", commits=P[k]["commits"], sessions=P[k]["sessions"], subagents=P[k]["subagents"], models=P[k]["models"], topics=topics))
    twice = C.defaultdict(list)
    for n in nodes:
        if n["way"] == "product" and n["name"]:
            twice[n["name"].replace("|", "").casefold()].append(n["id"])
    err += [f"{' and '.join(v)} have the same name. Tell them apart, for example by website and app." for v in twice.values() if len(v) > 1]
    if err:
        print("\n".join("fix: " + e for e in err))
        sys.exit(1)
    if not nodes:
        sys.exit("Nothing to draw: topics.json has no projects.")
    shown = {n["id"] for n in nodes}
    tot, cov = F["totals"], F["coverage"]
    linked = sum(n["sessions"] for n in nodes)
    size = a.size_by or ("commits" if tot["commits"] and tot["commits"] * 4 >= linked else "sessions")
    y, m, d = map(int, F["until"].split("-"))
    s0 = F["since"]
    title = W["title"].format(y=y) if s0 == f"{y}-01-01" else W["title_from"].format(a=s0)
    part = set(cov.get("partial", []))
    pairs = [("projects", len(nodes)), ("topics", n_topics), ("done", n_done), ("models", len(tot["models"] or [])), ("sub", tot["subagents"]), ("ses", tot["sessions"]), ("com", tot["commits"]), ("prs", tot["prs"])]
    star = {"sub": "subagents" in part, "ses": "sessions" in part}
    pairs = [dict(key=k, n=v, label=W[k], partial=star.get(k, False)) for k, v in pairs if v]
    asof = W["asof"].format(y=y, m=m, d=d)
    note = ""
    if part and cov.get("records_from"):
        note = f"* {cov['records_from']} 以前的紀錄不完整" if a.lang == "zh" else f"* records before {cov['records_from']} are incomplete"
    day = [c["day"] for c in F["commits"]]
    M = dict(lang=a.lang, label=F["label"], since=F["since"], until=F["until"], title=title, asof=asof, note=note, size_by=size, pairs=pairs, nodes=nodes,
             relations=[r for r in F["relations"] if r["a"] in shown and r["b"] in shown],
             sessions=[dict(projects=[p for p in s["projects"] if p in shown], models=s["models"]) for s in F["sessions"] if s["src"] != "orphan"], subagents=tot["subagents"])
    (D / "map.json").write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding="utf-8")

    # the text to post
    f = lambda v: f"{v:,}"
    ms = tot["models"] or []
    oth = F["not_counted"]["signed_by_other_agents"]
    months = C.Counter(x[:7] for x in day)
    ds = sorted({dt.date.fromisoformat(x) for x in day})
    run = best = 1 if ds else 0
    for p, q in zip(ds, ds[1:]):
        run = run + 1 if (q - p).days == 1 else 1
        best = max(best, run)
    scripted = sum(bool(s["scripted"]) for s in F["sessions"])
    signed, opened, whole = tot.get("commits_signed"), tot.get("prs_opened"), s0 == f"{y}-01-01"
    brand = F["label"] + " " if F["agent"] == "claude" else ""   # other agents can run models of several makers
    L = [title + F["label"], ""]
    if a.lang == "zh":
        L += [f"{f(len(nodes))} 個專案", f"{f(n_topics)} 個主題，完成 {f(n_done)} 個"]
        L += [f"{len(ms)} 種 {brand}模型" if brand else f"{len(ms)} 種模型"] if ms else []
        L += [f"{f(tot['subagents'])} 次子代理派工"] if tot["subagents"] else []
        L += [f"{f(tot['sessions'])} 個 session" + (f"，其中 {f(scripted)} 個是自動執行" if scripted else "")] if tot["sessions"] else []
        L += [f"{f(tot['commits'])} 個 commit" + ("" if signed is None else f"，全部有 {F['label']} 署名" if signed == tot["commits"] else f"，其中 {f(signed)} 個有 {F['label']} 署名")] if tot["commits"] else []
        L += [f"{f(tot['prs'])} 個合併的 PR" + (f"，{'全年' if whole else '這段期間'}開了 {f(opened)} 個" if opened and opened > tot["prs"] else "")] if tot["prs"] else []
        L += [f"{len(ds)} 天有 commit，最長連續 {best} 天"] if ds else []
        if len(months) > 1:
            k, v = months.most_common(1)[0]
            L.append(f"{int(k[5:])} 月最忙，一個月 {f(v)} 個 commit")
        L += ["", f"* session 和子代理在 {cov['records_from']} 以前的紀錄不完整，實際更多"] if note else []
        L += ["", asof]
    else:
        L += [f"{f(len(nodes))} projects", f"{f(n_topics)} topics, {f(n_done)} done"]
        L += [f"{len(ms)} {brand}models"] if ms else []
        L += [f"{f(tot['subagents'])} subagent runs"] if tot["subagents"] else []
        L += [f"{f(tot['sessions'])} sessions" + (f", {f(scripted)} of them scripted" if scripted else "")] if tot["sessions"] else []
        L += [f"{f(tot['commits'])} commits" + ("" if signed is None else f", all signed by {F['label']}" if signed == tot["commits"] else f", {f(signed)} of them signed by {F['label']}")] if tot["commits"] else []
        L += [f"{f(tot['prs'])} merged PRs" + (f", {f(opened)} opened" if opened and opened > tot["prs"] else "")] if tot["prs"] else []
        L += [f"{len(ds)} days with commits, longest streak {best}"] if ds else []
        if len(months) > 1:
            k, v = months.most_common(1)[0]
            L.append(f"Busiest month: {dt.date.fromisoformat(k + '-01'):%B}, {f(v)} commits")
        L += ["", f"* Session and subagent records before {cov['records_from']} are incomplete, so the real numbers are higher"] if note else []
        L += ["", asof]
    (D / "copy.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("\n--- for you, not for the post ---")
    print(f"circle size: {size}")
    if ms:
        print("models: " + ", ".join(ms))
    if tot["prs"] and opened is None:
        print("how many pull requests were opened is not known: collect with --github or --fetch-refs to add it")
    left = F["not_counted"]["user_commits_without_agent_evidence"]
    if left:
        print(f"the user's commits that show no agent, not counted: {left:,}")
    if loose:
        print("commits in no topic (fine for small upkeep, look again when it is a large share): " + ", ".join(f"{k} {n}/{len(by[k])}" for k, n in sorted(loose.items(), key=lambda x: -x[1])))
    try:
        again = json.loads((D / "recount.json").read_text(encoding="utf-8"))
        off = 0
        for k, v in again.items():
            v = v if isinstance(v, dict) else dict(commits=v)
            if k in P and v.get("commits") is not None and v["commits"] != P[k]["commits"]:
                off += 1
                print(f"recount differs: {k}: {P[k]['commits']} here, {v['commits']} in the recount. {v.get('why', '')}")
        print(f"counted a second time: {len(again)} projects" + (f". NOT FINAL: {off} differ" if off else ", all the same"))
    except FileNotFoundError:
        print("NOT FINAL: nobody has counted a second time yet (step 5)")
    except (ValueError, AttributeError) as e:
        print(f"recount.json can't be read: {e}")
    for k, v in F.get("squashed_history", {}).items():
        print(f"smaller than the work: {k}: earlier history is squashed into {v['first_commit']} ({v['files']} files, {v['lines']:,} lines) and its commits "
              + ("were not found. Say so, don't estimate." if v["pull_requests_searched"] else "have not been looked for in its pull requests (collect.py --fetch-refs)."))
    if oth:
        print("signed by other agents, not counted: " + ", ".join(f"{k} {v}" for k, v in oth.items()))
    if skipped:
        print("left out: " + ", ".join(f"{k} ({v})" for k, v in skipped.items()))
    print("\nnames on the picture, for the user to check before you draw:")
    for n in nodes:
        shown_as = " + ".join(x.replace("|", "") for x in (n["name"], n["own"]) if x)
        where = dict(repo="repository name", hidden="hidden").get(n["way"]) or ("your own description, ask" if n["source"].strip().lower() == "description" else n["source"])
        plain = lambda x: re.sub(r"[\W_]+", "", x).casefold()
        if n["way"] == "product" and plain(n["name"]) == plain(P[n["id"]]["name"]):
            where += "; the same as the repository's name, so check that the product has no other"
        print(f"  {n['id']}: {shown_as}  ({where})")


if __name__ == "__main__":
    main()
