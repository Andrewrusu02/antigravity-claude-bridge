"""Stop hook: before Claude ends a turn with an unreviewed risky code change, ask it once to decide.

It reads the local transcript only, sends nothing anywhere, and never blocks twice.
Any problem here must not disturb the session, so every error means "do nothing".
Set ANTIGRAVITY_REVIEW=off to disable it.
"""
import difflib
import json
import os
import re
import sys
from pathlib import Path

CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".php", ".rb", ".go", ".rs", ".java",
        ".kt", ".swift", ".c", ".h", ".cc", ".cpp", ".cs", ".sql", ".sh", ".ps1", ".dart", ".scala", ".ex", ".exs",
        ".html", ".astro"}
RISK = re.compile(r"passw|credential|secret|oauth|\bjwt\b|authoriz|authentic|permission|log_?in\b|sign_?in\b|payment|checkout|"
                  r"refund|stripe|delete_|\.delete\(|delete from|drop table|truncate|rmtree|unlink|rm -rf|"
                  r"\binsert into\b|\bupdate \w+ set\b|execute\(|migration|\block\b|mutex|threading|"
                  r"api_?key|private_?key|subprocess|child_process|os\.system|shell=true|\beval\(|\bexec\(|innerhtml|"
                  r"dangerouslysetinnerhtml|pickle\.load|upload", re.I)
FORM = re.compile(r"<form(?=[\s/>]|$)", re.I)
REVIEW = re.compile(r"(?<![/\\\w-])review(?:er|s|ed|ing)?\b(?![/\\-]|\.\w)", re.I)  # the word, not part of a path
LARGE = 50
REASON = ("You changed code that is {why} and Antigravity has not reviewed it. Decide now. If a review is worthwhile, "
          "load the antigravity-reviewer skill and follow it. If it is not (harmless change, the user or the project "
          "forbids sharing the code, or the bridge is unavailable), finish without it. "
          "Then give the user your complete final answer again.")


def turn(path):
    """Tool calls since the last message that the user typed, without the ones that failed."""
    calls, failed = [], set()
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            if entry.get("type") == "user" and not entry.get("isMeta"):
                results = [c for c in content if c.get("type") == "tool_result"] if isinstance(content, list) else []
                failed |= {c.get("tool_use_id") for c in results if c.get("is_error")}
                if not results:
                    calls = []
            elif entry.get("type") == "assistant" and isinstance(content, list):
                calls += [c for c in content if c.get("type") == "tool_use"]
    return [c for c in calls if c.get("id") is None or c["id"] not in failed]


def changed(old, new):
    """Lines removed and lines added. The unchanged lines around an edit do not count."""
    old, new = old.splitlines(), new.splitlines()
    blocks = [b for b in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes() if b[0] != "equal"]
    return [x for _, a, b, _, _ in blocks for x in old[a:b]], [x for _, _, _, c, d in blocks for x in new[c:d]]


def reviews(data, path):
    """Whether this call asked for a review of this file. Plan checks, second opinions and parallel work do not count."""
    prompt = str(data.get("prompt", ""))
    return not data.get("allow_write") and bool(REVIEW.search(prompt)) and Path(path).name.lower() in prompt.lower()


def reason(calls):
    open_files, reviewed = {}, set()  # path: [lines, risky, form]
    for call in calls:
        data = call.get("input") or {}
        if call["name"].endswith("ask_antigravity_agent"):
            done = {path for path in open_files if reviews(data, path)}
            reviewed |= done  # fixes to a file that was just reviewed need no second call
            open_files = {path: state for path, state in open_files.items() if path not in done}
        if call["name"] not in ("Edit", "Write", "MultiEdit"):
            continue
        path = os.path.normcase(os.path.normpath(str(data.get("file_path", ""))))
        if Path(path).suffix.lower() not in CODE or path in reviewed:
            continue
        state = open_files.setdefault(path, [0, False, False])
        for edit in data.get("edits") or [data]:
            old, new = changed(str(edit.get("old_string") or ""), str(edit.get("new_string") or edit.get("content") or ""))
            state[0] += max(len(old), len(new))
            state[1] = state[1] or bool(RISK.search("\n".join(old + new)))
            state[2] = state[2] or bool(FORM.search("\n".join(new)) and not FORM.search("\n".join(old)))
    lines = sum(state[0] for state in open_files.values())
    if any(state[1] for state in open_files.values()):
        return REASON.format(why="sensitive (such as access, deletion, payments, stored data, commands or concurrency)")
    if any(state[2] for state in open_files.values()):
        return REASON.format(why="a new form (security, UX and accessibility)")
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
