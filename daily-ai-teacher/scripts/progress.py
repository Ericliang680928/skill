#!/usr/bin/env python3
"""Progress tracker for the daily-ai-teacher skill (Python 3 stdlib only).

State lives in ~/.daily-ai-teacher/progress.json (override the directory with
$DAILY_TEACHER_HOME). Every command prints JSON so Claude can read it.

Commands
  init [--minutes N] [--level L] [--env TEXT]   create / update the learner profile
  today                                          today's lesson + reviews that are due
  done ID [--score 0-5] [--note TEXT]            finish a lesson, schedule its reviews
  review ID --score 0-5                          record the result of a review question set
  status                                         overall progress, streak, weak spots
  goto ID                                        jump to a lesson (does not mark others done)
  skip ID                                        skip a lesson without scoring it
  reset --yes                                    erase all progress

For tests, $DAILY_TEACHER_TODAY=YYYY-MM-DD overrides today's date.
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

CURRICULUM = Path(__file__).resolve().parent.parent / "curriculum.json"
REVIEW_INTERVALS = [1, 3, 7, 14, 30]  # days after the previous successful review
PASS_SCORE = 3
MAX_REVIEWS_PER_DAY = 3


def today() -> dt.date:
    override = os.environ.get("DAILY_TEACHER_TODAY")
    return dt.date.fromisoformat(override) if override else dt.date.today()


def state_file() -> Path:
    home = os.environ.get("DAILY_TEACHER_HOME") or str(Path.home() / ".daily-ai-teacher")
    return Path(home) / "progress.json"


def load_curriculum() -> dict:
    with open(CURRICULUM, encoding="utf-8") as f:
        data = json.load(f)
    data["by_id"] = {l["id"]: l for l in data["lessons"]}
    return data


def load_state():
    p = state_file()
    if not p.exists():
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_state(state: dict) -> None:
    p = state_file()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    tmp.replace(p)


def out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def die(msg: str, code: int = 1):
    out({"error": msg})
    sys.exit(code)


def need_state():
    s = load_state()
    if s is None:
        die("尚未初始化。請先執行：progress.py init --minutes 30 --level beginner")
    return s


def lesson_view(l: dict) -> dict:
    return {k: l[k] for k in ("id", "track", "kind", "title", "goal", "lab")}


def phase_of(cur: dict, lesson_id: int):
    for p in cur["phases"]:
        if p["days"][0] <= lesson_id <= p["days"][1]:
            return {"n": p["n"], "title": p["title"]}
    return None


def next_lesson_id(state: dict, cur: dict):
    """First lesson at or after `current` that is neither completed nor skipped."""
    finished = set(map(int, state["completed"])) | set(state["skipped"])
    for l in cur["lessons"]:
        if l["id"] >= state["current"] and l["id"] not in finished:
            return l["id"]
    for l in cur["lessons"]:  # wrap around to anything left behind (e.g. after goto)
        if l["id"] not in finished:
            return l["id"]
    return None


def streak(state: dict) -> int:
    days = {dt.date.fromisoformat(d) for d in state["activity"]}
    d = today()
    if d not in days:
        d -= dt.timedelta(days=1)
    n = 0
    while d in days:
        n += 1
        d -= dt.timedelta(days=1)
    return n


def mark_active(state: dict) -> None:
    t = today().isoformat()
    if t not in state["activity"]:
        state["activity"].append(t)


def due_reviews(state: dict, cur: dict):
    t = today().isoformat()
    due = [(info["due"], int(i)) for i, info in state["reviews"].items() if info["due"] <= t]
    due.sort()
    return [
        {
            "id": i,
            "title": cur["by_id"][i]["title"],
            "goal": cur["by_id"][i]["goal"],
            "overdue_days": (today() - dt.date.fromisoformat(d)).days,
            "interval_step": state["reviews"][str(i)]["step"],
        }
        for d, i in due
    ]


def cmd_init(a):
    state = load_state() or {
        "profile": {},
        "current": 1,
        "completed": {},
        "skipped": [],
        "reviews": {},
        "activity": [],
        "issued": None,
    }
    prof = state["profile"]
    if a.minutes is not None:
        prof["minutes"] = a.minutes
    if a.level is not None:
        prof["level"] = a.level
    if a.env is not None:
        prof["env"] = a.env
    prof.setdefault("minutes", 30)
    prof.setdefault("level", "beginner")
    prof.setdefault("started", today().isoformat())
    save_state(state)
    out({"ok": True, "profile": prof, "state_file": str(state_file())})


def cmd_today(a):
    state = load_state()
    if state is None:
        out({"initialized": False, "hint": "請先 init（詢問學習者每天可用分鐘數、程度、可用環境）"})
        return
    cur = load_curriculum()
    t = today().isoformat()

    lid = None
    issued = state.get("issued")
    if issued and issued["date"] == t and str(issued["lesson"]) not in state["completed"] \
            and issued["lesson"] not in state["skipped"]:
        lid = issued["lesson"]  # same day, same lesson: do not advance until it is done
    if lid is None:
        lid = next_lesson_id(state, cur)
    if lid is None:
        out({"initialized": True, "finished_all": True, "reviews_due": due_reviews(state, cur),
             "hint": "56 課全部完成，可進入總複習與下一步學習路線"})
        return

    state["issued"] = {"date": t, "lesson": lid}
    save_state(state)

    reviews = due_reviews(state, cur)
    out({
        "initialized": True,
        "date": t,
        "profile": state["profile"],
        "lesson": lesson_view(cur["by_id"][lid]),
        "phase": phase_of(cur, lid),
        "reviews_due": reviews[:MAX_REVIEWS_PER_DAY],
        "reviews_backlog": max(0, len(reviews) - MAX_REVIEWS_PER_DAY),
        "progress": {"completed": len(state["completed"]), "total": len(cur["lessons"])},
        "streak_days": streak(state),
    })


def cmd_done(a):
    state = need_state()
    cur = load_curriculum()
    if a.id not in cur["by_id"]:
        die(f"沒有第 {a.id} 課")
    if not 0 <= a.score <= 5:
        die("score 需介於 0–5")
    t = today()
    state["completed"][str(a.id)] = {"date": t.isoformat(), "score": a.score, "note": a.note or ""}
    if a.id in state["skipped"]:
        state["skipped"].remove(a.id)
    # Low score: review again tomorrow and restart the interval ladder.
    state["reviews"][str(a.id)] = {"step": 0, "due": (t + dt.timedelta(days=REVIEW_INTERVALS[0])).isoformat()}
    state["current"] = max(state["current"], a.id + 1)
    mark_active(state)
    save_state(state)
    nxt = next_lesson_id(state, cur)
    out({"ok": True, "completed": a.id, "score": a.score,
         "next": lesson_view(cur["by_id"][nxt]) if nxt else None,
         "streak_days": streak(state),
         "progress": {"completed": len(state["completed"]), "total": len(cur["lessons"])}})


def cmd_review(a):
    state = need_state()
    cur = load_curriculum()
    key = str(a.id)
    if key not in state["reviews"]:
        die(f"第 {a.id} 課目前沒有待複習項目")
    if not 0 <= a.score <= 5:
        die("score 需介於 0–5")
    info = state["reviews"][key]
    t = today()
    if a.score >= PASS_SCORE:
        info["step"] += 1
        if info["step"] >= len(REVIEW_INTERVALS):
            del state["reviews"][key]
            result = "mastered"
        else:
            info["due"] = (t + dt.timedelta(days=REVIEW_INTERVALS[info["step"]])).isoformat()
            result = f"next review {info['due']}"
    else:
        info["step"] = 0
        info["due"] = (t + dt.timedelta(days=REVIEW_INTERVALS[0])).isoformat()
        result = f"weak, review again {info['due']}"
    if key in state["completed"]:
        state["completed"][key]["last_review_score"] = a.score
    mark_active(state)
    save_state(state)
    out({"ok": True, "id": a.id, "title": cur["by_id"][a.id]["title"], "result": result})


def cmd_status(a):
    state = need_state()
    cur = load_curriculum()
    by_track = {}
    for l in cur["lessons"]:
        d = by_track.setdefault(l["track"], {"done": 0, "total": 0})
        d["total"] += 1
        if str(l["id"]) in state["completed"]:
            d["done"] += 1
    weak = sorted(
        (int(i) for i, c in state["completed"].items()
         if c.get("last_review_score", c["score"]) < PASS_SCORE),
    )
    nxt = next_lesson_id(state, cur)
    out({
        "profile": state["profile"],
        "completed": len(state["completed"]),
        "total": len(cur["lessons"]),
        "by_track": by_track,
        "streak_days": streak(state),
        "next_lesson": lesson_view(cur["by_id"][nxt]) if nxt else None,
        "reviews_due": due_reviews(state, cur),
        "weak_lessons": [{"id": i, "title": cur["by_id"][i]["title"]} for i in weak],
        "skipped": state["skipped"],
    })


def cmd_goto(a):
    state = need_state()
    cur = load_curriculum()
    if a.id not in cur["by_id"]:
        die(f"沒有第 {a.id} 課")
    state["current"] = a.id
    state["issued"] = None
    save_state(state)
    out({"ok": True, "current": lesson_view(cur["by_id"][a.id])})


def cmd_skip(a):
    state = need_state()
    cur = load_curriculum()
    if a.id not in cur["by_id"]:
        die(f"沒有第 {a.id} 課")
    if str(a.id) not in state["completed"] and a.id not in state["skipped"]:
        state["skipped"].append(a.id)
    state["issued"] = None
    save_state(state)
    out({"ok": True, "skipped": state["skipped"]})


def cmd_reset(a):
    if not a.yes:
        die("這會清除所有進度，請加上 --yes 確認")
    p = state_file()
    if p.exists():
        p.unlink()
    out({"ok": True})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("--minutes", type=int)
    p.add_argument("--level", choices=["beginner", "intermediate", "advanced"])
    p.add_argument("--env", help="可用環境，例如 'python3.11, docker, 有 API key'")
    p.set_defaults(fn=cmd_init)

    sub.add_parser("today").set_defaults(fn=cmd_today)

    p = sub.add_parser("done")
    p.add_argument("id", type=int)
    p.add_argument("--score", type=int, default=3)
    p.add_argument("--note")
    p.set_defaults(fn=cmd_done)

    p = sub.add_parser("review")
    p.add_argument("id", type=int)
    p.add_argument("--score", type=int, required=True)
    p.set_defaults(fn=cmd_review)

    sub.add_parser("status").set_defaults(fn=cmd_status)

    p = sub.add_parser("goto")
    p.add_argument("id", type=int)
    p.set_defaults(fn=cmd_goto)

    p = sub.add_parser("skip")
    p.add_argument("id", type=int)
    p.set_defaults(fn=cmd_skip)

    p = sub.add_parser("reset")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(fn=cmd_reset)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
