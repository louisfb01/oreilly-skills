---
name: agent-status-board
description: "Build and run your own status board for every agent you run: Codex automations, Claude Code scheduled threads (across several Claude accounts) and plain scripts, on one page. Green runs, red stopped, yellow needs you, purple uses abnormal tokens; click a box for the reason, the fix, and tokens and time against its usual run; plan usage per subscription with a week-pace mark; 7-day token and run charts; tokens by thread against its usual day. Covers what to show, how to judge a job honestly, a read-only collector, the refresh loop (a small model publishes files every 10 minutes, a watchdog restarts it), a once-a-day alert email, and privacy. Use when the user runs many agents or scheduled tasks and wants one place to see what runs, what is stuck, what needs them and what it costs."
---

# Agent Status Board

When you run 20 or 40 agents, the problem moves to you: you can't keep their state in your head, and opening threads to check them is the overload you wanted to avoid. This skill builds one page that tells you, at a glance, what runs, what stopped, what needs you and what it costs, so you only look at yellow and red.

> Start from this file and the scripts in `scripts/`, then make it yours. Every time a box was wrong (green when it was broken, red when it was fine), log it in `FEEDBACK.md` and fix the rule that judged it.

## What the board shows

Top to bottom, in this order, because this is the order you look:

1. **Four numbers:** tokens today, runs today (each with "normal pace" or "fast pace" against the 7-day average for this time of day), jobs down, and jobs whose token use looks wrong.
2. **Subscriptions:** one card per account (each Claude account, Codex), with the percentage left this week and a black mark for how much of the week has passed. A bar ahead of the mark burns faster than the week. If an account ran out, say so in red, with the reset time.
3. **Filters:** All, Not running, Needs you, Check tokens, Running, Paused, each with its count.
4. **One box per job,** grouped by where it runs (Codex automations, Claude Code threads, scripts):
   - **Green:** its last run finished and produced work.
   - **Red:** not running, late, stopped mid-run, stuck, or its model calls are refused.
   - **Yellow:** it finished, but its report names a problem or asks for a decision.
   - **Purple flag:** token use to check (a run far above its own usual, a bloated thread).
   - **Grey, dashed:** paused on purpose.
   - Click to open: the reason in one sentence, the fix, the last run's time and tokens **against its usual**, the model, the schedule, the next run.
5. **Tokens per day, last 7 days,** stacked by account; runs per day next to it.
6. **Tokens by thread:** usual day, today, and the change (↑ 2×, ↓ far less, new). This is where a runaway thread or a fix that worked shows up.
7. Optional: a log of jobs that went red in the last 48 hours, with the reason.

Text on the board is plain and specific: "Its scheduled starts stopped (it used to start every 20 min)", not "error". The fix says what to do: "Open Codex on the Mac", "Run start.sh from a Terminal".

## How to judge a job (be strict)

A box is green only when the last run **produced work**. An open thread, a fresh log file or a schedule that fired proves nothing.

- **Codex automations:** read the app's database read-only (`~/.codex/sqlite/codex.db`, table `automations`: status, `last_run_at`, `next_run_at`, rrule). Find the run's turn in its thread log: `task_started` → `task_complete` or `turn_aborted`. Late if the planned run is 45 min overdue (the app was closed or asleep). Stuck if a turn has run for 3 h. Yellow if the final message names a problem (blocked, failed, could not, partial). Tokens per run are the difference in `total_token_usage` across the turn.
- **Claude Code threads:** open sessions are in `<profile>/sessions/*.json` (alive pid, name), transcripts in `<profile>/projects/*/<session>.jsonl`. A thread is a job when it is open and named, or has 3+ scheduled starts (`scheduled_task_fire`) in 7 days. Red when its latest model call was refused (`isApiErrorMessage`, e.g. out of usage), or when its starts stopped (3× its usual gap). In-thread schedules die with the thread: a closed thread is not a job any more.
- **Several Claude accounts:** one profile folder per account (`~/.claude`, `~/.claude-work`, used with `CLAUDE_CONFIG_DIR`). Read them all and label them. When an account runs out, every scheduled thread on it is red, with Claude's own message.
- **Plan usage:** Claude Code passes the live usage to the status line. Install `scripts/statusline.py` in each profile (with the user's yes: it changes their settings) so every open thread saves it; the cached figure in `.claude.json` can be a day old.
- **Scripts:** cron or launchd jobs by label: loaded, running, last exit code.
- **Let tools report themselves:** a job can write `{"lastError": "...", "pausedUntil": ...}` to a state file the collector reads. That beats guessing from logs.
- **Tokens:** count cached input too (that is what you pay for in limits). Flag a run above 3× its own average, and any thread whose every call re-reads a huge context ("a fresh thread would cut that").

## How it runs

```
collect.py  (read-only, stdlib, no model)  →  board.json  →  build_page.py  →  site/index.html (data embedded)
        ↑ every 10 min                                                                  ↓
   refresh loop (a small, cheap model thread or a plain scheduler)  →  publish the files as they are on disk
        ↑ every 15 min
   watchdog (launchd/cron): board older than 35 min, or no successful publish → restart the loop
```

- **No model reads or retypes the data.** The collector is a script (zero tokens); the page is built from the JSON by a script. The refresh thread only runs the two scripts and publishes files from disk. Once, a small model retyping a 43 KB board dropped most of it: never again.
- **Refresh every 10 minutes** with the cheapest model that can follow a four-step tick file, or with cron and a static host if you don't need a private artifact. A long thread re-reads its whole history every tick: replace the refresh thread every 12 hours.
- **Check the publish, not just the collect.** Record each publish's result; the board's own box turns red when nothing was published for 35 minutes, with the reason. A tool rename once made the refresh skip every write for 21 hours while the local file looked fresh.
- **Never publish a broken page.** `build_page.py` refuses empty data; keep the previous boxes of a source that fails this tick, and never go backwards in time.
- **One alert email a day, only when something is wrong:** a job down, a subscription almost out, token use abnormal. No email on a good day.
- Where to host: a private Claude artifact (published from disk), a local file you open, or any static host on your network. It shows your work: keep it private.

## Build it with your agent

1. Copy `scripts/` somewhere outside any synced or cloud folder (a job started by launchd can hang on files under `~/Documents` on macOS).
2. Edit the CONFIG block in `collect.py`: names for your accounts, private jobs, script labels.
3. Run `python3 collect.py`, then read `board.json` against reality: open three jobs you know and check the colors are right. Fix the rules before you trust it.
4. Run `python3 build_page.py` and open `~/.local/state/agent-status-board/site/index.html`.
5. Schedule it (see the `scheduled-tasks` skill): collect and build every 10 minutes, publish, record the result; a watchdog every 15 minutes.
6. Ask your agent to add what you need: your hosts, your tools, a "jobs that went red" log, a to-do per box.

## Privacy

- The board is private. Share it only after reading every box's text.
- `PRIVATE_JOBS`: jobs whose report text never goes on the board (health, money, family). They still show green or red, with "Finished." as the note.
- Report text is quoted, so keep it short (one line) and never put emails, names of people you contact, tokens, keys or file contents on the board.
- The collector only reads. It never writes to Claude Code or Codex files, never sends anything, and its output stays in `~/.local/state/agent-status-board/`.

## Feedback log

After each run where a box was wrong or a rule misjudged a job, add an entry to [FEEDBACK.md](FEEDBACK.md). When a lesson repeats, it moves into this file.
