#!/usr/bin/env python3
"""Minimal ComfyUI HTTP API client for arch-render (stdlib only).

Commands: check | nodes KEYWORD [--detail] | models FOLDER | upload FILE |
          run TEMPLATE RENDERS.json --image NAME [--set k=v ...] [--only 1,3] [--wait] [--dry-run] |
          collect [jobs.json]
Template placeholders like {{prompt}} are filled from each render entry, then from --set / --image.
A value that is exactly "{{key}}" keeps the native type (int/float).
"""
import argparse, json, mimetypes, os, re, sys, time, uuid
import urllib.request, urllib.parse, urllib.error


def req(url, data=None, headers=None, method=None):
    r = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} from {url}: {e.read().decode(errors='replace')[:2000]}")
    except urllib.error.URLError as e:
        sys.exit(f"Cannot reach {url}: {e.reason}")


def get_json(base, path):
    return json.loads(req(base + path))


def cmd_check(a):
    s = get_json(a.base, "/system_stats")
    print(json.dumps(s.get("system", s), indent=2, ensure_ascii=False))


def cmd_nodes(a):
    info = get_json(a.base, "/object_info")
    if a.detail:
        n = info.get(a.keyword)
        if not n:
            sys.exit(f"No node class '{a.keyword}'")
        print(json.dumps(n, indent=2, ensure_ascii=False))
        return
    kw = a.keyword.lower()
    hits = [k for k, v in info.items()
            if kw in k.lower() or kw in (v.get("display_name") or "").lower()
            or kw in (v.get("category") or "").lower()]
    for k in sorted(hits):
        v = info[k]
        print(f"{k}\t{v.get('display_name', '')}\t[{v.get('category', '')}]")
    if not hits:
        print("(no match)")


def cmd_models(a):
    """List model files in a folder (checkpoints, controlnet, loras, vae, ...)."""
    names = get_json(a.base, "/models/" + urllib.parse.quote(a.folder))
    print("\n".join(names) if names else "(none)")


def cmd_upload(a):
    path = a.file
    boundary = uuid.uuid4().hex
    ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    body = b""
    for k, v in (("type", "input"), ("overwrite", "true")):
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    body += (f'--{boundary}\r\nContent-Disposition: form-data; name="image"; '
             f'filename="{os.path.basename(path)}"\r\nContent-Type: {ctype}\r\n\r\n').encode()
    with open(path, "rb") as fh:
        body += fh.read() + f"\r\n--{boundary}--\r\n".encode()
    out = json.loads(req(a.base + "/upload/image", body,
                         {"Content-Type": f"multipart/form-data; boundary={boundary}"}))
    print(f"{out['subfolder']}/{out['name']}" if out.get("subfolder") else out["name"])


PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def subst(obj, vals):
    if isinstance(obj, dict):
        return {k: subst(v, vals) for k, v in obj.items()}
    if isinstance(obj, list):
        return [subst(v, vals) for v in obj]
    if isinstance(obj, str):
        m = PLACEHOLDER.fullmatch(obj)
        if m and m.group(1) in vals:
            return vals[m.group(1)]
        return PLACEHOLDER.sub(lambda m: str(vals[m.group(1)]) if m.group(1) in vals else m.group(0), obj)
    return obj


def queue(base, wf, client_id):
    r = json.loads(req(base + "/prompt",
                       json.dumps({"prompt": wf, "client_id": client_id}).encode(),
                       {"Content-Type": "application/json"}))
    if r.get("node_errors"):
        sys.exit("Node errors: " + json.dumps(r["node_errors"], indent=2, ensure_ascii=False))
    return r["prompt_id"]


class JobError(Exception):
    pass


def wait(base, pid, poll=3, timeout=3600):
    t0 = time.time()
    while time.time() - t0 < timeout:
        h = get_json(base, f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            if st.get("status_str") == "error":
                msgs = [m for m in st.get("messages", []) if m[0] == "execution_error"]
                raise JobError(f"Job {pid} failed: {json.dumps(msgs, ensure_ascii=False)[:2000]}")
            return h[pid]
        time.sleep(poll)
    raise JobError(f"Timeout waiting for {pid}")


def download_outputs(base, hist, outdir, tag):
    os.makedirs(outdir, exist_ok=True)
    saved = []
    for node_out in hist.get("outputs", {}).values():
        for key in ("images", "videos", "gifs"):
            for f in node_out.get(key, []):
                if f.get("type") == "temp":  # previews, not final outputs
                    continue
                q = urllib.parse.urlencode({"filename": f["filename"],
                                            "subfolder": f.get("subfolder", ""),
                                            "type": f.get("type", "output")})
                dst = os.path.join(outdir, f"{tag}_{os.path.basename(f['filename'])}")
                with open(dst, "wb") as fh:
                    fh.write(req(base + "/view?" + q))
                saved.append(dst)
    return saved


def parse_sets(pairs):
    vals = {}
    for p in pairs or []:
        if "=" not in p:
            sys.exit(f"--set expects key=value, got {p!r}")
        k, v = p.split("=", 1)
        for cast in (int, float):
            try:
                v = cast(v)
                break
            except ValueError:
                pass
        vals[k] = v
    return vals


def tag_of(r):
    return f"{r['index']:02d}"


def cmd_run(a):
    with open(a.template, encoding="utf-8") as fh:
        tpl = json.load(fh)
    with open(a.renders, encoding="utf-8") as fh:
        plan = json.load(fh)
    only = {int(x) for x in a.only.split(",")} if a.only else None
    base_vals = parse_sets(a.set)
    if a.image:
        base_vals["image"] = a.image
    cid = uuid.uuid4().hex
    jobs = []
    for r in plan["renders"]:
        if only and r["index"] not in only:
            continue
        vals = {**base_vals, **{k: v for k, v in r.items() if k not in ("index", "name")}}
        wf = subst(tpl, vals)
        left = set(PLACEHOLDER.findall(json.dumps(wf)))
        if left:
            sys.exit(f"Unresolved placeholders for render {r['index']}: {sorted(left)} "
                     f"(add them to renders.json or pass --set key=value)")
        if a.dry_run:
            print(f"--- render {r['index']} ({r.get('name')}) ---\n{json.dumps(wf, indent=2, ensure_ascii=False)}")
            continue
        pid = queue(a.base, wf, cid)
        print(f"render {r['index']} {r.get('name', '')}: queued {pid}", flush=True)
        jobs.append((r, pid, vals))
    if a.dry_run:
        return
    with open(a.jobs, "w") as fh:  # lets `collect` resume if this process dies
        json.dump([{"index": r["index"], "name": r.get("name", "render"), "prompt_id": pid}
                   for r, pid, _ in jobs], fh)
    if not a.wait:
        print(f"Queued {len(jobs)} jobs; fetch later with: collect {a.jobs}")
        return
    failed = []
    for r, pid, vals in jobs:
        for attempt in (0, 1):
            try:
                files = download_outputs(a.base, wait(a.base, pid), a.out, tag_of(r))
                print(f"render {r['index']}: done -> {files}", flush=True)
                break
            except JobError as e:
                print(f"render {r['index']}: {e}", file=sys.stderr, flush=True)
                if attempt or not a.retry:
                    failed.append(r["index"])
                    break
                vals["seed"] = int(vals.get("seed", 0)) + 1000  # retry once with a fresh seed
                pid = queue(a.base, subst(tpl, vals), cid)
                print(f"render {r['index']}: retry queued {pid}", flush=True)
    if failed:
        sys.exit(f"Failed renders: {failed}. Re-run with --only {','.join(map(str, failed))}")


def cmd_collect(a):
    failed = []
    with open(a.jobs) as fh:
        jobs = json.load(fh)
    for j in jobs:
        try:
            files = download_outputs(a.base, wait(a.base, j["prompt_id"]), a.out, tag_of(j))
            print(f"render {j['index']}: done -> {files}", flush=True)
        except JobError as e:
            print(f"render {j['index']}: {e}", file=sys.stderr)
            failed.append(j["index"])
    if failed:
        sys.exit(f"Failed renders: {failed}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--url", required=True, help="ComfyUI base URL, e.g. http://127.0.0.1:8188")
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check").set_defaults(f=cmd_check)
    n = sp.add_parser("nodes"); n.add_argument("keyword")
    n.add_argument("--detail", action="store_true", help="treat keyword as exact class name")
    n.set_defaults(f=cmd_nodes)
    m = sp.add_parser("models"); m.add_argument("folder", help="checkpoints, controlnet, loras, vae, ...")
    m.set_defaults(f=cmd_models)
    u = sp.add_parser("upload"); u.add_argument("file"); u.set_defaults(f=cmd_upload)
    r = sp.add_parser("run"); r.add_argument("template"); r.add_argument("renders")
    r.add_argument("--image", help="uploaded source image name (fills {{image}})")
    r.add_argument("--set", action="append", help="extra placeholder value, e.g. ckpt=sdxl.safetensors")
    r.add_argument("--only", help="comma list of render indexes")
    r.add_argument("--wait", action="store_true")
    r.add_argument("--out", default="renders")
    r.add_argument("--jobs", default="jobs.json")
    r.add_argument("--dry-run", action="store_true", help="print filled workflows, queue nothing")
    r.add_argument("--no-retry", dest="retry", action="store_false", help="don't retry failed renders")
    r.set_defaults(f=cmd_run)
    c = sp.add_parser("collect", help="wait for + download jobs listed in jobs.json")
    c.add_argument("jobs", nargs="?", default="jobs.json"); c.add_argument("--out", default="renders")
    c.set_defaults(f=cmd_collect)
    a = p.parse_args()
    a.base = a.url.rstrip("/")
    a.f(a)


if __name__ == "__main__":
    main()
