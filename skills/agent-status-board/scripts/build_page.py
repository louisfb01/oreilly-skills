#!/usr/bin/env python3
"""Builds a self-contained board page: page.html with board.json embedded. One file, no server, no database.

Usage: python3 build_page.py [board.json] [out.html]
Defaults: ~/.local/state/agent-status-board/board.json -> ~/.local/state/agent-status-board/site/index.html
Refuses to write a page when the data is missing or empty, so a bad tick never replaces a good board.
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.expanduser("~/.local/state/agent-status-board")
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(STATE, "board.json")
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(STATE, "site/index.html")

board = json.load(open(src))
if not board.get("jobs"):
    sys.exit("board.json has no jobs: not writing the page")
data = json.dumps(board).replace("</", "<\\/")  # never close the script tag early
page = open(os.path.join(HERE, "page.html")).read().replace("/*BOARD*/", data, 1)
os.makedirs(os.path.dirname(out), exist_ok=True)
tmp = out + ".tmp"
open(tmp, "w").write(page)
os.replace(tmp, out)
print("wrote %s (%d jobs, %d KB)" % (out, len(board["jobs"]), len(page) // 1024))
