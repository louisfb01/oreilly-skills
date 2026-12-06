#!/usr/bin/env python3
"""Claude Code status line that saves your live plan usage for the board.

Claude Code hands every open thread its live usage (rate_limits) on stdin. This saves it to
~/.local/state/agent-status-board/usage/<profile>.json and prints it under the prompt.
Install in each profile's settings.json:  "statusLine": {"type": "command", "command": "python3 /path/to/statusline.py"}
"""
import json, os, sys, time

try:
    data = json.load(sys.stdin)
except ValueError:
    sys.exit(0)
limits = data.get("rate_limits") or {}
profile = os.path.basename(os.environ.get("CLAUDE_CONFIG_DIR", "").rstrip("/")) or ".claude"
out = os.path.expanduser("~/.local/state/agent-status-board/usage/%s.json" % profile)
if limits:
    try:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        tmp = "%s.%d.tmp" % (out, os.getpid())
        json.dump({"at": time.time(), "rate_limits": limits}, open(tmp, "w"))
        os.replace(tmp, out)
    except OSError:
        pass
parts = ["%s %d%% used" % (label, round((limits.get(key) or {})["used_percentage"]))
         for key, label in (("five_hour", "5 h"), ("seven_day", "week")) if (limits.get(key) or {}).get("used_percentage") is not None]
print(" · ".join(parts))
