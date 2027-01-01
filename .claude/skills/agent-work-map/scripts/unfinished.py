#!/usr/bin/env python3
"""List every unfinished topic with what git knows about it, so that each one can be read again in its repository.

  unfinished.py DIR

Needs facts.json and map.json (collect.py, build.py). Writes DIR/unfinished/<project>.md and changes nothing else.
What to do with the lists, and the format of DIR/progress.json, is in references/progress.md.
"""
import argparse, collections as C, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from collect import git


def remote_branches(dirs, refs):
    """Branches the remote has, as {name: (folder, ref)}, and the name of its main branch."""
    found, main = {}, None
    for d in [refs] * bool(refs) + list(dirs):
        for line in (git(d, "for-each-ref", "--format=%(refname) %(symref)", "refs/remotes") or "").splitlines():
            ref, _, sym = line.partition(" ")
            m = re.match(r"refs/remotes/([^/]+)/(.+)$", ref)
            if m and m[2] == "HEAD":
                main = main or sym.split("/", 3)[-1]
            elif m and m[1] == "origin":
                found.setdefault(m[2], (d, ref))
    return found, main or next((b for b in ("main", "master") if b in found), None)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    D = Path(ap.parse_args().dir)
    F, M = (json.loads((D / f).read_text(encoding="utf-8")) for f in ("facts.json", "map.json"))
    out = D / "unfinished"
    out.mkdir(exist_ok=True)
    for f in out.glob("*.md"):
        f.unlink()
    by = {(c["project"], c["sha"]): c for c in F["commits"]}
    total, hidden = 0, 0
    for n in M["nodes"]:
        todo = [t for t in n["topics"] if not t["done"]]
        if n["hidden"]:                               # nothing about these goes on the page
            hidden += len(todo)
            continue
        if not todo:
            continue
        total += len(todo)
        p = F["projects"][n["id"]]
        dirs, refs = p.get("dirs") or [], p.get("refs")
        branches, main_b = remote_branches(dirs, refs)
        home = next((d for d in dirs), None)
        inmain, where = set(), C.defaultdict(list)
        if home:
            d, ref = branches.get(main_b, (home, "HEAD"))
            inmain = {x[:12] for x in (git(d, "rev-list", ref) or "").split()}
            seen = set()
            for d in [refs] * bool(refs) + dirs:
                for r in (git(d, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes", "refs/pull") or "").split():
                    label = re.sub(r"^refs/(heads|remotes/origin)/", "", r).replace("refs/pull/", "pull request #").replace("/head", "")
                    if label in seen or label in ("HEAD", main_b):
                        continue
                    seen.add(label)
                    for x in (git(d, "rev-list", r, "--not", ref if d == branches.get(main_b, (home,))[0] else "--remotes=origin/" + str(main_b)) or "").split():
                        where[x[:12]].append(label)
        L = [f"# {n['id']}", "", f"Repository: {', '.join(dirs) or 'not on this computer'}" + (f" (pull requests: {refs})" if refs else ""), f"Remote: {p['url'] or 'none'}. Main branch: {main_b or 'unknown'}.", ""]
        for t in todo:
            cs = [by[n["id"], x] for x in t["shas"] if (n["id"], x) in by]
            L += [f"## {t['name']}", "", f"- marked unfinished because: {t['evidence']}", f"- {t['commits']} commits, {t['sessions']} sessions, {t['first']} to {t['last']}"]
            if cs and home:
                at = C.Counter(b for c in cs for b in where[c["sha"]])
                L.append(f"- on the main branch: {sum(c['sha'] in inmain for c in cs)} of {len(cs)}" + ("; also on " + ", ".join(f"{b} ({k})" for b, k in at.most_common(6)) if at else ""))
            prs = C.Counter(c["pr"] for c in cs if c.get("pr"))
            if prs:
                L.append("- merged pull requests: " + ", ".join(f"#{k} ({v})" for k, v in prs.most_common(8)))
            L += ["- last commits:"] * bool(cs) + [f"  - {c['day']} {c['sha']} {c['subject'][:140]}" for c in cs[-6:]] + [""]
        (out / f"{n['id']}.md").write_text("\n".join(L), encoding="utf-8")
        print(f"{n['id']}: {len(todo)}")
    print(f"{total} unfinished topics in {len(list(out.glob('*.md')))} projects -> {out}" + (f" ({hidden} in hidden projects left out)" if hidden else ""))


if __name__ == "__main__":
    main()
