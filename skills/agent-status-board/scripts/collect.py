#!/usr/bin/env python3
"""Agent status board collector: one read-only pass over your Claude Code and Codex activity on this machine.

Writes board.json (and nothing else) to ~/.local/state/agent-status-board/. Python 3.9+, standard library only.
It never writes to Claude Code or Codex files, and never sends anything anywhere.

What it reads:
- Claude Code: every profile folder (~/.claude and ~/.claude-*; one per account if you use several with CLAUDE_CONFIG_DIR),
  its open sessions (sessions/*.json) and its transcripts (projects/*/*.jsonl) from the last 7 days.
- Codex: the automations in ~/.codex/sqlite/codex.db and their thread logs, read through a read-only SQLite connection.
- Plan usage: what statusline.py saved from an open Claude Code thread, else the cached figure in each profile's .claude.json.

Usage:  python3 collect.py            # writes board.json and prints a one-line summary
        python3 collect.py --print    # also prints the JSON
Edit the CONFIG block for your setup: account names, jobs to hide, launchd labels to watch.
"""
import glob, json, os, re, sqlite3, subprocess, sys, time
from datetime import datetime, timedelta

# ---------- CONFIG ----------
HOME = os.path.expanduser("~")
OUT_DIR = os.path.join(HOME, ".local/state/agent-status-board")
CODEX = os.path.join(HOME, ".codex")
ACCOUNT_NAMES = {}          # profile folder -> label shown on the board, e.g. {".claude": "Claude 1", ".claude-work": "Claude 2"}
PRIVATE_JOBS = set()        # job ids or names whose report text must never be copied onto the board (health, finances...)
LAUNCHD_LABELS = []         # launchd labels of your own scripts to show as boxes, e.g. ["com.me.backup"]
HISTORY_DAYS = 7
LATE_GRACE_S = 45 * 60      # a run this late after its planned time is "late"
STUCK_S = 3 * 3600          # a run still going after this long is stuck
SCHEDULED_MIN_FIRES = 3     # a Claude thread with this many scheduled starts in 7 days is a scheduled job
TAIL_BYTES = 60_000_000     # read at most this much of the end of each log
# ----------------------------

NOW = time.time()
PROBLEM = re.compile(r"\b(blocked|failed|failure|could not|couldn't|unable to|not signed in|timed out|is down|partial(ly)? complet\w*|out of usage|hit (your|the) [a-z ]*limit)\b", re.I)


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def iso(t):
    return datetime.fromtimestamp(t).isoformat(timespec="minutes") if t else None


def tail(path):
    with open(path, "rb") as f:
        size = os.path.getsize(path)
        if size > TAIL_BYTES:
            f.seek(size - TAIL_BYTES)
            f.readline()
        return f.read().splitlines()


def open_ro(path):
    """Read-only SQLite; falls back to an immutable snapshot when the database is mid-write (WAL without -shm)."""
    db = sqlite3.connect("file:%s?mode=ro" % path, uri=True)
    try:
        db.execute("select 1 from sqlite_master").fetchone()
        return db
    except sqlite3.OperationalError:
        db.close()
        return sqlite3.connect("file:%s?mode=ro&immutable=1" % path, uri=True)


def first_line(text, limit=200):
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


def job(id, name, group, account, state, **extra):
    """One box on the board. state: ok (green), failing (red), review (yellow: needs you), late, paused, unknown."""
    return dict(id=id, name=name, group=group, account=account, state=state, **extra)


# ---------- Claude Code ----------

def profiles():
    found = {}
    for d in [os.path.join(HOME, ".claude")] + sorted(glob.glob(os.path.join(HOME, ".claude-*"))):
        if os.path.isdir(os.path.join(d, "projects")):
            key = os.path.basename(d)
            found[d] = ACCOUNT_NAMES.get(key) or ("Claude %d" % (len(found) + 1))
    return found


def open_sessions(profile_dir):
    """Sessions whose process is alive, by session id: name, background job id, start time."""
    out = {}
    for path in glob.glob(os.path.join(profile_dir, "sessions/*.json")):
        try:
            info = json.load(open(path))
            os.kill(int(info["pid"]), 0)
        except (OSError, ValueError, KeyError):
            continue
        out[info.get("sessionId")] = info
    return out


def claude_log(path):
    """Runs, tokens, scheduled starts and refused calls in one transcript. Tokens include cached input."""
    seen, runs, cur, fires, error, last_text, model = set(), [], None, [], None, "", ""
    for line in tail(path):
        if b'"scheduled_task_fire"' in line:
            try:
                fires.append(ts(json.loads(line)["timestamp"]))
            except (ValueError, KeyError):
                pass
            continue
        if b'"isApiErrorMessage":true' in line:
            try:
                e = json.loads(line)
                text = " ".join(b.get("text", "") for b in (e.get("message") or {}).get("content") or [] if isinstance(b, dict))
                error = {"at": ts(e["timestamp"]), "text": first_line(text)}
            except (ValueError, KeyError):
                pass
            continue
        if b'"turn_duration"' in line and cur:
            runs.append(cur)
            cur = None
            continue
        if b'"type":"assistant"' not in line or b'"usage"' not in line:
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        m = e.get("message") or {}
        if m.get("model") == "<synthetic>" or m.get("id") in seen:
            continue
        seen.add(m.get("id"))
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip():
                last_text = b["text"]
        u = m.get("usage") or {}
        tokens = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
        t = ts(e["timestamp"])
        model = m.get("model") or model
        if cur is None:
            cur = {"start": t, "end": t, "tokens": 0}
        cur["end"], cur["tokens"] = t, cur["tokens"] + tokens
    if cur:
        runs.append(cur)
    return {"runs": runs, "fires": fires, "error": error, "last_text": last_text, "model": model}


def claude_jobs(history):
    jobs, blocked = [], {}
    for pdir, account in profiles().items():
        live = open_sessions(pdir)
        for path in glob.glob(os.path.join(pdir, "projects/*/*.jsonl")):
            if NOW - os.path.getmtime(path) > HISTORY_DAYS * 86400:
                continue
            sid = os.path.basename(path)[:-6]
            log = claude_log(path)
            name = (live.get(sid) or {}).get("name") or ""
            for r in log["runs"]:
                history.append((r["start"], account, r["tokens"], name or "chat " + sid[:8]))
            recent_fires = [f for f in log["fires"] if NOW - f < 7 * 86400]
            if sid not in live or (not name and len(recent_fires) < SCHEDULED_MIN_FIRES):
                continue  # closed, or an ordinary chat: counted in the history only (in-thread schedules die with their thread)
            err = log["error"]
            if err and log["runs"] and err["at"] > log["runs"][-1]["end"] and re.search(r"limit|usage", err["text"], re.I):
                blocked[account] = err["text"]
            last = log["runs"][-1] if log["runs"] else None
            done = [r for r in log["runs"][:-1] if r["tokens"]]
            gaps = [b - a for a, b in zip(recent_fires, recent_fires[1:])]
            rhythm = sorted(gaps)[len(gaps) // 2] if gaps else None
            if err and (not last or err["at"] >= last["end"]):
                state, note = "failing", "Its latest model call was refused: " + err["text"]
            elif rhythm and recent_fires and NOW - recent_fires[-1] > 3 * rhythm + LATE_GRACE_S:
                state, note = "failing", "Its scheduled starts stopped (it used to start about every %d min)." % round(rhythm / 60)
            else:
                state, note = "ok", first_line(log["last_text"]) if name not in PRIVATE_JOBS else "Ran."
            extra = {}
            if last:
                extra.update(last_run=iso(last["end"]), last_tokens=last["tokens"], last_minutes=round((last["end"] - last["start"]) / 60, 1))
            if done:
                extra.update(avg_tokens=round(sum(r["tokens"] for r in done) / len(done)),
                             avg_minutes=round(sum(r["end"] - r["start"] for r in done) / len(done) / 60, 1))
            jobs.append(job("claude|" + sid, name or sid[:8], "Claude Code threads", account, state, note=note, model=log["model"],
                            schedule=("about every %d min" % round(rhythm / 60)) if rhythm else "on demand", **extra))
    return jobs, blocked


# ---------- Codex ----------

def codex_turns(rollout):
    turns, total, model = [], 0, ""
    for line in tail(rollout):
        if b'"token_count"' in line:
            m = re.search(rb'"total_token_usage":\{[^}]*?"total_tokens":(\d+)', line)
            total = int(m.group(1)) if m else total
            continue
        if b'"turn_context"' in line[:200]:
            m = re.search(rb'"model":"([^"]+)"', line)
            model = m.group(1).decode() if m else model
            continue
        if not (b'"task_started"' in line or b'"task_complete"' in line or b'"turn_aborted"' in line):
            continue
        try:
            e = json.loads(line)
        except ValueError:
            continue
        p, t = e.get("payload") or {}, ts(e["timestamp"])
        if p.get("type") == "task_started":
            turns.append({"start": t, "end": None, "status": "running", "message": "", "t0": total})
        elif turns and turns[-1]["end"] is None and p.get("type") in ("task_complete", "turn_aborted"):
            turns[-1].update(end=t, status="complete" if p["type"] == "task_complete" else "aborted",
                             message=p.get("last_agent_message") or "", tokens=total - turns[-1]["t0"], model=model)
    return turns


def codex_jobs(history):
    app_db, state_db = os.path.join(CODEX, "sqlite/codex.db"), os.path.join(CODEX, "state_5.sqlite")
    if not os.path.exists(app_db):
        return []
    app, state = open_ro(app_db), (open_ro(state_db) if os.path.exists(state_db) else None)
    targets = {}
    for path in glob.glob(os.path.join(CODEX, "automations/*/automation.toml")):
        m = re.search(r'^target_thread_id\s*=\s*"([^"]+)"', open(path).read(), re.M)
        if m:
            targets[os.path.basename(os.path.dirname(path))] = m.group(1)
    jobs, cache, names = [], {}, {}
    for id, name, status, next_ms, last_ms, rrule, kind in app.execute(
            "select id, name, status, next_run_at, last_run_at, rrule, kind from automations order by name"):
        last, nxt = (last_ms or 0) / 1000 or None, (next_ms or 0) / 1000 or None
        if status != "ACTIVE":
            jobs.append(job("codex|" + id, name, "Codex automations", "Codex", "paused", schedule=rrule or "", note="Paused in Codex."))
            continue
        thread = targets.get(id, "")
        if kind == "cron":  # a new chat per run
            row = app.execute("select thread_id from automation_runs where automation_id = ? order by created_at desc limit 1", (id,)).fetchone()
            thread = row[0] if row else thread
        rollout = state.execute("select rollout_path from threads where id = ?", (thread,)).fetchone() if state and thread else None
        turns = []
        if rollout and rollout[0] and os.path.exists(rollout[0]):
            turns = cache.setdefault(rollout[0], codex_turns(rollout[0]))
        turn = next((t for t in reversed(turns) if last and last - 120 <= t["start"] <= last + 1800), None)
        private = id in PRIVATE_JOBS or name in PRIVATE_JOBS
        if nxt and nxt < NOW - LATE_GRACE_S:
            st, note = "late", "Codex did not start the run planned for %s (app closed or asleep?)." % iso(nxt)
        elif not last:
            st, note = "ok", "Has not run yet."
        elif turn is None:
            st, note = "unknown", "No run found in its thread for its last start."
        elif turn["status"] == "running":
            st = "failing" if NOW - turn["start"] > STUCK_S else "ok"
            note = "Started %s and never finished: stuck or waiting for an approval." % iso(turn["start"]) if st == "failing" else "Running now."
        elif turn["status"] == "aborted":
            st, note = "failing", "The last run was stopped before it finished."
        elif PROBLEM.search(turn["message"][:1200]):
            st, note = "review", "It finished, but its report names a problem." + ("" if private else " " + first_line(turn["message"][:400]))
        else:
            st, note = "ok", "Finished." if private else first_line(turn["message"]) or "Finished."
        extra = {}
        if turn and turn.get("end"):
            extra.update(last_tokens=turn.get("tokens", 0), last_minutes=round((turn["end"] - turn["start"]) / 60, 1), model=turn.get("model", ""))
        done = [t for t in turns if t.get("end") and t.get("tokens") and t is not turn]
        if done:
            extra.update(avg_tokens=round(sum(t["tokens"] for t in done) / len(done)),
                         avg_minutes=round(sum(t["end"] - t["start"] for t in done) / len(done) / 60, 1))
        if rollout:
            names.setdefault(rollout[0], []).append(name)
        jobs.append(job("codex|" + id, name, "Codex automations", "Codex", st, schedule=rrule or "", note=note,
                        last_run=iso((turn or {}).get("end") or last), next_run=iso(nxt), **extra))
    for path, turns in cache.items():
        for t in turns:
            if t.get("end"):
                history.append((t["start"], "Codex", t.get("tokens", 0), " + ".join(names.get(path, [])) or "Codex thread"))
    return jobs


# ---------- plan usage and your own scripts ----------

def subscriptions(blocked):
    subs = []
    for pdir, account in profiles().items():
        key = os.path.basename(pdir)
        live_path = os.path.join(OUT_DIR, "usage", key + ".json")
        windows, as_of = [], None
        try:
            live = json.load(open(live_path))
            as_of, limits = live["at"], live["rate_limits"]
            src = [(n, limits.get(k) or {}) for k, n in (("five_hour", "5 hours"), ("seven_day", "Week"))]
            src = [(n, w.get("used_percentage"), w.get("resets_at")) for n, w in src]
        except (OSError, ValueError, KeyError):
            cfg = os.path.join(HOME, ".claude.json") if key == ".claude" else os.path.join(pdir, ".claude.json")
            try:
                cached = json.load(open(cfg)).get("cachedUsageUtilization") or {}
            except (OSError, ValueError):
                cached = {}
            as_of = (cached.get("fetchedAtMs") or 0) / 1000 or None
            u = cached.get("utilization") or {}
            src = [(n, (u.get(k) or {}).get("utilization"), (u.get(k) or {}).get("resets_at")) for k, n in (("five_hour", "5 hours"), ("seven_day", "Week"))]
        for label, used, reset in src:
            if used is None or not reset:
                continue
            reset = reset if isinstance(reset, (int, float)) else ts(reset)
            hours = 5 if label == "5 hours" else 168
            elapsed = max(0.0, min(1.0, 1 - (reset - NOW) / (hours * 3600)))
            windows.append({"label": label, "used": round(used), "elapsed": round(elapsed * 100), "resets_at": iso(reset)})
        subs.append({"name": account, "windows": windows, "as_of": iso(as_of), "blocked": blocked.get(account)})
    return subs


def launchd_jobs():
    if not LAUNCHD_LABELS:
        return []
    listed = {}
    for line in subprocess.run(["launchctl", "list"], capture_output=True, text=True).stdout.splitlines()[1:]:
        pid, status, label = line.split("\t")
        listed[label] = (pid, status)
    out = []
    for label in LAUNCHD_LABELS:
        if label not in listed:
            out.append(job("launchd|" + label, label, "Scripts", "no model", "failing", note="Not loaded in launchd."))
        else:
            pid, status = listed[label]
            ok = pid != "-" or status == "0"
            out.append(job("launchd|" + label, label, "Scripts", "no model", "ok" if ok else "failing",
                           note="Running." if pid != "-" else ("Last exit OK." if ok else "Last exit code %s." % status)))
    return out


# ---------- board ----------

def build():
    history = []
    claude, blocked = claude_jobs(history)
    jobs = codex_jobs(history) + claude + launchd_jobs()
    for j in jobs:  # a thread on a subscription that ran out is down too
        if j["state"] == "ok" and j["account"] in blocked:
            j.update(state="failing", note="Its subscription is out of usage: " + blocked[j["account"]])
        if j.get("avg_tokens") and j.get("last_tokens", 0) > 3 * j["avg_tokens"] and j["last_tokens"] > 200_000:
            j["tokens_flag"] = "Last run used %.1fx its usual tokens." % (j["last_tokens"] / j["avg_tokens"])
    today = datetime.now().date()
    days = [(today - timedelta(days=n)).isoformat() for n in range(HISTORY_DAYS - 1, -1, -1)]
    daily, threads = {}, {}
    for start, account, tokens, name in history:
        d = datetime.fromtimestamp(start).date().isoformat()
        if d not in days:
            continue
        cell = daily.setdefault(d, {}).setdefault(account, {"tokens": 0, "runs": 0})
        cell["tokens"] += tokens
        cell["runs"] += 1
        th = threads.setdefault((account, name), {"name": name, "account": account, "days": [0] * len(days)})
        th["days"][days.index(d)] += tokens
    past = [sum(c["tokens"] for c in daily.get(d, {}).values()) for d in days[:-1]]
    past_runs = [sum(c["runs"] for c in daily.get(d, {}).values()) for d in days[:-1]]
    board = {
        "generated": iso(NOW),
        "kpis": {"tokens_today": sum(c["tokens"] for c in daily.get(days[-1], {}).values()),
                 "runs_today": sum(c["runs"] for c in daily.get(days[-1], {}).values()),
                 "avg_day_tokens": round(sum(past) / max(1, len(past))), "avg_day_runs": round(sum(past_runs) / max(1, len(past_runs))),
                 "needs_you": sum(1 for j in jobs if j["state"] in ("review",)), "down": sum(1 for j in jobs if j["state"] in ("failing", "late")),
                 "token_flags": sum(1 for j in jobs if j.get("tokens_flag"))},
        "subscriptions": subscriptions(blocked),
        "jobs": jobs,
        "history": {"days": days, "daily": daily},
        "threads": sorted(threads.values(), key=lambda t: -sum(t["days"]))[:20],
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp = os.path.join(OUT_DIR, "board.json.tmp")
    json.dump(board, open(tmp, "w"), indent=1)
    os.replace(tmp, os.path.join(OUT_DIR, "board.json"))
    return board


if __name__ == "__main__":
    b = build()
    k = b["kpis"]
    print("%d jobs · %d down · %d need you · %s tokens today · board.json in %s" % (len(b["jobs"]), k["down"], k["needs_you"], format(k["tokens_today"], ","), OUT_DIR))
    if "--print" in sys.argv:
        print(json.dumps(b, indent=1))
