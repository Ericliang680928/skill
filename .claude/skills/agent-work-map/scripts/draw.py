#!/usr/bin/env python3
"""Draw DIR/map.json as one square picture: DIR/<agent>-work-map.svg and .png (3000 x 3000).

  draw.py DIR [--svg-only] [--px 3000]
"""
import argparse, collections as C, itertools, json, math, os, random, re, shutil, struct, subprocess, sys, tempfile, time, zlib
from html import escape
from pathlib import Path

Q = 1860
INK, MUT, VIO, SLATE, DONE, OPEN, GRN, RED, TIE, MEN, DOT = "#16202b", "#5b6775", "#3d3a8c", "#55677c", "#1f5fe0", "#e0a000", "#0a8a55", "#c8472f", "#26313d", "#8d99a6", "#6d7f95"
COL = dict(projects=VIO, topics=DONE, done=DONE, models=GRN, sub=RED, ses=SLATE, com=GRN, prs=GRN)
TXT = dict(
    zh=dict(big=dict(commits="圓越大，commit 越多", sessions="圓越大，session 越多"), unit=dict(commits="個 commit", sessions="個 session"), none="沒寫型號", other="其他", box="派出的子代理", box2="有紀錄的次數",
            lg=["專案", "完成的主題", "未完成", "session", dict(commits="模型寫的 commit", sessions="模型參與的 session"), "子代理", "同一個 session", "互相提到"], per="（1 點 {n} 個）"),
    en=dict(big=dict(commits="Bigger circle, more commits", sessions="Bigger circle, more sessions"), unit=dict(commits="commits", sessions="sessions"), none="model not named", other="Other", box="Subagents sent", box2="recorded runs",
            lg=["project", "topic done", "not done", "session", dict(commits="commits by model", sessions="sessions by model"), "subagents", "same session", "mention"], per=" (1 dot = {n})"))
f = lambda v: f"{v:.1f}"
wd = lambda t, z: sum(z if ord(c) > 0x2E80 else z * .3 if c in ",. il|" else z * .87 if c in "mwMW" else z * .58 for c in t)


def text(x, y, s, z, anchor="start", w=400, fill=INK, halo=False):
    h = f' stroke="#fff" stroke-width="{z * .32:.1f}" stroke-linejoin="round" paint-order="stroke"' if halo else ""
    return f'<text x="{f(x)}" y="{f(y)}" font-size="{z:.1f}" font-weight="{w}" text-anchor="{anchor}" fill="{fill}"{h}>{escape(s)}</text>'


def wrap(name, k):
    """The name on k lines: cut at "|" if it has one, else after a hyphen, underscore, slash or space, or between Chinese characters. None when that doesn't work."""
    if "|" in name:
        ls = name.split("|")
        return ls if len(ls) == k else None
    parts = re.findall(r"[^-_/ \u2e80-\uffef]*[-_/ ]|[\u2e80-\uffef][、，。：；！？）」』】》]*[-_/ ]?|[^-_/ \u2e80-\uffef]+", name)
    if k == 1:
        return [name]
    if k > len(parts) or len(parts) > 24:
        return None
    # a cut between two Chinese characters may split a word: only in a run of 8 or more, and only when nothing better fits
    zh, mid = "".join("c" if re.match(r"[\u2e80-\uffef]", x) else " " for x in parts), {}
    for m in re.finditer(r"c+", zh):
        for i in range(m.start() + 1, m.end()):
            if len(parts[i - 1]) == 1:
                mid[i] = m.end() - m.start() >= 8
    best = None
    for cut in itertools.combinations(range(1, len(parts)), k - 1):
        if not all(mid.get(i, True) for i in cut):
            continue
        ls = ["".join(parts[i:j]).strip() for i, j in zip((0, *cut), (*cut, len(parts)))]
        if not all(ls):
            continue
        w = max(wd(x, 1) for x in ls) + sum(len(x) == 1 for x in ls) + 2.5 * sum(i in mid for i in cut)
        if best is None or w < best[0]:
            best = (w, ls)
    return best and best[1]


def own_lines(own):
    """The second name under the repository's, on one or two lines."""
    return [x for k in (1, 2, 3) for x in [wrap(own, k)] if x and (k < 3 or "|" in own)] if own else [[]]


def pack(R, rs, box):
    """Topic circles inside one project circle, clear of the label in the middle."""
    lw, lh = box
    P = [[R * math.sqrt((i + .5) / len(rs)) * .9 * math.cos(i * 2.39996), R * math.sqrt((i + .5) / len(rs)) * .9 * math.sin(i * 2.39996), r] for i, r in enumerate(rs)]
    mv = 0
    for _ in range(500):
        mv = 0
        for i, a in enumerate(P):
            for b in P[i + 1:]:
                dx, dy = b[0] - a[0], b[1] - a[1]
                m = a[2] + b[2] + .9
                if abs(dx) < m and abs(dy) < m:
                    d = math.hypot(dx, dy) or .01
                    if d < m:
                        s, w = (m - d) / d, b[2] ** 2 / (a[2] ** 2 + b[2] ** 2)
                        a[0] -= dx * s * w; a[1] -= dy * s * w; b[0] += dx * s * (1 - w); b[1] += dy * s * (1 - w)
                        mv = max(mv, m - d)
        for a in P:
            if lw:
                ox, oy = lw / 2 + a[2] - abs(a[0]), lh / 2 + a[2] - abs(a[1])
                if ox > 0 and oy > 0:
                    mv = max(mv, min(ox, oy))
                    if oy < ox * 1.6:
                        a[1] += math.copysign(oy * .7, a[1] or 1)
                    else:
                        a[0] += math.copysign(ox * .7, a[0] or 1)
            d, lim = math.hypot(a[0], a[1]), R - a[2] - 1.6
            if d > lim:
                a[0] *= lim / d; a[1] *= lim / d
                mv = max(mv, d - lim)
        if mv < .15:
            break
    return P, mv


def layout(N, M, box):
    CX, CY, RX, RY = Q / 2, 975, 850, 640
    cap = 215 if len(N) > 7 else 300
    area = lambda k: sum((max(7, min(cap, k * math.sqrt(n["w"]))) + 16) ** 2 for n in N)
    a, b = .01, 400
    for _ in range(60):                               # the scale at which circles fill about a third of the map
        k = (a + b) / 2
        a, b = (k, b) if area(k) < .33 * RX * RY else (a, k)
    dots = [s["projects"] for s in M["sessions"]]
    per = max(1, math.ceil(len(dots) / 1000))
    dots = [d for i, d in enumerate(sorted(dots)) if i % per == 0]
    solo = C.Counter(d[0] for d in dots if len(d) == 1)
    for n in N:
        n["r"] = max(7, min(cap, k * math.sqrt(n["w"])))
        left, rings = solo[n["id"]], 0
        while left > 0:
            left -= int(2 * math.pi * (n["r"] + 9 + rings * 9) / 9.5)
            rings += 1
        n["R"], n["ring"] = n["r"] + (rings * 9 + 6 if rings else 5), solo[n["id"]]
    groups = C.defaultdict(float)
    for n in N:
        n["g"] = n["group"] or n["id"]
        groups[n["g"]] += n["R"] ** 2
    tot, run, cen = sum(groups.values()), 0, {}
    for i, (g, w) in enumerate(sorted(groups.items(), key=lambda x: -x[1])):
        q = 0 if len(groups) == 1 else .82 * math.sqrt((run + w / 2) / tot)
        cen[g] = (CX + RX * q * math.cos(i * 2.39996 + 2.6), CY + RY * q * math.sin(i * 2.39996 + 2.6))
        run += w
    for n in N:
        x, y = cen[n["g"]]
        n["x"], n["y"] = x + random.uniform(-50, 50), y + random.uniform(-50, 50)
    I = {n["id"]: n for n in N}
    steps = 700 if len(N) < 80 else 400
    for it in range(steps):
        al = .10 * (1 - it / steps) + .008
        for n in N:
            x, y = cen[n["g"]]
            n["x"] += (x - n["x"]) * al; n["y"] += (y - n["y"]) * al
        for _ in range(3):
            for i, p in enumerate(N):
                for q in N[i + 1:]:
                    dx, dy = q["x"] - p["x"], q["y"] - p["y"]
                    m = p["R"] + q["R"] + (16 if p["g"] == q["g"] else 38) + (22 if min(p["r"], q["r"]) < 44 else 0)
                    if abs(dx) < m and abs(dy) < m:
                        d = math.hypot(dx, dy) or .1
                        if d < m:
                            s, w = (m - d) / d, q["r"] ** 2 / (p["r"] ** 2 + q["r"] ** 2)
                            p["x"] -= dx * s * w; p["y"] -= dy * s * w; q["x"] += dx * s * (1 - w); q["y"] += dy * s * (1 - w)
            for n in N:
                ex, ey = (n["x"] - CX) / (RX - n["R"]), (n["y"] - CY) / (RY - n["R"])
                d = math.hypot(ex, ey)
                if d > 1:
                    n["x"], n["y"] = CX + (n["x"] - CX) / d, CY + (n["y"] - CY) / d
                if box:                               # keep clear of the subagent box
                    bx, by = box[2] + 40 + n["R"] - n["x"], n["y"] - (box[1] - 40 - n["R"])
                    if bx > 0 and by > 0:
                        if bx < by:
                            n["x"] += bx
                        else:
                            n["y"] -= by
    occ, D = [(n["x"], n["y"], n["r"] + 5) for n in N], []
    for n in N:
        left, j = n["ring"], 0
        while left > 0:
            rad = n["r"] + 9 + j * 9
            cap, o = min(left, int(2 * math.pi * rad / 9.5)), random.random() * 6.28
            for t in range(cap):
                D.append((n["x"] + rad * math.cos(o + t * 2 * math.pi / cap), n["y"] + rad * math.sin(o + t * 2 * math.pi / cap), "one"))
            left -= cap; j += 1
    occ += [(x, y, 4) for x, y, _ in D]
    grid = C.defaultdict(list)

    def put(o):
        for u in range(int((o[0] - o[2] - 14) // 40), int((o[0] + o[2] + 14) // 40) + 1):
            for v in range(int((o[1] - o[2] - 14) // 40), int((o[1] + o[2] + 14) // 40) + 1):
                grid[u, v].append(o)
    for o in occ:
        put(o)
    clear = lambda x, y, s: all(math.hypot(x - a, y - b) > r + s for a, b, r in grid[int(x // 40), int(y // 40)])
    D = [d + ([[n["id"]] for n in N for _ in range(n["ring"])][i],) for i, d in enumerate(D)]
    for d in dots:
        if len(d) == 1:
            continue
        for t in range(3000):
            if d:
                q = [I[p] for p in d]
                ws = [1 / (z["r"] + 20) for z in q]
                x = sum(z["x"] * w for z, w in zip(q, ws)) / sum(ws) + random.gauss(0, 1) * (4 + t * .05)
                y = sum(z["y"] * w for z, w in zip(q, ws)) / sum(ws) + random.gauss(0, 1) * (4 + t * .05)
            else:
                q, w = random.random() ** .5, random.random() * 2 * math.pi
                x, y = CX + q * RX * math.cos(w), CY + q * RY * math.sin(w)
                if box and x < box[2] + 12 and y > box[1] - 12:
                    continue
            if clear(x, y, 9 if t < 2000 else 2):
                D.append((x, y, "many" if d else "free", d))
                put((x, y, 4))
                break
    return I, D, per


def model_bars(M, N, L):
    """The models along the top with their commits (or sessions) per project, versions put together when there are too many."""
    size, by = M["size_by"], C.defaultdict(C.Counter)
    if size == "commits":
        for n in N:
            for m, c in n["models"].items():
                by[m][n["id"]] += c
    else:
        for s in M["sessions"]:
            for m in s["models"]:
                for p in s["projects"]:
                    by[m][p] += 1
    named = {m: c for m, c in by.items() if m and sum(c.values())}
    if len(named) > 6:                                # too many to label: put versions of one family together
        fam = C.defaultdict(C.Counter)
        for m, c in named.items():
            w, _, v = m.partition(" ")
            key = f"{w} {v.split('.')[0]}.x" if v[:1].isdigit() else m.split(".")[0] + ".x" if m.startswith("GPT-") else w
            fam[key].update(c)
        named = fam
        if len(named) > 6:
            top = sorted(named, key=lambda m: -sum(named[m].values()))
            rest = C.Counter()
            for m in top[5:]:
                rest.update(named[m])
            named = {**{m: named[m] for m in top[:5]}, L["other"]: rest}
    bars = sorted(named.items(), key=lambda x: (x[0] == L["other"], -sum(x[1].values())))
    if by.get("") and bars:
        bars.append((L["none"], by[""]))
    return bars


def draw(M):
    random.seed(7)
    L, size = TXT[M["lang"]], M["size_by"]
    N = [dict(n, w=max(1, n[size])) for n in M["nodes"]]
    box = (52, 1500, 284, 1650) if M["subagents"] else None
    I, dots, per = layout(N, M, box)
    A = []
    edge = lambda n, a, k=.9: (n["x"] + n["r"] * k * math.cos(a), n["y"] + n["r"] * k * math.sin(a))

    def curve(r, q, extra):
        a, b = I[r["a"]], I[r["b"]]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
        A.append(f'<path {extra} d="M{f(a["x"])} {f(a["y"])}Q{f((a["x"] + b["x"]) / 2 - dy * q)} {f((a["y"] + b["y"]) / 2 + dx * q)} {f(b["x"])} {f(b["y"])}"/>')
    men = [r for r in M["relations"] if r["type"] == "mention"]
    tie = [r for r in M["relations"] if r["type"] == "session"]
    A.append(f'<g fill="none" stroke="{MEN}" stroke-width="1.5" stroke-opacity=".5">')
    for r in men:
        curve(r, .12, "")
    A.append("</g>")

    bars = model_bars(M, N, L)
    top, bar_txt, lines = 200, [], 0
    if bars:
        total = sum(sum(c.values()) for _, c in bars)
        unit = max(1, round(total / 480))
        need = [max(wd(m, 22), wd(f"{sum(c.values()):,} {L['unit'][size]}", 18)) + 26 for m, c in bars]
        span = Q - 140
        room = max(0, span - sum(need))
        raw = [min(620, .55 * span * sum(c.values()) / total) for _, c in bars]
        ws = [max(24, r) for r in raw]
        slots = [max(n, w) for n, w in zip(need, ws)]
        if sum(slots) > span:
            k = room / max(1, sum(s - n for s, n in zip(slots, need)))
            slots = [n + (s - n) * k for s, n in zip(slots, need)]
            ws = [min(w, s) for w, s in zip(ws, slots)]
        gap = (span - sum(slots)) / max(1, len(bars) - 1) if len(bars) > 1 else 0
        x = 70 if len(bars) > 1 else (Q - slots[0]) / 2
        A.append(f'<g fill="none" stroke="{GRN}" stroke-width="1.25" stroke-opacity=".36">')
        for i, ((m, c), w, s) in enumerate(zip(bars, ws, slots)):
            last = i == len(bars) - 1 and len(bars) > 1
            bx = x + s - w if last else x
            ends = [p for p, v in c.items() if p in I for _ in range(math.ceil(v / unit))]
            ends.sort(key=lambda p: I[p]["x"] + random.uniform(-90, 90))
            for j, p in enumerate(ends):
                n = I[p]
                xs, an = bx + w * (j + .5) / len(ends), -math.pi / 2 + random.uniform(-1.1, 1.1)
                ex, ey = edge(n, an)
                d = ey - top
                A.append(f'<path d="M{f(xs)} {top}C{f(min(Q - 24, max(24, xs + (xs - bx - w / 2) * .8)))} {f(top + d * .5)} {f(ex + (ex - n["x"]) * 1.6)} {f(ey - d * .38)} {f(ex)} {f(ey)}"/>')
                lines += 1
            tx, anc = (x + s, "end") if last else (bx, "start")
            bar_txt.append(f'<rect x="{f(bx)}" y="{top - 26}" width="{f(w)}" height="26" fill="{GRN}"/>' + text(tx, top - 61, m, 22, anc, 700, INK, True)
                           + text(tx, top - 36, f"{sum(c.values()):,} {L['unit'][size]}", 18, anc, 400, MUT, True))
            x += s + gap
        A.append("</g>")
    if box:
        unit = max(1, round(M["subagents"] / 150))
        A.append(f'<g fill="none" stroke="{RED}" stroke-width="1.5" stroke-opacity=".4">')
        for n in sorted((n for n in N if n["subagents"]), key=lambda n: n["y"]):
            for _ in range(math.ceil(n["subagents"] / unit)):
                ys, a = box[1] + 12 + (box[3] - box[1] - 24) * random.random(), random.uniform(1.7, 3.4)
                ex, ey = edge(n, a)
                A.append(f'<path d="M{box[2]} {f(ys)}C{box[2] + 130} {f(ys)} {f(ex + math.cos(a) * 150)} {f(ey + math.sin(a) * 150 + 50)} {f(ex)} {f(ey)}"/>')
        A.append("</g>")
    A.append(f'<g fill="none" stroke="{TIE}" stroke-linecap="round" stroke-opacity=".78">')
    for r in tie:
        curve(r, -.16, f'stroke-width="{f(min(11, 2.2 + 1.6 * math.sqrt(r["n"] - 1)))}"')
    A.append("</g>")
    for x, y, k, _ in dots:
        A.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{dict(free=3, one=3.6, many=4.6)[k]}" fill="{dict(free="#a9b3be", one=DOT, many=TIE)[k]}"' + ("/>" if k == "free" else ' stroke="#fff"/>'))

    # projects with their topics inside
    col, inside = {True: DONE, False: OPEN}, set()
    for n in sorted(N, key=lambda n: -n["r"]):
        ts, R, x, y = sorted(n["topics"], key=lambda t: -t["commits"]), n["r"], n["x"], n["y"]
        one, lab = len(n["topics"]) == 1, None
        if R >= 44:
            for k in (1, 2, 3):
                for tail in own_lines(n["own"]):
                    head = wrap(n["name"], k)
                    if not head or len(head + tail) > 4:
                        continue
                    ls, wide = head + tail, R * (1.65 if one else 1.35)
                    z = min(34, R * .3, 1.5 * R / (len(ls) * 1.18), wide / max(wd(x, 1) for x in ls))
                    if z >= (16 if len(N) > 24 else 13) and (lab is None or z > lab["z"] + 2):
                        lab = dict(z=z, ls=ls, w=max(wd(x, z) for x in ls))
        A.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(R)}" fill="{col[ts[0]["done"]] if one else "#eef3fb"}" stroke="{"#fff" if one else "#b9c8e4"}" stroke-width="{2 if one else 1.4}"/>')
        if not one:
            box_ = (lab["w"] + 10, len(lab["ls"]) * lab["z"] * 1.18 + 6) if lab else (0, 0)
            ws = [max(1, t[size]) for t in ts]
            k = math.sqrt(.62 * max(R * R * .35, R * R - (box_[0] * box_[1]) / math.pi) / sum(ws))
            while True:
                rs = [max(1.6, min(R * .42, k * math.sqrt(w))) for w in ws]
                pos, mv = pack(R, rs, box_)
                if mv < .8 or k < .3:
                    break
                k *= .93
            A += [f'<circle cx="{x + a:.2f}" cy="{y + b:.2f}" r="{r:.2f}" fill="{col[t["done"]]}"/>' for (a, b, r), t in zip(pos, ts)]
        if lab:
            inside.add(n["id"])
            yy = y + lab["z"] * .36 - (len(lab["ls"]) - 1) * lab["z"] * .59
            c = "#fff" if one and ts[0]["done"] else "#1d1500" if one else INK
            A += [text(x, yy + i * lab["z"] * 1.18, s, lab["z"], "middle", 700, c) for i, s in enumerate(lab["ls"])]
    # names beside the circles: bold for large ones, small and grey for mid-size ones, none for the dots of a crowded map
    disks = [(n["x"] - n["r"], n["y"] - n["r"], n["x"] + n["r"], n["y"] + n["r"]) for n in N]
    if box:
        disks.append(box)
    placed, silent = [], []
    room = 48 if len(N) > 48 else len(N)
    for i, n in enumerate(sorted((n for n in N if n["id"] not in inside), key=lambda n: -n["r"])):
        if i >= room:
            silent.append(n["name"].replace("|", ""))
            continue
        r, crowded = n["r"], len(N) > 24
        own = [n["own"].replace("|", "")] if n["own"] else []
        sizes = [20] if crowded and r < 27 else ([23, 20] if crowded else [27 if r >= 30 else 24])
        pick = None
        for z in sizes:                               # a large circle falls back to small type before it goes unnamed
            best = None
            for k in (1, 2, 3):
                head = wrap(n["name"], k)
                if not head:
                    continue
                ls = head + own
                w, h = max(wd(x, z) for x in ls), (len(ls) - 1) * z * 1.12
                for R in (r + 5, r + 9, r + 15):
                    # ay: the first baseline, seen from the centre of the circle
                    for ax, ay, an in ((R, z * .35 - h / 2, "start"), (-R, z * .35 - h / 2, "end"), (0, R + z * .8, "middle"), (0, -R - z * .2 - h, "middle"), (R * .75, R * .75 + z * .4, "start"), (-R * .75, R * .75 + z * .4, "end"), (R * .75, -R * .75 - h, "start"), (-R * .75, -R * .75 - h, "end")):
                        x, y = n["x"] + ax, n["y"] + ay
                        x0 = x - (w if an == "end" else w / 2 if an == "middle" else 0)
                        b = (x0 - 2, y - z * .9, x0 + w + 2, y + h + z * .2)
                        over = sum(max(0, min(b[2], q[2]) - max(b[0], q[0])) * max(0, min(b[3], q[3]) - max(b[1], q[1])) * c for B, c in ((disks, 2), (placed, 4)) for q in B)
                        over += (R - r) * 2 + (k - 1) * z * 2 + (9999 if b[0] < 20 or b[2] > Q - 20 or b[3] > 1655 or b[1] < 215 else 0)
                        if best is None or over < best[0]:
                            best = (over, x, y, an, b, ls)
            if best[0] <= z * (14 if z > 20 or r >= 27 else 9):
                pick = best
                break
        if not pick:
            silent.append(n["name"].replace("|", ""))
            continue
        placed.append(pick[4])
        A += [text(pick[1], pick[2] + i * z * 1.12, x, z, pick[3], 600 if z > 20 else 400, INK if z > 20 else "#46535f", True) for i, x in enumerate(pick[5])]
    A += bar_txt
    if box:
        cx = (box[0] + box[2]) / 2
        A.append(f'<rect x="{box[0]}" y="{box[1]}" width="{box[2] - box[0]}" height="{box[3] - box[1]}" rx="8" fill="#fff5f2" stroke="{RED}" stroke-width="1.6"/>')
        A += [text(cx, box[1] + 44, L["box"], 21, "middle", 700), text(cx, box[1] + 88, f'{M["subagents"]:,}', 36, "middle", 700, RED), text(cx, box[1] + 120, L["box2"], 18, "middle", 400, MUT)]

    # title
    A.append(f'<text x="56" y="96" font-size="66" font-weight="700" fill="{INK}">{escape(M["title"].strip())}<tspan dx=".28em" fill="{GRN}">{escape(M["label"])}</tspan></text>')
    A.append(text(Q - 56, 62, L["big"][size], 25, "end", 400, MUT))
    if M["note"]:
        A.append(text(Q - 56, 96, M["note"], 25, "end", 400, MUT))
    # number + item pairs; each colour is the one the item has in the network
    y, KP = 1733, M["pairs"]
    ZN, ZL = 46, 28
    nw = lambda t: sum(ZN * (.29 if c == "," else .6) for c in t)
    while True:
        ws = [max(nw(f'{p["n"]:,}'), wd(p["label"] + ("*" if p["partial"] else ""), ZL)) for p in KP]
        gp = (Q - 112 - sum(ws)) / max(1, len(KP) - 1)
        if gp >= 30 or ZL < 18:
            break
        ZL -= 1
    gp = min(gp, 150)
    x = 56
    A.append(f'<path d="M56 {y - 58}H{Q - 56}" stroke="{INK}" stroke-width="2.5"/>')
    for i, (p, w) in enumerate(zip(KP, ws)):
        A += [text(x, y, f'{p["n"]:,}', ZN, "start", 700, COL[p["key"]]), text(x, y + 38, p["label"] + ("*" if p["partial"] else ""), ZL, "start", 500)]
        if i:
            A.append(f'<path d="M{f(x - gp / 2)} {y - 34}V{y + 42}" stroke="#d3dae1" stroke-width="1.6"/>')
        x += w + gp
    # legend: only what is on the picture
    y, x, g = 1829, 56, L["lg"]
    item = [("o", None, 12, g[0])]
    if any(t["done"] for n in N for t in n["topics"]):
        item.append(("c", DONE, 9, g[1]))
    if any(not t["done"] for n in N for t in n["topics"]):
        item.append(("c", OPEN, 9, g[2]))
    if dots:
        item.append(("c", DOT, 6, g[3] + (L["per"].format(n=per) if per > 1 else "")))
    if lines:
        item.append(("l", GRN, 3, g[4][size]))
    if box:
        item.append(("l", RED, 3, g[5]))
    if tie:
        item.append(("l", TIE, 6, g[6]))
    if men:
        item.append(("l", MEN, 3, g[7]))
    z = 23
    while sum((26 if k != "l" else 42) + wd(s, z) + 26 for k, *_, s in item) > Q - 112 - wd(M["asof"], 27) - 20 and z > 15:
        z -= 1
    for k, c, w, s in item:
        if k == "l":
            A.append(f'<path d="M{f(x)} {y - 8}h32" stroke="{c}" stroke-width="{w}"/>')
        else:
            A.append(f'<circle cx="{f(x + 10)}" cy="{y - 8}" r="{w}" ' + ('fill="#eef3fb" stroke="#8fa6d3" stroke-width="2"/>' if k == "o" else f'fill="{c}"/>'))
        x += 26 if k != "l" else 42
        A.append(text(x, y, s, z, "start", 400, MUT))
        x += wd(s, z) + 26
    A.append(text(Q - 56, y, M["asof"], 27, "end", 700))
    font = "'Noto Sans TC','Noto Sans CJK TC','PingFang TC','Microsoft JhengHei','Helvetica Neue',Arial,sans-serif"
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Q} {Q}" width="{Q}" height="{Q}" font-family="{font}"><rect width="100%" height="100%" fill="#fff"/>' + "\n".join(A) + "</svg>"
    return svg, silent


# ---------- PNG ----------
def crop(png, h):
    """Keep the first h rows of a PNG. Rows only depend on earlier rows, so nothing is redrawn."""
    b = png.read_bytes()
    w, H, depth, kind = struct.unpack(">IIBB", b[16:26])
    if b[:8] != b"\x89PNG\r\n\x1a\n" or b[28] or H <= h:
        return
    i, data, keep = 8, b"", []
    while i < len(b):
        n, t = struct.unpack(">I4s", b[i:i + 8])
        body = b[i + 8:i + 8 + n]
        if t == b"IDAT":
            data += body
        elif t not in (b"IHDR", b"IEND"):
            keep.append((t, body))
        i += 12 + n
    row = 1 + w * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[kind] * depth // 8
    out = b[:8]
    for t, body in [(b"IHDR", struct.pack(">II", w, h) + b[24:29])] + keep + [(b"IDAT", zlib.compress(zlib.decompress(data)[:row * h], 9)), (b"IEND", b"")]:
        out += struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body))
    png.write_bytes(out)


def browsers():
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "msedge", "brave-browser", "chrome"]
    found = [os.environ.get("CHROME_PATH")] + [shutil.which(n) for n in names]
    for base in ("/Applications", str(Path.home() / "Applications")):
        found += [f"{base}/{a}.app/Contents/MacOS/{a}" for a in ("Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser", "Google Chrome Canary")]
    for base in filter(None, map(os.environ.get, ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"))):
        found += [os.path.join(base, *p) for p in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe"))]
    return [x for x in dict.fromkeys(found) if x and os.path.exists(x)]


def png(svg, out, px):
    """Try what this computer already has. Returns the name of the tool that worked, or None and what went wrong."""
    tried = []
    ok = lambda: out.exists() and out.stat().st_size > 10000
    out.unlink(missing_ok=True)

    def run(cmd, name, wait=60):
        # Some browsers write the picture and then don't quit, so stop once the file has stopped growing.
        with tempfile.TemporaryFile() as log:
            try:
                p = subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL)
            except OSError as e:
                tried.append(f"{name}: {e.__class__.__name__}")
                return False
            end, size = time.time() + wait, -1
            while p.poll() is None and time.time() < end:
                time.sleep(.5)
                now = out.stat().st_size if out.exists() else 0
                if now > 10000 and now == size:
                    break
                size = now
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(5)
                except subprocess.TimeoutExpired:
                    p.kill()
            if not ok():
                log.seek(0)
                tried.append(f"{name}: {log.read().decode('utf-8', 'replace').strip()[-200:] or 'no picture'}")
        return ok()
    if shutil.which("rsvg-convert") and run(["rsvg-convert", "-w", str(px), str(svg), "-o", str(out)], "rsvg-convert"):
        return "rsvg-convert", tried
    if shutil.which("resvg") and run(["resvg", "-w", str(px), str(svg), str(out)], "resvg"):
        return "resvg", tried
    for b in browsers():
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as t:
            page = Path(t) / "map.html"
            body = svg.read_text(encoding="utf-8").replace(f'width="{Q}" height="{Q}"', f'width="{px}" height="{px}"', 1)
            page.write_text(f'<!doctype html><meta charset="utf-8"><style>html,body{{margin:0;background:#fff;overflow:hidden}}svg{{display:block}}</style>{body}', encoding="utf-8")
            cmd = [b, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--force-device-scale-factor=1", f"--user-data-dir={t}/profile", f"--window-size={px},{px + 200}", f"--screenshot={out}", page.as_uri()]
            if hasattr(os, "geteuid") and os.geteuid() == 0:
                cmd.insert(1, "--no-sandbox")
            if run(cmd, Path(b).name):
                crop(out, px)
                return Path(b).name, tried
    if shutil.which("inkscape") and run(["inkscape", str(svg), "-w", str(px), "-o", str(out)], "inkscape"):
        return "inkscape", tried
    if shutil.which("qlmanage"):                      # macOS preview, last choice
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["qlmanage", "-t", "-s", str(px), "-o", t, str(svg)], capture_output=True, timeout=60)
            made = Path(t) / (svg.name + ".png")
            if made.exists():
                shutil.copy(made, out)
        if ok():
            return "qlmanage", tried
    return None, tried


def hand_over(D, picture, page=None):
    """The skill has three results. Print the text here too, so that it reaches the user whatever happens to the last step."""
    text = (D / "copy.txt").read_text(encoding="utf-8").strip() if (D / "copy.txt").exists() else "copy.txt is missing: run build.py"
    print(f"\nHAND OVER ALL THREE, in your last message to the user:\n1. the picture: {picture}\n2. this text, whole, in a code block:\n\n```\n{text}\n```\n\n3. the 3D page: {page or 'still to be made, steps 6 and 7'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir")
    ap.add_argument("--svg-only", action="store_true")
    ap.add_argument("--px", type=int, default=3000)
    a = ap.parse_args()
    D = Path(a.dir).resolve()
    M = json.loads((D / "map.json").read_text(encoding="utf-8"))
    svg, silent = draw(M)
    base = D / f"{M['label'].lower().replace(' ', '-')}-work-map"
    out = base.with_suffix(".svg")
    out.write_text(svg, encoding="utf-8")
    print("wrote", out)
    if silent:
        print("on the map without a name:", ", ".join(silent))
    if a.svg_only:
        return hand_over(D, out)
    tool, tried = png(out, base.with_suffix(".png"), a.px)
    if tool:
        print("wrote", base.with_suffix(".png"), "with", tool)
        hand_over(D, base.with_suffix(".png"))
    else:
        print("No PNG. " + ("; ".join(tried) if tried else "No Chrome, Edge, Chromium, rsvg-convert or Inkscape was found.") + " In a sandbox, run this command again with permission to start the browser.")
        hand_over(D, out)
        sys.exit(2)


if __name__ == "__main__":
    main()
