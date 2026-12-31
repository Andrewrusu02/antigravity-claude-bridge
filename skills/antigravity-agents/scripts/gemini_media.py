"""Copy a prompt, open the Gemini app in the user's own browser, then pick up the file the user downloads.

It never touches the Gemini page and never sees the sign-in: the user pastes, sends and downloads.
It only looks at media files that appear in Downloads after it starts, and copies them (the original stays).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

URL = "https://gemini.google.com/app"
KINDS = {"image": {".png", ".jpg", ".jpeg", ".webp"}, "video": {".mp4", ".webm", ".mov"}}
PARTIAL = (".crdownload", ".part", ".download")
STEADY = 3  # seconds without a change before a download counts as finished


def downloads():
    if os.environ.get("GEMINI_DOWNLOADS"):
        return Path(os.environ["GEMINI_DOWNLOADS"])
    if sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as key:
                value = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")[0]
            return Path(os.path.expandvars(value))
        except OSError:
            pass
    return Path.home() / "Downloads"


def copy_text(path):
    if not path.read_text(encoding="utf-8-sig").strip():
        sys.exit("The prompt file is empty.")
    env = {**os.environ, "GEMINI_PROMPT_FILE": str(path)}
    if sys.platform == "win32":
        # The path travels in a variable, never inside the command: a file name must not be able to run anything.
        subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value "
                        "(Get-Content -Raw -Encoding UTF8 -LiteralPath $env:GEMINI_PROMPT_FILE)"],
                       env=env, check=True, timeout=30)
        return
    if sys.platform == "darwin":
        command, env = ["pbcopy"], {**env, "LC_CTYPE": "UTF-8"}
    else:
        command = ["wl-copy"] if os.environ.get("WAYLAND_DISPLAY") else ["xclip", "-selection", "clipboard"]
    subprocess.run(command, input=path.read_bytes(), env=env, check=True, timeout=30,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def listing(folder, kind, before):
    """New, non-empty media files whose download has no partial file next to it."""
    names, found = {p.name for p in folder.iterdir()}, {}
    for name in names - before:
        path = folder / name
        if path.suffix.lower() not in KINDS[kind] or any(name + end in names for end in PARTIAL):
            continue
        try:
            info = path.stat()
        except OSError:
            continue
        if path.is_file() and info.st_size:
            found[path] = (info.st_size, info.st_mtime_ns)
    return found


def wait_for_file(folder, kind, before, minutes):
    end, seen = time.monotonic() + minutes * 60, {}
    while time.monotonic() < end:
        time.sleep(1)
        now = listing(folder, kind, before)
        seen = {p: (state, seen[p][1] + 1 if p in seen and seen[p][0] == state else 0) for p, state in now.items()}
        ready = [p for p, (_, same) in seen.items() if same >= STEADY]
        if ready:
            return sorted(ready, key=lambda p: now[p][1])
    return []


def reserve(folder, name, suffix):
    """Create a new empty file and return its path. Never an existing one, even with two runs at once."""
    n = 1
    while True:
        target = folder / (f"{name}{suffix}" if n == 1 else f"{name}-{n}{suffix}")
        try:
            target.open("xb").close()
            return target
        except FileExistsError:
            n += 1


def describe(path, kind):
    if kind == "image":
        try:
            from PIL import Image
            with Image.open(path) as image:
                return {"width": image.width, "height": image.height}
        except Exception:
            return {}
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height:format=duration", "-of", "json", str(path)],
                             capture_output=True, text=True, timeout=30)
        data = json.loads(out.stdout)
        return {**data["streams"][0], "seconds": round(float(data["format"]["duration"]), 1)}
    except Exception:
        return {}


def crop(path, ratio):
    from PIL import Image
    wide, high = (int(x) for x in ratio.split(":"))
    with Image.open(path) as image:
        width, height = image.size
        new_w, new_h = min(width, round(height * wide / high)), min(height, round(width * high / wide))
        left, top = (width - new_w) // 2, (height - new_h) // 2
        part = image.crop((left, top, left + new_w, top + new_h))
        target = reserve(path.parent, f"{path.stem}-{wide}x{high}", path.suffix)
        try:
            part.save(target, quality=95)
        except Exception:
            target.unlink()  # our own empty file
            raise
    return target


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--kind", choices=KINDS, required=True)
    ask.add_argument("--out", required=True, help="existing project folder")
    ask.add_argument("--name", required=True, help="file name without extension")
    ask.add_argument("--prompt-file", help="UTF-8 text file; omit to keep waiting without opening Gemini again")
    ask.add_argument("--crop", help="extra cropped copy of an image, such as 4:5")
    ask.add_argument("--minutes", type=float, default=15)
    ask.add_argument("--no-browser", action="store_true")
    args = ask.parse_args()
    out, source = Path(args.out).resolve(), downloads()
    if not out.is_dir():
        sys.exit(f"Folder not found: {out}")
    if not source.is_dir():
        sys.exit(f"Downloads folder not found: {source}. Set GEMINI_DOWNLOADS.")
    if Path(args.name).name != args.name or args.name in ("", ".", ".."):
        sys.exit("--name must be a plain file name")
    before = {p.name for p in source.iterdir()}
    if args.prompt_file:
        copy_text(Path(args.prompt_file).resolve())
        if not args.no_browser:
            webbrowser.open(URL)
    print("WAITING for a download in", source, flush=True)
    files = wait_for_file(source, args.kind, before, args.minutes)
    if not files:
        sys.exit(f"NO FILE after {args.minutes:g} minutes")
    for file in files:
        target = reserve(out, args.name, file.suffix.lower())
        shutil.copy2(file, target)
        result = {"saved": str(target), "downloaded_as": file.name, **describe(target, args.kind)}
        if args.crop and args.kind == "image":
            try:
                result["cropped"] = str(crop(target, args.crop))
            except Exception as exc:  # the full image is saved anyway
                result["crop_failed"] = f"{type(exc).__name__}: {exc}"
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
