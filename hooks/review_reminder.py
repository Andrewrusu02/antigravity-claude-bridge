"""Stop hook: before Claude ends a turn with an unreviewed risky code change, ask it once to decide.

It reads the local transcript only, sends nothing anywhere, and never blocks twice.
Any problem here must not disturb the session, so every error means "do nothing".
Set ANTIGRAVITY_REVIEW=off to disable it.
"""
import json
import os
import re
import sys
from pathlib import Path

CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".php", ".rb", ".go", ".rs", ".java",
        ".kt", ".swift", ".c", ".h", ".cc", ".cpp", ".cs", ".sql", ".sh", ".ps1", ".dart", ".scala", ".ex", ".exs"}
RISK = re.compile(r"passw|credential|secret|oauth|\bjwt\b|authoriz|authentic|permission|log_?in\b|sign_?in\b|payment|checkout|"
                  r"refund|stripe|delete_|\.delete\(|delete from|drop table|truncate|rmtree|unlink|rm -rf|"
                  r"\binsert into\b|\bupdate \w+ set\b|execute\(|migration|\block\b|mutex|threading", re.I)
LARGE = 150
REASON = ("You changed code that is {why} and Antigravity has not reviewed it. Decide now. If a review is worthwhile, "
          "load the antigravity-reviewer skill and follow it. If it is not (harmless change, the user or the project "
          "forbids sharing the code, or the bridge is unavailable), finish without it. "
          "Then give the user your complete final answer again.")


def turn(path):
    """Tool calls since the last message that the user typed."""
    calls = []
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            if entry.get("type") == "user" and not entry.get("isMeta"):
                if isinstance(content, str) or not any(c.get("type") == "tool_result" for c in content or []):
                    calls = []
            elif entry.get("type") == "assistant" and isinstance(content, list):
                calls += [c for c in content if c.get("type") == "tool_use"]
    return calls


def reason(calls):
    if any(c["name"].endswith("ask_antigravity_agent") for c in calls):
        return ""
    lines, risky = 0, False
    for call in calls:
        data = call.get("input") or {}
        if call["name"] not in ("Edit", "Write", "MultiEdit"):
            continue
        if Path(str(data.get("file_path", ""))).suffix.lower() not in CODE:
            continue
        for edit in data.get("edits") or [data]:
            new = str(edit.get("new_string") or edit.get("content") or "")
            lines += new.count("\n") + 1
            risky = risky or bool(RISK.search(new + "\n" + str(edit.get("old_string") or "")))
    if risky:
        return REASON.format(why="sensitive (such as access, deletion, payments, stored data or concurrency)")
    return REASON.format(why=f"large (about {lines} lines)") if lines >= LARGE else ""


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    if data.get("stop_hook_active") or os.environ.get("ANTIGRAVITY_REVIEW", "").lower() == "off":
        return
    text = reason(turn(data["transcript_path"]))
    if text:
        print(json.dumps({"decision": "block", "reason": text}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
