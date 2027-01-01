#!/usr/bin/env python3
"""Find Hugging Face models that fit this computer. Standard library only, JSON output.

  hf_find.py hardware
  hf_find.py search QUERY [--ram 16] [--vram 8] [--commercial]
  hf_find.py check OWNER/REPO [--ram 16] [--unified]
  hf_find.py spaces QUERY
"""
import argparse
import ctypes
import functools
import json
import os
import platform
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HUB = "https://huggingface.co"
MANIFEST_TYPE = "application/vnd.docker.distribution.manifest.v2+json"
UNCENSORED_RE = re.compile(r"abliterat|uncensored|heretic", re.IGNORECASE)
GIB = 1024 ** 3

PERMISSIVE = {"apache-2.0", "mit", "bsd-2-clause", "bsd-3-clause", "cc0-1.0",
              "cc-by-4.0", "cc-by-sa-4.0", "unlicense", "isc", "zlib"}
# Higher is stricter. The stricter of repo and base-model license wins.
LICENSE_RANK = {"permissive": 0, "conditional": 1, "unknown": 2, "noncommercial": 3}

# Quantisations from best quality to smallest. Full precision is left out on
# purpose: it costs far more memory than Q8_0 for no visible gain in chat use.
QUANT_ORDER = ["Q8_0", "Q6_K", "Q5_K_M", "Q5_K_S", "Q5_0", "Q4_K_M", "Q4_K_S",
               "IQ4_XS", "Q4_0", "Q3_K_L", "Q3_K_M", "IQ3_M", "Q3_K_S", "Q2_K"]
SPEED = {"gpu": 0, "split": 1, "cpu": 1, "unknown": 2}
QUANT_RE = re.compile(
    r"(?:^|[-._])((?:UD-)?(?:I?Q\d(?:_[A-Z0-9]+)*|TQ\d(?:_[A-Z0-9]+)*|BF16|F16|F32))(?=$|[-.])",
    re.IGNORECASE)
SHARD_RE = re.compile(r"-(\d{5})-of-(\d{5})$")

OLLAMA_TASKS = {None, "text-generation", "image-text-to-text",
                "feature-extraction", "sentence-similarity"}


class HubError(Exception):
    pass


def fetch(path, params=None, accept="application/json"):
    """GET from the Hub. Returns (status, body). Waits and retries when rate limited."""
    url = HUB + path
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    req = urllib.request.Request(url, headers={"User-Agent": "hf-model-finder", "Accept": accept})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 2:
                return e.code, e.read()
            wait = e.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 60) if wait.isdigit() else 10 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            raise HubError(f"cannot reach huggingface.co: {getattr(e, 'reason', e)}") from e


def get_json(path, params=None):
    status, body = fetch("/api" + path, params)
    if status != 200:
        hint = {429: " (rate limited, wait a few minutes)",
                401: " (no such public model: check the name, or it is private)",
                404: " (not found)"}.get(status, "")
        raise HubError(f"HTTP {status}{hint} from {path}")
    return json.loads(body)


# ---------- hardware ----------

def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def total_ram_gb():
    system = platform.system()
    if system == "Windows":
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (n, ctypes.c_ulonglong) for n in
                ("total", "avail", "total_page", "avail_page", "total_virt", "avail_virt", "avail_ext")]
        stat = MemoryStatus()
        stat.length = ctypes.sizeof(stat)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return round(stat.total / GIB, 1)
    if system == "Darwin":
        out = _run(["sysctl", "-n", "hw.memsize"]).strip()
        return round(int(out) / GIB, 1) if out.isdigit() else None
    try:
        with open("/proc/meminfo", encoding="ascii") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) * 1024 / GIB, 1)
    except OSError:
        pass
    return None


def detect_hardware():
    unified = platform.system() == "Darwin" and platform.machine() == "arm64"
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
    gpus = []
    for line in out.splitlines():
        name, _, mib = line.rpartition(",")
        if mib.strip().isdigit():
            gpus.append({"name": name.strip(), "vram_gb": round(int(mib) / 1024, 1)})
    hw = {
        "os": f"{platform.system()} {platform.machine()}",
        "ram_gb": total_ram_gb(),
        "vram_gb": round(sum(g["vram_gb"] for g in gpus), 1),
        "gpus": gpus,
        "unified_memory": unified,
        "cloud_session": os.environ.get("CLAUDE_CODE_REMOTE") == "true",
    }
    if hw["cloud_session"]:
        hw["warning"] = "This is a cloud container, NOT the user's computer. Ask the user for their specs."
    elif not gpus and not unified:
        hw["warning"] = "No NVIDIA GPU found. AMD and Intel GPUs are not detected: ask the user."
    return hw


def resolve_hardware(args):
    """Specs typed by the user describe their machine, so nothing is mixed in from this one."""
    if args.ram is None and args.vram is None:
        hw = detect_hardware()
        hw["source"] = "detected"
        if args.unified:
            hw["unified_memory"] = True
        return hw
    return {"ram_gb": args.ram, "vram_gb": args.vram or 0, "unified_memory": args.unified,
            "source": "user"}


def memory_needed_gb(size_bytes):
    """Weights plus a short context and runtime overhead. An estimate, not a guarantee."""
    size = size_bytes / GIB
    return round(size + max(1.0, size * 0.15), 1)


def fit(need, hw):
    """gpu: fast. split: partly on the CPU, slower. cpu: no usable GPU, slower. no: too big."""
    ram, vram = hw.get("ram_gb"), hw.get("vram_gb") or 0
    if hw.get("unified_memory"):
        if not ram:
            return "unknown"
        return "gpu" if need <= ram * 0.7 else "no"   # macOS keeps the rest for itself
    if vram and need <= vram:
        return "gpu"
    if not ram:
        return "unknown"
    spare_ram = max(ram - 4, ram * 0.5)               # leave room for the OS
    if vram:
        return "split" if need <= vram + spare_ram else "no"
    return "cpu" if need <= spare_ram else "no"


# ---------- model files ----------

def is_helper(path):
    """Draft heads (MTP, dflash), vision projectors and imatrix data are not the model itself."""
    *folders, base = path.lower().split("/")
    return "mtp" in folders or base.startswith(("mtp-", "dflash-")) \
        or "mmproj" in base or "imatrix" in base


def parse_gguf(siblings, total_params=None):
    """Group a repo's .gguf files by quantisation, adding up split files."""
    groups = {}
    for s in siblings or []:
        name = s.get("rfilename", "")
        base = name.rsplit("/", 1)[-1]
        if not base.lower().endswith(".gguf") or is_helper(name):
            continue
        stem = base[:-5]
        shard = SHARD_RE.search(stem)
        if shard:
            stem = stem[:shard.start()]
        found = QUANT_RE.findall(stem)
        quant = found[-1].upper() if found else None
        g = groups.setdefault(quant or stem, {"quant": quant, "size": 0, "files": 0,
                                             "split": False, "size_known": True})
        size = s.get("size") or (s.get("lfs") or {}).get("size")
        if size:
            g["size"] += size
        else:
            g["size_known"] = False
        g["files"] += 1
        g["split"] = g["split"] or bool(shard)
    # Under ~1.2 bits per parameter cannot be a whole model: an unrecognised helper file.
    floor = (total_params or 0) * 0.15
    return [g for g in groups.values() if not g["size_known"] or g["size"] >= floor]


def quant_rank(quant):
    q = (quant or "").upper().replace("UD-", "")
    for i, known in enumerate(QUANT_ORDER):
        if q == known:
            return i
    return len(QUANT_ORDER)


def describe(group, hw):
    out = {"quant": group["quant"], "files": group["files"], "split": group["split"]}
    if group["size_known"]:
        out["size_gb"] = round(group["size"] / GIB, 1)
        out["need_gb"] = memory_needed_gb(group["size"])
        out["fit"] = fit(out["need_gb"], hw)
    else:
        out["fit"] = "unknown"
    return out


def candidates(groups, hw):
    """Choices that run, best first. Single files lead because Ollama cannot pull split ones."""
    fitting = [d for d in (describe(g, hw) for g in groups
                           if g["quant"] and quant_rank(g["quant"]) < len(QUANT_ORDER))
               if d["fit"] in ("gpu", "split", "cpu")]
    target = quant_rank("Q4_K_M")

    def order(d):
        speed = ("gpu", "split", "cpu").index(d["fit"])
        # On the GPU take the best quality. When slow anyway, a bigger file only makes it slower.
        quality = quant_rank(d["quant"]) if d["fit"] == "gpu" else abs(quant_rank(d["quant"]) - target)
        return d["split"], speed, quality, d["need_gb"]

    return sorted(fitting, key=order)


def check_pull(repo_id, quant):
    """Ask the endpoint Ollama itself pulls from. Returns (verified, download_bytes, error)."""
    status, body = fetch(f"/v2/{urllib.parse.quote(repo_id)}/manifests/{quant}", accept=MANIFEST_TYPE)
    try:
        data = json.loads(body)
    except ValueError:
        data = {}
    if status == 200:
        size = sum(x.get("size", 0) for x in data.get("layers", [])
                   if x.get("mediaType", "").endswith((".model", ".projector")))
        return True, size, None
    if status == 429 or status >= 500:
        return None, None, f"could not check (HTTP {status})"
    return False, None, data.get("error") or f"HTTP {status}"


def recommend(repo_id, groups, hw, task):
    """Pick a quantisation and its one-line Ollama command, checked against the Hub."""
    choices = candidates(groups, hw)
    out = {"recommended": choices[0] if choices else None, "command": None}
    if task not in OLLAMA_TASKS:
        out["no_command_reason"] = f"Ollama does not run {task} models"
        return out
    verb = "pull" if task in ("feature-extraction", "sentence-similarity") else "run"
    reason = "no quantisation that fits"
    best = None                       # (_, choice, verified): the first of the fastest wins
    for choice in choices[:5]:
        if choice["split"]:
            reason = "weights are split into several files, which the one-line Ollama pull rejects"
            break
        expected = choice["fit"]
        verified, size, error = check_pull(repo_id, choice["quant"])
        if verified is False:
            reason = error
            continue
        if size:                      # exact download, including any vision projector
            need = memory_needed_gb(size)
            choice = dict(choice, download_gb=round(size / GIB, 1), need_gb=need, fit=fit(need, hw))
            if choice["fit"] == "no":
                reason = "too big once the vision files are included"
                continue
        if best is None or SPEED[choice["fit"]] < SPEED[best[1]["fit"]]:
            best = expected, choice, bool(verified)
        if choice["fit"] == expected or not verified:
            break                     # otherwise try a smaller one that stays on the GPU
    if best:
        _, choice, verified = best
        choice["low_quality"] = quant_rank(choice["quant"]) > quant_rank("Q4_0")
        out.update(recommended=choice, command=f"ollama {verb} hf.co/{repo_id}:{choice['quant']}",
                   command_verified=verified)
    else:
        out["no_command_reason"] = reason
    return out


# ---------- licence ----------

def license_of(info):
    card = info.get("cardData") or {}
    lic = card.get("license")
    if isinstance(lic, list):
        lic = lic[0] if lic else None
    if not lic:
        lic = next((t[8:] for t in info.get("tags") or [] if t.startswith("license:")), None)
    name = card.get("license_name")
    if not lic:
        kind = "unknown"
    elif "-nc" in lic.lower() or "non-commercial" in (name or "").lower() \
            or "research" in (name or "").lower():
        kind = "noncommercial"
    elif lic.lower() in PERMISSIVE:
        kind = "permissive"
    else:
        kind = "conditional"                            # llama, gemma, openrail, "other"...
    return {"id": lic, "name": name, "kind": kind}


def base_model_of(info):
    base = (info.get("cardData") or {}).get("base_model")
    if isinstance(base, list):
        base = base[0] if base else None
    return base if isinstance(base, str) and "/" in base else None


@functools.lru_cache(maxsize=None)
def base_info(model_id):
    """Many re-uploads share one original, so fetch each only once."""
    return get_json("/models/" + urllib.parse.quote(model_id))


def licence_report(info):
    """Re-uploaded quantisations often omit or relabel the licence, so check the original too."""
    own = license_of(info)
    report = {"repo": own, "kind": own["kind"]}
    base = base_model_of(info)
    if not base or base == info.get("id"):
        return report
    try:
        original = license_of(base_info(base))
    except HubError as e:
        report["base"] = {"model": base, "error": str(e)}
        return report
    report["base"] = dict(original, model=base)
    known = [x["kind"] for x in (own, original) if x["kind"] != "unknown"]
    report["kind"] = max(known, key=LICENSE_RANK.get) if known else "unknown"
    return report


# ---------- commands ----------

def load_repo(repo_id):
    info = get_json("/models/" + urllib.parse.quote(repo_id), {"blobs": "true"})
    total = (info.get("gguf") or {}).get("total")
    groups = sorted(parse_gguf(info.get("siblings"), total),
                    key=lambda g: (quant_rank(g["quant"]), g["size"]))
    return info, groups


def summary(info):
    repo_id = info["id"]
    return {
        "id": repo_id,
        "url": f"{HUB}/{repo_id}",
        "task": info.get("pipeline_tag"),
        "downloads_30d": info.get("downloads"),
        "likes": info.get("likes"),
        "updated": (info.get("lastModified") or "")[:10],
        "gated": bool(info.get("gated")),
        "safety_removed": bool(UNCENSORED_RE.search(repo_id)),
        "license": licence_report(info),
    }


def cmd_search(args):
    hw = resolve_hardware(args)
    # Ask for extra hits so that hidden ones do not use up the scan.
    params = {"search": args.query, "sort": args.sort, "limit": args.scan * 2}
    if not args.any_format:
        params["filter"] = "gguf"
    if args.task:
        params["pipeline_tag"] = args.task
    hits = get_json("/models", params)
    ready, manual = [], []
    skipped = {"too_big_or_no_gguf": 0, "licence": 0, "safety_removed": 0, "error": 0}
    errors = []
    scanned = 0
    for hit in hits:
        if len(ready) >= args.limit or scanned >= args.scan:
            break
        if UNCENSORED_RE.search(hit["id"]) and not args.include_uncensored:
            skipped["safety_removed"] += 1
            continue
        scanned += 1
        try:
            info, groups = load_repo(hit["id"])
            if not args.any_format and not candidates(groups, hw):
                skipped["too_big_or_no_gguf"] += 1
                continue
            result = summary(info)
            if args.commercial and result["license"]["kind"] not in ("permissive", "conditional"):
                skipped["licence"] += 1
                continue
            if args.any_format:
                ready.append(result)
                continue
            result.update(recommend(info["id"], groups, hw, info.get("pipeline_tag")))
        except HubError as e:
            skipped["error"] += 1
            errors.append(str(e))
            continue
        (ready if result["command"] else manual).append(result)
    # Heavily compressed last, then full speed first; otherwise the Hub's ordering is kept.
    def rank(r):
        rec = r.get("recommended") or {}
        return rec.get("low_quality", False), SPEED.get(rec.get("fit"), 0)

    ready.sort(key=rank)
    out = {"query": args.query, "hardware": hw, "found": len(hits), "skipped": skipped,
           "results": ready, "no_one_line_install": manual[:3]}
    if errors:
        out["errors"] = errors[:3]
    return out


def cmd_check(args):
    hw = resolve_hardware(args)
    repo = re.sub(r"^(https?://)?(huggingface\.co|hf\.co)/", "", args.repo).strip("/")
    info, groups = load_repo(repo)
    result = summary(info)
    result.update(recommend(info["id"], groups, hw, info.get("pipeline_tag")))
    result.update(hardware=hw, all_quants=[describe(g, hw) for g in groups])
    return result


def cmd_spaces(args):
    hits = get_json("/spaces", {"search": args.query, "sort": "likes", "limit": args.limit * 3})
    hits = [s for s in hits if not UNCENSORED_RE.search(s["id"])][:args.limit]
    return {"query": args.query, "results": [
        {"id": s["id"], "likes": s.get("likes"), "url": "https://huggingface.co/spaces/" + s["id"]}
        for s in hits]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("hardware")
    hw_args = argparse.ArgumentParser(add_help=False)
    hw_args.add_argument("--ram", type=float, help="system (or Mac unified) memory in GB")
    hw_args.add_argument("--vram", type=float, help="graphics memory in GB, 0 if none")
    hw_args.add_argument("--unified", action="store_true", help="Apple Silicon")
    s = sub.add_parser("search", parents=[hw_args])
    s.add_argument("query", help="part of a model name, e.g. 'qwen' or 'whisper'")
    s.add_argument("--task", help="pipeline tag, e.g. text-generation")
    s.add_argument("--sort", default="downloads", choices=["downloads", "likes", "trendingScore", "lastModified"])
    s.add_argument("--limit", type=int, default=5, help="results to show")
    s.add_argument("--scan", type=int, default=15, help="repos to look through")
    s.add_argument("--commercial", action="store_true", help="drop non-commercial and unlicensed")
    s.add_argument("--include-uncensored", action="store_true",
                   help="include models with safety training removed")
    s.add_argument("--any-format", action="store_true", help="include non-GGUF models (no size advice)")
    c = sub.add_parser("check", parents=[hw_args])
    c.add_argument("repo")
    p = sub.add_parser("spaces")
    p.add_argument("query")
    p.add_argument("--limit", type=int, default=8)
    args = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        out = {"hardware": lambda a: detect_hardware(), "search": cmd_search,
               "check": cmd_check, "spaces": cmd_spaces}[args.cmd](args)
    except HubError as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
